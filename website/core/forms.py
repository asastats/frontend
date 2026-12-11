"""Module containing code dealing with core app's forms."""

from algosdk.constants import ADDRESS_LEN
from captcha.fields import CaptchaField
from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms import (
    BaseInlineFormSet,
    BooleanField,
    CharField,
    CheckboxInput,
    ChoiceField,
    Form,
    RadioSelect,
    Select,
    Textarea,
)
from django.forms.models import ModelForm, inlineformset_factory
from django.forms.widgets import TextInput
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from core.helpers import addresses_from_raw, format_addresses_limit_help_text
from core.models import BundleName, Profile
from core.signals import user_deactivated
from utils.constants.core import INVALID_ADDRESS_TEXT, MAX_BUNDLE_SIZE
from utils.constants.tax import (
    TAX_FORM_COINTRACKING_HELP_TEXT,
    TAX_FORM_GROUP_CHOICES,
    TAX_FORM_GROUP_HELP_TEXT,
    TAX_FORM_IMPLEMENTED_PROVIDERS,
    TAX_FORM_KOINLY_HELP_TEXT,
    TAX_FORM_NON_ZERO_HELP_TEXT,
    TAX_FORM_NOT_IMPLEMENTED_ERROR,
    TAX_FORM_PROVIDERS,
    TAX_FORM_USE_MVE_HELP_TEXT,
)
from utils.constants.users import (
    BUNDLENAME_PUBLIC_HELP_TEXT,
    REQUIRED_BUNDLE_ADDRESSES_ERROR,
    REQUIRED_BUNDLE_NAME_ERROR,
    TOO_LONG_BUNDLE_ADDRESSES_ERROR,
    TOO_LONG_BUNDLE_NAME_ERROR,
    TOO_LONG_USER_FIRST_NAME_ERROR,
    TOO_LONG_USER_LAST_NAME_ERROR,
)
from utils.explorers import explorer_choices
from utils.helpers import check_algorand_address
from utils.userhelpers import validate_address_or_algo_name_url_path
from widgethost.registry import swap_routers


# # CORE
class AddressForm(Form):
    """Form class for entering Algorand address(es) and/or ANS/NFD name(s).

    :var AddressForm.address: field holding Algorand address or ANS/NFD name
    :type AddressForm.address: :class:`.CharField`
    :var AddressForm.bundle: field holding multiple Algorand addresses or ANS/NFD names
    :type AddressForm.bundle: :class:`.CharField`
    """

    address = CharField(required=False, max_length=ADDRESS_LEN)
    bundle = CharField(required=False, max_length=MAX_BUNDLE_SIZE * (ADDRESS_LEN + 5))

    def clean(self):
        """Raise ValidationError if address field isn't a valid Algorand address.

        Return address or multiple addresses separated by spaces.

        :var data: multiple entries data from bundle field
        :type data: str
        :var address_data: data from address field
        :type address_data: str
        :var bundle: parsed collection of addresses
        :type bundle: list
        :return: str
        """
        data = self.cleaned_data.get("bundle")
        address_data = self.cleaned_data.get("address")
        return addresses_from_raw(data, address_data=address_data)


class ExportDownloadForm(Form):
    """Form class for downloading compressed file with CSV file(s) inside.

    :var ExportDownloadForm.agree: field user needs to check to proceeed
    :type ExportDownloadForm.agree: :class:`.BooleanField`
    """

    agree = BooleanField(required=True)


class ProviderRadioSelect(RadioSelect):
    """Radio select rendering the providers the engine cannot export as disabled.

    :var ProviderRadioSelect.implemented: values of the providers that are enabled
    :type ProviderRadioSelect.implemented: tuple
    """

    def __init__(self, *args, implemented=(), **kwargs):
        """Keep the enabled `implemented` provider values."""
        super().__init__(*args, **kwargs)
        self.implemented = tuple(implemented)

    def create_option(self, name, value, *args, **kwargs):
        """Return the option, with `disabled` set unless `value` is implemented."""
        option = super().create_option(name, value, *args, **kwargs)
        if value not in self.implemented:
            option["attrs"]["disabled"] = True

        return option


class ExportForm(Form):
    """Form class for entering arguments for CSV files processing.

    :var ExportForm.provider: field holding tax software provider
    :type ExportForm.provider: :class:`.ChoiceField`
    :var ExportForm.use_mve: field indicating use of maximum value engine
    :type ExportForm.use_mve: :class:`.BooleanField`
    :var ExportForm.non_zero: field indicating adding additional non-tero values CSV file
    :type ExportForm.non_zero: :class:`.BooleanField`
    :var ExportForm.implemented_providers: providers the engine can export
    :type ExportForm.implemented_providers: tuple
    """

    implemented_providers = TAX_FORM_IMPLEMENTED_PROVIDERS
    cointracking_help_text = TAX_FORM_COINTRACKING_HELP_TEXT
    koinly_help_text = TAX_FORM_KOINLY_HELP_TEXT
    provider = ChoiceField(
        widget=ProviderRadioSelect(
            attrs={"class": "with-gap"}, implemented=TAX_FORM_IMPLEMENTED_PROVIDERS
        ),
        choices=TAX_FORM_PROVIDERS,
        initial="koinly",
    )
    use_mve = BooleanField(
        required=False,
        label=_("Use maximum value engine"),
        help_text=TAX_FORM_USE_MVE_HELP_TEXT,
    )
    non_zero = BooleanField(
        required=False,
        label=_("Include CSV file with non-zero values"),
        help_text=TAX_FORM_NON_ZERO_HELP_TEXT,
    )
    group = ChoiceField(
        required=False,
        label=_("Group small rows"),
        choices=TAX_FORM_GROUP_CHOICES,
        initial="none",
        # no daisyUI classes: `.form-fields select` (input.css) sizes it like the inputs
        help_text=TAX_FORM_GROUP_HELP_TEXT,
    )

    @classmethod
    def chosen_options(cls, options):
        """Return the export's chosen `options` as ``(label, value)`` pairs (#1063).

        :param options: the engine's stored ``{provider, use_mve, non_zero, fiat, group}``
        :type options: dict or None
        :return: list
        """
        if not options:
            return []

        provider = options.get("provider", "")
        pairs = [(gettext("Format"), dict(TAX_FORM_PROVIDERS).get(provider, provider))]
        for name in ("use_mve", "non_zero"):
            pairs.append(
                (cls.base_fields[name].label, gettext("Yes") if options.get(name) else gettext("No"))
            )
        if options.get("fiat"):
            pairs.append((gettext("Worth amounts in"), options["fiat"]))
        if options.get("group") in ("week", "month"):
            pairs.append(
                (
                    cls.base_fields["group"].label,
                    dict(TAX_FORM_GROUP_CHOICES)[options["group"]],
                )
            )
        if options.get("since"):
            pairs.append((gettext("Only new transactions"), gettext("Yes")))
        return pairs

    def clean(self):
        """Raise ValidationError if provider isn't implemented yet.

        :var provider: provider field's value
        :type provider: str
        """
        cleaned_data = super().clean()
        provider = self.cleaned_data.get("provider")
        if provider not in self.implemented_providers:
            raise ValidationError(TAX_FORM_NOT_IMPLEMENTED_ERROR)

        return cleaned_data


# # USERS
class CustomSignupForm(Form):
    """Subclass of :class`Form` with overridden `Form.signup` method."""

    def signup(self, request, user):
        """Dummy overridden `Form.signup` method as required by django-allauth."""


class BaseBundleNameForm(ModelForm):
    """Base model form class for creating and editing bundle names.

    :var name: field holding bundle's name
    :type name: :class:`CharField`
    :var addresses: field holding bundle's addresses
    :type addresses: :class:`CharField`
    :var public: field indicating if bundle's name is publicly available
    :type public: :class:`.BooleanField`
    """

    # `length` is not an HTML attribute and never did anything; the model's
    # own max_length is what limits this. Left in place rather than quietly
    # turned into `maxlength`, which would be a validation change wearing a
    # styling change's clothes -- but the field is full width now, because a
    # browser-default text box beside a full-width textarea reads as a
    # different kind of field.
    name = CharField(
        required=True,
        widget=TextInput(
            attrs={
                "autofocus": "autofocus",
                "length": "50",
                "class": "input w-full",
            }
        ),
    )
    addresses = CharField(
        required=True,
        widget=Textarea(
            attrs={
                "class": "textarea w-full [field-sizing:content]",
                # Three rows, not twenty. `field-sizing: content` makes `rows`
                # the *minimum*, so the box grows with what is pasted into it --
                # twenty rows meant a bundle of one address got a box taller
                # than the rest of the form put together.
                "rows": 3,
                "placeholder": _("Enter Algorand addresses and/or .algo names"),
            }
        ),
    )
    public = BooleanField(
        required=False,
        widget=CheckboxInput(attrs={"class": "checkbox checkbox-sm"}),
        label=_("Public URL"),
        help_text=BUNDLENAME_PUBLIC_HELP_TEXT,
    )

    class Meta:
        model = BundleName
        fields = ("name", "addresses", "public")
        error_messages = {
            "name": {
                "required": REQUIRED_BUNDLE_NAME_ERROR,
                "max_length": TOO_LONG_BUNDLE_NAME_ERROR,
            },
            "addresses": {
                "required": REQUIRED_BUNDLE_ADDRESSES_ERROR,
                "max_length": TOO_LONG_BUNDLE_ADDRESSES_ERROR,
            },
        }

    def clean(self):
        """Raise ValidationError if addresses field doesn't contain valid addresses

        or if integrity checks have failed.

        :return: dict
        """
        super().clean()
        if "addresses" not in self.cleaned_data:  # the field has its own error
            return self.cleaned_data

        self.cleaned_data["addresses"] = addresses_from_raw(
            self.cleaned_data["addresses"],
            max_bundle_size=self.instance.profile.bundle_size_limit(self.instance),
        )
        if self.cleaned_data.get("name"):
            validate_address_or_algo_name_url_path(self.cleaned_data.get("name"))
            self.instance.profile.bundlename_system_reserved_url_path_check(
                self.cleaned_data.get("name")
            )
            self.instance.profile.integrity_check_for_bundlename(
                self.instance.id, self.cleaned_data
            )
            if self.cleaned_data.get("public"):
                self.instance.profile.integrity_check_for_public_bundlename(
                    self.instance.id, self.cleaned_data
                )

        return self.cleaned_data


class ProfileBundleNameForm(BaseBundleNameForm):
    """Form class for creating and editing bundle names."""

    def __init__(self, for_profile, *args, **kwargs):
        """Set ProfileBundleNameForm.instance.profile to provided `for_profile`.

        Prior to that, call BaseBundleNameForm dunder init method with provided
        positional and named arguments.
        """
        super().__init__(*args, **kwargs)
        self.instance.profile = for_profile
        self.fields["addresses"].help_text = format_addresses_limit_help_text(
            self.instance
        )


class DeactivateProfileForm(Form):
    """Form class for deactivating current user.

    Only requirement is to correctly populate captcha field.
    User object is taken from the request object.

    :var captcha: field holding value that is going to be compared with captcha
    :type captcha: :class:`CaptchaField`
    """

    captcha = CaptchaField()

    def deactivate_profile(self, request):
        """Logout and deactivate given request's user in database.

        :param request: http request
        :type request: :class:`HttpRequest`
        """
        request.user.is_active = False
        request.user.save()
        user_deactivated.send(sender=User, user=request.user)
        logout(request)


class UpdateUserForm(ModelForm):
    """Model form class for editing user's data."""

    class Meta:
        model = User
        fields = ("first_name", "last_name")
        labels = {
            "first_name": _("First name"),
            "last_name": _("Last name"),
        }
        error_messages = {
            "first_name": {
                "max_length": TOO_LONG_USER_FIRST_NAME_ERROR,
            },
            "last_name": {
                "max_length": TOO_LONG_USER_LAST_NAME_ERROR,
            },
        }


class ProfileInlineForm(BaseInlineFormSet):
    """Form class for editing user profile's data.

    :var permission: user's permission on website
    :type permission: int
    """

    address = CharField(required=False, max_length=ADDRESS_LEN)

    class Meta:
        model = Profile
        fields = ["address"]

    def clean(self):
        """Validate if address field contains a valid public Algorand address.

        :return: list
        """
        try:
            cleaned = self.cleaned_data
        except AttributeError:  # Django's answer when a form is invalid
            return None

        if cleaned and cleaned[0].get("address"):
            address = check_algorand_address(cleaned[0]["address"])
            if not address:
                self.forms[0].add_error("address", INVALID_ADDRESS_TEXT)
                raise ValidationError(INVALID_ADDRESS_TEXT)

        return cleaned


ProfileFormSet = inlineformset_factory(
    User,
    Profile,
    formset=ProfileInlineForm,
    fields=("address",),
    labels={"address": _("Address")},
)
"""Formset for editing profile's data.
It is instantiated together with :class:`UpdateUserForm` form instance
in the common user/profile editing process.
"""


class ProfileRouterForm(ModelForm):
    """Form for choosing the profile's preferred smart router.

    Router choices are discovered (manifests with ``category = "swap"``), so a
    newly added router widget appears here with no change to this form.
    """

    class Meta:
        model = Profile
        fields = ("preferred_router",)

    def __init__(self, *args, **kwargs):
        """Populate the router select from discovered swap-category widgets."""
        super().__init__(*args, **kwargs)
        self.fields["preferred_router"] = ChoiceField(
            choices=swap_routers(),
            required=True,
            label=_("Smart router"),
            widget=Select(attrs={"class": "select"}),
        )


class ProfileExplorerForm(ModelForm):
    """Form for choosing the profile's preferred blockchain explorer.

    Explorer choices come from the explorer registry (Allo first), so adding a
    provider there surfaces it here with no change to this form. The right to
    submit this form is gated on the Intro tier; the view enforces that and the
    template renders the control disabled (routing a click to subscriptions) for
    users below it.
    """

    class Meta:
        model = Profile
        fields = ("preferred_explorer",)

    def __init__(self, *args, **kwargs):
        """Populate the explorer select from the explorer registry."""
        super().__init__(*args, **kwargs)
        self.fields["preferred_explorer"] = ChoiceField(
            choices=explorer_choices(),
            required=True,
            label=_("Explorer"),
            widget=Select(attrs={"class": "select"}),
        )


class ProfileLiveRefreshForm(ModelForm):
    """Form for the address page's per-block refresh.

    One checkbox, and the entitlement is not in it. Unlike the layout form,
    whose choices *are* the entitlement, a boolean has no choices to narrow - so
    the view checks `can_access_live_refresh` before saving, the way the
    explorer section does.
    """

    class Meta:
        model = Profile
        fields = ("live_refresh",)


class ProfileTooltipsForm(ModelForm):
    """Form for the address page's tooltips; open to every authenticated reader."""

    class Meta:
        model = Profile
        fields = ("show_tooltips",)


class ProfileDirectPricesForm(ModelForm):
    """Form for direct-pools-only prices; the view checks the tier before saving."""

    class Meta:
        model = Profile
        fields = ("direct_prices",)


class ProfileFiatForm(ModelForm):
    """Form for the fiat shown instead of USD; open to every authenticated reader."""

    class Meta:
        model = Profile
        fields = ("fiat",)

    def __init__(self, *args, **kwargs):
        """Populate the select from `settings.FIAT_CURRENCIES`."""
        super().__init__(*args, **kwargs)
        self.fields["fiat"] = ChoiceField(
            choices=[(code, code) for code in settings.FIAT_CURRENCIES],
            required=True,
            label=_("Currency"),
            widget=Select(attrs={"class": "select"}),
        )


class ProfileLayoutForm(ModelForm):
    """Form for choosing the profile's preferred address-page layout.

    Layout choices come from the layout registry, so adding a layout there
    surfaces it here with no change to this form -- but unlike the router and
    explorer selects, the options depend on *who is asking*: the registry hands
    layouts out by subscription tier, and this form offers only the ones the
    bound profile is entitled to.

    That is also the whole of the enforcement. Because the choices are the
    entitlement, a POST naming a layout above the reader's tier fails
    validation the same way a POST naming a layout that does not exist fails --
    there is no second check to forget, and no path by which an unentitled value
    reaches the database.
    """

    class Meta:
        model = Profile
        fields = ("preferred_layout",)

    def __init__(self, *args, **kwargs):
        """Populate the layout select with the profile's entitled layouts.

        With no instance a ModelForm builds an empty one, and an empty profile
        carries no permission -- so an unbound form offers the default layout
        alone, which is the right answer rather than an accident.

        :var profile: the bound profile, whose permission decides the options
        :type profile: :class:`Profile`
        """
        super().__init__(*args, **kwargs)
        profile = self.instance
        self.fields["preferred_layout"] = ChoiceField(
            choices=profile.layout_choices(),
            required=True,
            label=_("Address page layout"),
            widget=Select(attrs={"class": "select"}),
        )
        # Show the layout actually in force, not the stored key: unset is "",
        # and a key saved under a since-lapsed tier is no longer an option, so
        # either would render a select with nothing selected while the address
        # page shows the default.
        self.initial["preferred_layout"] = profile.preferred_layout_or_default()
