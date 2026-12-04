"""Module containing Django templates filters and tags for the website."""

import hashlib

from django.conf import settings
from django.contrib.humanize.templatetags.humanize import intcomma
from django.template import Library
from django.template.defaultfilters import floatformat
from django.utils.formats import number_format
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe
from django.utils.translation import gettext, ngettext

from core.appclient import widget_hidden
from core.exportpermissions import tier_allows
from utils import explorers as explorer_constants
from utils.constants.charts import PIE_CHART_MAXIMUM_ITEMS
from utils.constants.core import DEFAULT_EXPLORER, ELEMENTS_STYLING, USDC_ID
from utils.helpers import bundle_from_addresses, nft_floor_price
from widgethost.access import can_access_widget

register = Library()

#: what the engine sends as an NFT listing's link when the NFT waits to be
#: claimed (engine's `DOWNBAD_CLAIM_URL`); keep the two in step
CLAIM_LINKS = ("https://www.downbad.farm/me?tab=offers",)

#: The most decimal places an amount is ever *shown* with.
#:
#: An ASA may declare up to 19, and printing them all makes a holdings list
#: unreadable: the figure that matters is the size of the holding, and six
#: places of a token worth a fraction of a cent is noise that pushes the unit
#: name out of the row. Four is what the Materialize design showed and what the
#: rebuild is expected to keep.
#:
#: This caps the *display* only. The division below still uses the asset's own
#: decimals, because that is what turns base units into a quantity - capping it
#: there would report the wrong number rather than a shorter one.
MAX_AMOUNT_DECIMALS = 4
#: The grid is five wide and mirrored, so three columns decide a whole icon.
IDENTICON_GRID = 5
IDENTICON_COLUMNS = (IDENTICON_GRID + 1) // 2
#: The allocation categories, in the order the band draws them. The keys match
#: the ``--c-*`` custom properties and the ``.cat-*`` classes in ``input.css``,
#: and the order matches ``utils.structs.Consolidated`` so the two cannot drift.
ALLOCATION_BANDS = (
    ("balance", "Balance"),
    ("staked", "Staked"),
    ("liquidity", "Liquidity"),
    ("defi", "DeFi"),
    ("stable", "Stable & wrapped"),
    ("nft", "NFT"),
)


@register.filter
def widget_shown(request, name):
    """Return False if widget `name` is switched off for the app `request` came from.

    Keyed on ``request`` so it fails open: a render without one shows everything.

    :param request: Django request object, or None
    :type request: :class:`django.http.HttpRequest`
    :param name: widget name
    :type name: str
    :return: bool
    """
    return not widget_hidden(request, name)


@register.filter
def dict_get(mapping, key):
    """Return value from dict-like ``mapping`` for given ``key``.

    Replaces the legacy ``dict_value`` filter. Used for color-slot lookups
    keyed by asset id, where Django's dotted access doesn't reach
    (numeric keys aren't valid attribute names).

    :param mapping: dict to look up in
    :type mapping: dict
    :param key: lookup key
    :return: value at key, or empty string if missing
    """
    # Not just `is None`: Django resolves a variable that is absent from the
    # context to `string_if_invalid`, which is `""` by default -- so a template
    # rendered before its slot map arrives hands this a string. The historic
    # widget streams each batch of rows as its own websocket message, so the
    # AttributeError that followed took the socket down instead of rendering a
    # row without a colour.
    if not hasattr(mapping, "get"):
        return ""
    return mapping.get(key, "")


@register.filter
def asa_icon(asaitem):
    """Return the absolute CDN path to the icon for an asaitem.

    For non-USDC assets, look for a provider override match in three places
    (in order): explicit provider name on any program, the asset's display
    name, and linked URLs on programs. The redundancy matches how the
    serialized payload describes Lofty/ANote assets: some entries carry the
    provider explicitly, some only the linked URL, some only the asset name
    prefix. Falls back to the standard per-asset thumbnail path.

    :param asaitem: serialized asaitem
    :type asaitem: dict
    :return: str
    """
    asset = asaitem.get("asset") or {}
    asset_id = asset.get("id")
    base_url = settings.BASE_CDN_URL.rstrip("/")

    if asset_id != USDC_ID:
        signals = []
        asset_name = asset.get("name") or ""
        signals.append(asset_name)
        for program_entry in asaitem.get("programs") or []:
            program = program_entry.get("program") or {}
            provider = program.get("provider") or {}
            signals.append(provider.get("name") or "")
            for ld in program_entry.get("linked") or []:
                signals.append(ld.get("link") or "")

        blob = " ".join(signals).lower()
        if "lofty" in blob:
            return f"{base_url}/icons/providers/lofty.png"
        if "anote" in blob or "anmc" in (asset.get("unit") or "").lower():
            return f"{base_url}/icons/providers/anote.png"

    return f"{base_url}/icons/{asset_id}t.png"


@register.filter
def provider_icon(name):
    """Return the absolute CDN path to a provider's small icon.

    The existing convention is ``/icons/providers/<name>.png`` where
    ``<name>`` is the lowercased provider name with whitespace stripped.
    This matches the legacy ``coinmarketcap.png`` / ``livecoinwatch.png``
    naming derived by hand in the old templates.

    :param name: provider display name from the serialized payload
    :type name: str
    :return: str
    """
    base_url = settings.BASE_CDN_URL.rstrip("/")
    if not name:
        return ""

    return f"{base_url}/icons/providers/{''.join(name.lower().split())}.png"


@register.filter
def program_url_title(program):
    """Return the anchor title text for a per-program link.

    Centralises the legacy ``"Go to <provider> application"`` boilerplate
    that the old templates inlined into every per-key branch.

    :param program: serialized program object (``asaitem.programs[i].program``)
    :type program: dict
    :return: str
    """
    name = (
        (program or {}).get("provider", {}).get("name")
        or (program or {}).get("name")
        or "provider"
    )
    return gettext("Go to %(name)s application") % {"name": name}


@register.filter
def bundle_hash(collection):
    """Return bundle hash from provided addresses collection.

    :param collection: collection of public Algorand addresses
    :type collection: list
    :return: str
    """
    return bundle_from_addresses(" ".join(collection))


@register.filter
def dist_height(distchart, max_size=475, min_size=80):
    """Return distribution chart canvas height based on provided object size.

    :param distchart: distribution chart data
    :type distchart: dict
    :param max_size: maximum canvas size
    :type max_size: int
    :param min_size: minimum canvas size
    :type min_size: int
    :return: int
    """
    size = len(distchart.get("labels", []))
    if size < 2:
        return min_size

    elif size > PIE_CHART_MAXIMUM_ITEMS - 2:
        return max_size

    return min_size + int((size - 1) * (max_size - min_size) / PIE_CHART_MAXIMUM_ITEMS)


@register.filter
def historic_access(profile, size):
    """Return True if provided ``profile`` can access historic widget for ``size``.

    :param profile: user profile instance
    :type profile: class:`core.models.Profile`
    :param size: number of Algorand addresses
    :type size: int
    :return: Boolean
    """
    return profile.can_access_historic_widget(size) if profile is not None else False


@register.filter
def pnl_access(profile, size):
    """Return True if provided ``profile`` can access the P&L widget for ``size``.

    :param profile: user profile instance, or a falsy value without one
    :type profile: class:`core.models.Profile`
    :param size: number of Algorand addresses
    :type size: int
    :return: Boolean
    """
    return bool(profile) and can_access_widget("pnl", profile, size)


@register.filter
def historic_data(collection):
    """Return historic widget URL suffix and bundle length from provided arguments.

    :param collection: collection of Algorand addresses
    :type collection: list
    :return: two-tuple
    """
    return bundle_hash(collection), len(collection)


@register.filter
def integer_comma(value):
    """Return provided integer ``value`` to string with thousand separators.

    :param value: value to format
    :type value: int
    :return: string
    """
    return intcomma(value)


@register.filter
def list_item(collection, index):
    """Return value from list at provided index.

    :param collection: collection of items
    :type collection: list
    :param index: index in list to fetch value for
    :type index: int
    :return: int/str
    """
    return collection[index] if index < len(collection) else ""


@register.filter
def amount_repr(amount, decimals):
    """Return amount divided with ten on provided decimals.

    Shown with at most :data:`MAX_AMOUNT_DECIMALS` places, and with fewer when
    the asset declares fewer: a two-decimal asset is still shown with two.

    :param amount: asset amount
    :type amount: int
    :param decimals: number of decimal places
    :type decimals: int
    :var places: decimal places to display, the asset's own or the cap
    :type places: int
    :return: string
    """
    try:
        # `max(..., 0)` because a negative would reach `floatformat` as the
        # string "--3g", which formats nothing and returns the value untouched
        # rather than raising - a silent wrong answer instead of the "0" below.
        places = min(max(int(decimals), 0), MAX_AMOUNT_DECIMALS)
        return floatformat(int(amount) / (10 ** int(decimals)), f"-{places}g")
    except (ValueError, TypeError):
        return "0"


@register.filter
def share_repr(share):
    """Return linked data's `share` percentage as text, "<0.01%" for a tiny one.

    :param share: percentage with two decimal places
    :type share: str or float
    :var number: share as a number
    :type number: float
    :return: str
    """
    try:
        number = float(share)
    except (ValueError, TypeError):
        return ""

    return "<0.01%" if number < 0.01 else f"{number:.2f}%"


@register.filter
def is_distribution(name):
    """Return True if provided name represents a distributed pool.

    :param name: pool name
    :type name: str
    :return: Boolean
    """
    split = name.split("-")
    return len(split) == 2 and split[0] == split[1]


@register.filter
def short_address(address):
    """Return short representation of provided address.

    :param address: Algorand address
    :type address: str
    :return: str
    """
    return address[:5] + "..." + address[-5:]


@register.filter
def short_addresses(addresses):
    """Return short representation of provided addresses.

    :param addresses: Algorand addresses separated by space
    :type addresses: str
    :return: str
    """
    return "\n".join(
        address[:5] + "..." + address[-5:] for address in addresses.split(" ")
    )


@register.filter
def identicon(addresses, size=32):
    """Return an inline SVG identifying ``addresses``, derived from them alone.

    **Nothing is stored and nothing is uploaded.** A digest supplies the colour
    and which of fifteen cells are filled, and the grid is mirrored so the
    result reads as a mark rather than as noise.

    Two theming rules it must obey, because this is drawn in 57 of them:

    * the plate is `currentColor` at low opacity, so it follows the text colour
      behind it rather than assuming a light page;
    * the cells are a fixed mid lightness, which holds contrast on a dark
      background and on a light one. Hue is the only thing the digest chooses,
      so no address can land on an unreadable colour.

    `sha256` rather than `hash()`, which Python salts per process: the icon has
    to be the same in every worker and after every restart.

    :param addresses: Algorand address, or addresses separated by spaces
    :type addresses: str
    :param size: rendered width and height in pixels
    :type size: int
    :return: SafeString
    """
    # Normalised for the same reason `_live_pages` normalises: a stray space is
    # a different string, and a bundle whose icon changed because somebody
    # retyped its addresses with two spaces would look like a different bundle.
    normalised = " ".join((addresses or "").split())
    if not normalised:
        return mark_safe("")

    digest = hashlib.sha256(normalised.encode()).digest()
    hue = int.from_bytes(digest[:2], "big") % 360

    cells = set()
    for index in range(IDENTICON_GRID * IDENTICON_COLUMNS):
        if not digest[index + 2] & 1:
            continue
        row, column = divmod(index, IDENTICON_COLUMNS)
        cells.add((column, row))
        cells.add((IDENTICON_GRID - 1 - column, row))

    return format_html(
        '<svg class="identicon shrink-0" width="{}" height="{}" '
        'viewBox="0 0 {} {}" role="img" aria-hidden="true" focusable="false">'
        '<rect width="{}" height="{}" rx="1" fill="currentColor" '
        'opacity=".08"/>{}</svg>',
        int(size),
        int(size),
        IDENTICON_GRID,
        IDENTICON_GRID,
        IDENTICON_GRID,
        IDENTICON_GRID,
        format_html_join(
            "",
            '<rect x="{}" y="{}" width="1" height="1" fill="hsl({} 58% 52%)"/>',
            ((column, row, hue) for column, row in sorted(cells)),
        ),
    )


@register.filter
def split_by_space(addresses):
    """Return collection of addresses from space-separated ``addresses``.

    :param addresses: Algorand addresses separated by space
    :type addresses: str
    :return: list
    """
    return addresses.split(" ")


@register.filter
def strid(prefix, number):
    """Return string created from provided string prefix and integer.

    :param prefix: prefix of the future string
    :type prefix: str
    :param number: integer part of the future string
    :type number: int
    :return: string
    """
    return "{}{}".format(prefix, number)


@register.filter
def get_styling(elem, key):
    """Return style for the argument.

    :param elem: field element
    :type elem: dictionary
    :param key: key to look for
    :type key: string
    :return: type/style for provided key
    """
    return ELEMENTS_STYLING.get(elem, {}).get(key, "")


@register.filter
def has_styling(elem):
    """Return True if there's styling for element.

    :param elem: field element
    :type elem: dict
    :return: Boolean
    """
    return ELEMENTS_STYLING.get(elem, False)


@register.filter
def invert_price(price):
    """Return 1/price (or 0 when price is missing/zero).

    Used by the per-distribution price line in ``snippets/asas/program.html``.
    ``price`` is the parent asaitem's ``price`` field, ALGO per 1 unit of
    asset; inverting it gives asset units per 1 ALGO, which is the form the
    website renders (e.g. ``0.10966392 USDC/ALGO``).

    :param price: Decimal/string/float price value
    :return: 1/price as a float, or 0.0 if price is falsy or non-numeric
    """
    if not price:
        return 0.0
    try:
        p = float(price)
    except (TypeError, ValueError):
        return 0.0
    if p == 0:
        return 0.0
    return 1.0 / p


@register.filter
def is_negative(value):
    """Return True if ``value`` parses as a strictly negative number.

    Used by ``snippets/asas/program.html`` to detect borrow / debt /
    loss programs whose ``prog.value`` and ``prog.amount`` come back
    negative from the V2 serializer. The template wraps such values
    in parens and applies the ``myred-text`` CSS class.

    :param value: numeric value as int, float, Decimal, or string
    :return: True if value < 0, False otherwise (including unparseable)
    """
    if value is None:
        return False
    try:
        return float(value) < 0
    except (TypeError, ValueError):
        return False


@register.filter
def abs_value(value):
    """Return the absolute value of ``value``, or 0 if unparseable.

    Used by ``snippets/asas/program.html`` to display the magnitude of
    negative amounts (e.g. borrowed asset amount) inside parens without
    a stray minus sign: the parens and the ``myred-text`` styling already
    carry the negative.

    For int input returns an int (so it composes cleanly with
    ``amount_repr`` which expects ``int(amount) / 10**decimals``);
    for non-int input returns a float.

    :param value: numeric value as int, float, Decimal, or string
    :return: type matching the input where possible
    """
    if value is None:
        return 0

    try:
        if isinstance(value, int):
            return abs(value)

        return abs(float(value))

    except (TypeError, ValueError):
        return 0


@register.filter
def legs_text(legs):
    """Return a live log event's legs as one phrase, such as "1.5 ALGO, 20 USDC".

    :param legs: the event's legs, each with ``amount``, ``name`` and ``decimals``
    :type legs: list
    :var parts: each leg's text
    :type parts: list
    :return: str
    """
    parts = []
    for leg in legs or []:
        if leg.get("name") and leg.get("decimals") is not None:
            amount = amount_repr(abs_value(leg.get("amount")), leg["decimals"])
            parts.append(f"{amount} {leg['name']}")
        else:
            parts.append(gettext("an asset"))
    return ", ".join(parts)


@register.simple_tag
def dist_price(d, decimals):
    """Per-distribution-entry implied ALGO price.

    Used by ``snippets/asas/program.html`` to render a price line for
    each row inside a program's distribution breakdown. Prior to this
    fix the template reused the parent asaitem's top-level ``price``
    for every row in the loop, so all distribution rows displayed the
    same (wrong) price. This tag computes the price from the specific
    distribution entry's own ``value`` (ALGO) and ``amount`` (raw
    asset units), scoped per-iteration.

    :param d: single distribution dict from ``prog.distribution``;
        must contain ``value`` (ALGO amount, numeric or numeric
        string) and ``amount`` (raw integer asset units, matching the
        same encoding as ``prog.amount`` elsewhere in this template)
    :param decimals: asset.decimals, used to convert the raw integer
        ``amount`` into asset-unit terms
    :return: float price (ALGO per 1 asset unit), or None if the
        entry is missing data, malformed, or amount is zero
    """
    try:
        amount_units = float(d["amount"]) / (10 ** int(decimals))
        if not amount_units:
            return None
        return float(d["value"]) / amount_units
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


@register.filter
def export_access(profile, size):
    """Gate B: may this browsing user export a bundle of ``size``?"""
    return tier_allows(profile.permission, size) if profile is not None else False


@register.filter
def export_capability(deployment_permission, size):
    """Gate A: is this deployment entitled to export a bundle of ``size``?"""
    return tier_allows(deployment_permission, size)


# # EXPLORERS
def _viewer_explorer(context, override=""):
    """Resolve the explorer key to use for the current render.

    Resolution order, first hit wins: an explicit ``override`` argument; a
    ``preferred_explorer`` value placed directly in the template context (used
    by the historic widget, which renders over a WebSocket with no ``request``);
    the authenticated viewer's saved preference; otherwise the default. Anonymous
    or unauthenticated viewers always get the default, so public pages keep
    showing Allo.

    :param context: the template context
    :type context: dict
    :param override: explicit explorer key, if a caller wants to force one
    :type override: str
    :return: a key guaranteed to exist in the explorer registry
    :rtype: str
    """
    if override:
        return explorer_constants.normalized_explorer(override)

    explicit = context.get("preferred_explorer")
    if explicit:
        return explorer_constants.normalized_explorer(explicit)

    request = context.get("request")
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        profile = getattr(user, "profile", None)
        if profile is not None:
            return profile.preferred_explorer_or_default()

    return DEFAULT_EXPLORER


@register.simple_tag(takes_context=True)
def explorer_url(context, entity, value, explorer=""):
    """Return the viewer's explorer URL for ``entity`` and ``value``.

    ``entity`` is one of ``"address"``, ``"asset"``, ``"transaction"``,
    ``"application"``.

    :param context: the template context (carries the viewer)
    :type context: dict
    :param entity: blockchain entity kind
    :type entity: str
    :param value: address, asset id, transaction id, or application id
    :param explorer: optional explicit explorer key override
    :type explorer: str
    :return: str
    """
    return explorer_constants.explorer_link(
        _viewer_explorer(context, explorer), entity, value
    )


@register.simple_tag(takes_context=True)
def explorer_base(context, explorer=""):
    """Return the viewer's explorer base URL (provider home).

    Used for the native-ALGO / bundle cases that link to the explorer root
    instead of a specific entity.

    :param context: the template context
    :type context: dict
    :param explorer: optional explicit explorer key override
    :type explorer: str
    :return: str
    """
    return explorer_constants.explorer_base(_viewer_explorer(context, explorer))


@register.simple_tag(takes_context=True)
def explorer_name(context, explorer=""):
    """Return the viewer's explorer display name (e.g. ``"Allo"``).

    :param context: the template context
    :type context: dict
    :param explorer: optional explicit explorer key override
    :type explorer: str
    :return: str
    """
    return explorer_constants.explorer_name(_viewer_explorer(context, explorer))


@register.simple_tag(takes_context=True)
def explorer_tx_path(context, explorer=""):
    """Return the viewer's explorer transaction path segment (e.g. ``"tx/"``).

    Handed to the swap controller via a data attribute so the success link
    follows the viewer's chosen explorer.

    :param context: the template context
    :type context: dict
    :param explorer: optional explicit explorer key override
    :type explorer: str
    :return: str
    """
    return explorer_constants.explorer_path(
        _viewer_explorer(context, explorer), "transaction"
    )


@register.simple_tag(takes_context=True)
def program_url(context, program_url):
    """Return provided program URL or its failback link in block explorer.

    :param context: the template context (carries the viewer)
    :type context: dict
    :param program_url: fully formatted URL or an explorer marker
    :type program_url: str
    :return: str
    """
    return explorer_constants.marker_link(_viewer_explorer(context, ""), program_url)


@register.filter
def is_claim_link(link):
    """Return True if an NFT listing `link` is where its owner claims the NFT.

    :param link: listing URL or explorer marker
    :type link: str
    :return: bool
    """
    return link in CLAIM_LINKS


@register.filter
def is_escrow_link(link):
    """Return True if an NFT listing `link` is an abandoned market's escrow.

    :param link: listing URL or explorer marker
    :type link: str
    :return: bool
    """
    return explorer_constants.is_escrow_marker(link)


@register.filter
def program_groups(programs):
    """Group an asset's positions by the program holding them, with subtotals.

    **By program, not by venue**, and the distinction is not pedantic:
    ``program.name`` is a venue for most position types but is the category
    "Liquidity" for liquidity positions, with the venue in ``program.code``.
    Calling this a venue grouping would be dishonest, and splitting `code` on
    whitespace to recover one would be guessing at a string the engine never
    promised the shape of.

    Grouping happens here rather than in the view because it is presentation,
    and the serialized payload is shared with the JSON API.

    Order is first appearance, not value: the payload arrives ordered by the
    engine and the toolbar sorts later, both together.

    A position with no program name is its own group under the empty string,
    which the template renders as the asset's own balance.

    :param programs: one asaitem's ``programs`` list
    :type programs: list
    :var groups: program name mapped to its accumulating group
    :type groups: dict
    :return: list of dicts with ``name``, ``url``, ``positions`` and ``total``
    :rtype: list
    """
    groups = {}
    for program in programs or ():
        source = program.get("program") or {}
        name = source.get("name") or ""
        group = groups.setdefault(
            name, {"name": name, "url": source.get("url"), "positions": [], "total": 0}
        )
        group["positions"].append(program)
        try:
            group["total"] += float(program.get("value") or 0)
        except (TypeError, ValueError):
            # A value the engine could not evaluate contributes nothing to the
            # subtotal rather than discarding the whole group's arithmetic.
            pass
    return list(groups.values())


@register.filter
def defer_items(collections):
    """Whether collection bodies should be left to the fetch-on-open.

    **The fold hides rows; it does not stop them being rendered**, and the
    fetch on open replaces them anyway.

    Conditional rather than always, because the rendered items are what let the
    NFT filter match inside a collection nobody has opened: ``showMatchedNodes``
    pairs a thumbnail's ``t<id>`` with its item's ``f<id>``. Under the
    threshold that markup is cheap and the filter keeps working; over it the
    page does not work at all, and a filter that misses unopened collections is
    the better failure.

    :param collections: the page's NFT collections
    :type collections: list
    :return: bool
    """
    try:
        count = len(collections)
    except TypeError:
        return False
    return count > settings.ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS


@register.filter
def beyond(rows, shown):
    """Return how many of ``rows`` sit past the first ``shown``.

    Django's ``add`` filter cannot subtract one variable from another, which is
    the whole reason this exists.

    Never negative: a section shorter than its first batch has nothing beyond
    it, and "Show -3 more assets" is worse than showing no control at all.

    :param rows: the section's rows
    :type rows: list
    :param shown: how many are shown before the control
    :type shown: int
    :return: int
    """
    try:
        return max(len(rows) - int(shown), 0)
    except (TypeError, ValueError):
        return 0


@register.filter
def next_batch(rows, shown):
    """Return how many rows the *next* press of "Show more" reveals.

    Both designs reveal one batch per press, and a batch is the same size as the
    first fold -- so this is :func:`beyond` capped at ``shown``.

    Its own filter rather than the tail count, because the tail is what the
    label used to say and it was wrong: "Show 39 more assets" over a control
    that reveals twenty is a promise the control does not keep. The scripts
    already rewrote the label to the batch on the first repaint, so the served
    page was the one screen where the number was false -- which is the screen
    every reader sees first.

    :param rows: the section's rows
    :type rows: list
    :param shown: the batch size, which is also the first fold
    :type shown: int
    :return: int
    """
    try:
        return min(beyond(rows, shown), max(int(shown), 0))
    except (TypeError, ValueError):
        return 0


@register.filter
def length_is_at_most(rows, shown):
    """Return whether the server's fold leaves none of ``rows`` folded.

    :param rows: the section's rows
    :type rows: list
    :param shown: the server's fold size
    :type shown: int
    :return: bool
    """
    return beyond(rows, shown) == 0


@register.filter
def holdings_amount(asaitem):
    """Return an asaitem's holding as a plain number, for sorting on.

    The toolbar sorts by Holdings, and the only holding figure on the page is
    ``amount_repr``'s output -- "1,234.5678", grouped for reading. Parsing that
    back in the browser means agreeing with Django's thousands separator
    forever, and the separator is locale-dependent. This emits the same number
    ungrouped, into a data attribute nobody reads.

    Raw ``amount`` cannot be used instead: it is in the asset's base units, so
    an asset with 6 decimals sorts a million places above one with 0 holding
    the same quantity.

    :param asaitem: one entry from account.asaitems
    :type asaitem: dict
    :var decimals: the asset's decimal places
    :type decimals: int
    :return: str
    """
    try:
        decimals = int((asaitem.get("asset") or {}).get("decimals") or 0)
        return repr(int(asaitem.get("amount") or 0) / (10**decimals))
    except (AttributeError, TypeError, ValueError):
        return "0"


def _number(value):
    """Return ``value`` as a float, or 0.0 if it is not one.

    The payload is not uniform -- an asset's value arrives as a float and an
    NFT floor as a decimal string -- and every figure this module renders has
    to survive one that arrived as neither. Module level rather than nested in
    the one filter that first needed it, because three now do and a second copy
    is a second rule.

    :param value: a figure in whatever form the payload carries it
    :return: float
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _collection_totals(collection):
    """Return ``(estimate, floor)`` for one NFT collection, as floats.

    :param collection: one entry from account.nftcollections
    :type collection: dict
    :var floor: summed floor price across the collection's items
    :type floor: float
    :return: tuple of two floats
    """
    # Through `nft_floor_price`, so this reads the full payload's `floor`
    # listings and the light payload's `floor_price` alike. Deliberately *not*
    # multiplied by the item's amount, which is what the floor chart does -- a
    # divergence that predates the light payload and is preserved rather than
    # quietly settled here.
    floor = sum(
        nft_floor_price((row or {}).get("nft"))
        for row in (collection or {}).get("nfts") or ()
    )
    return _number((collection or {}).get("value")), floor


@register.filter
def collection_floor(collection):
    """Return a collection's summed floor price.

    The estimate is what the section totals; the floor is what a marketplace
    will pay for the same items today, and the gap between them is the only
    fact about a collection that one figure cannot express. Summed here rather
    than in the template because Django cannot add a list of nested values.

    An item nobody floors contributes nothing, which is right: a floor of zero
    and no floor at all are the same amount of money. The card says which it is
    with a chip, not with the number.

    :param collection: one entry from account.nftcollections
    :type collection: dict
    :return: float
    """
    return _collection_totals(collection)[1]


@register.filter
def collection_above_floor(collection):
    """Return how much of a collection's estimate sits above its floor.

    The second half of the two-part bar. Never negative -- an estimate below
    the floor would draw a bar backwards -- and never quite zero, because a
    flex basis of 0 collapses the whole bar rather than showing one full side.

    :param collection: one entry from account.nftcollections
    :type collection: dict
    :var estimate: the collection's estimated value
    :type estimate: float
    :var floor: the collection's summed floor
    :type floor: float
    :return: float
    """
    estimate, floor = _collection_totals(collection)
    return max(estimate - floor, 0.001)


@register.filter
def floor_price(nft):
    """Return an NFT's floor price, from either payload shape.

    A filter over :func:`utils.helpers.nft_floor_price` so a template can ask
    once instead of branching on which shape it was handed.

    It exists because the obvious template spelling is a trap:
    ``{{ floor.price|default:nft.floor_price }}`` *raises* when `floor_price` is
    absent, because a filter argument that does not resolve propagates
    `VariableDoesNotExist` rather than falling back. That would have broken
    rendering the full records the expand fetch returns - the one payload the
    page still gets with listings on it.

    :param nft: one ``row.nft`` from a collection's items
    :type nft: dict
    :return: float
    """
    return nft_floor_price(nft)


@register.filter
def clears_floor(row):
    """Return True if an NFT's estimate reaches the floor it is priced against.

    A filter rather than a template comparison, because both figures arrive as
    decimal *strings* and ``{% if a > b %}`` compares those lexically: "215.98"
    sorts below "25.00", so the reference address would have read "the estimate
    does not clear it" on an item worth eight times its floor.

    An item with no floor clears nothing, and the template renders a different
    line for that case rather than asking this.

    Reads the floor through :func:`utils.helpers.nft_floor_price`, so it answers
    the same on the light payload - which carries `floor_price` instead of the
    listings. It has to: the template renders "the estimate sits above it" or
    "the estimate does not clear it" from this, and a False that only means
    "this payload does not carry listings" would state the second about every
    floored NFT on the page.

    :param row: one entry from a collection's ``nfts``
    :type row: dict
    :var floor: the item's floor price, from either payload shape
    :type floor: float
    :return: bool
    """
    floor = nft_floor_price((row or {}).get("nft"))
    if not floor:
        return False
    return _number((row or {}).get("price")) >= floor


@register.filter
def beats_last_purchase(nft):
    """Return True if an NFT's best purchase price exceeds its most recent one.

    Both are the same transaction for most items, and showing the pair twice
    says nothing. Worth showing when they differ, because a best price well
    above the last one is the item's own history telling the reader what it has
    been worth.

    A filter for the same reason as :func:`clears_floor`: the prices are decimal
    strings, and ``{% if a > b %}`` compares them lexically -- "9.5" beats
    "210.0". Design 1 makes that comparison in the template and this design does
    not, which is a deliberate divergence rather than drift: the answer there is
    sometimes wrong, and design 1 is finished and not to be edited.

    :param nft: one ``row.nft`` from a collection
    :type nft: dict
    :return: bool
    """
    best = (nft or {}).get("max_purchase") or {}
    last = (nft or {}).get("last_purchase") or {}
    if not best:
        return False
    return _number(best.get("price")) > _number(last.get("price"))


@register.filter
def collection_tile(name):
    """Return the short label for a collection's tile.

    A collection has no logo of its own, so the tile carries initials the way a
    monospaced avatar does. Four characters is what fits the 38px tile at the
    prototype's type size; longer names are cut rather than scaled, because
    shrinking the type to fit makes some tiles unreadable and the rest
    inconsistent.

    Word initials when a name has several words -- "Brave New World" gives
    "BNW", which a reader recognises -- and the leading characters otherwise.

    :param name: the collection's name
    :type name: str
    :var words: the name's whitespace-separated parts
    :type words: list
    :return: str
    """
    words = str(name or "").split()
    if not words:
        return "?"
    if len(words) > 1:
        return "".join(word[0] for word in words[:4]).upper()
    return words[0][:4].upper()


@register.filter
def position_band(program, category=None):
    """Return the allocation category one position belongs to.

    **This rule is reproduced from :mod:`utils.charts` and drift is caught by a
    test, not by a comment.** ``test_dynamic_extras.py`` sums the reference
    payload's positions by this filter and asserts the four totals equal
    ``Consolidated``'s own, so either side changing fails it.

    It is reproduced rather than shared because the four originals are dict
    comprehensions over the whole payload with no per-position function to
    call, and extracting one would mean editing the module design 1's charts
    are built from.

    One deliberate difference: a second ``Balance`` position on the same asset
    lands in no category at all over there, and is labelled ``balance`` here.
    A row on the page must belong to the category a reader would say it
    belongs to.

    :param program: one entry from an asaitem's ``programs``
    :type program: dict
    :param category: the asset's ``category``; "stable" wins over the program
    :type category: str
    :var detail: the position's ``program`` sub-dict
    :type detail: dict
    :var kind: the position's type, e.g. "Balance", "Staked", "Added"
    :type kind: str
    :var name: the position's program name, e.g. "Liquidity", "AlgoRai farm"
    :type name: str
    :return: one of "balance", "staked", "liquidity", "defi", "stable"
    :rtype: str
    """
    if category == "stable":
        return "stable"
    detail = (program or {}).get("program") or {}
    kind = detail.get("type") or ""
    name = detail.get("name") or ""

    if kind == "Balance":
        return "balance"
    if kind == "Staked" and "farm" not in name:
        return "staked"
    if kind == "Added" and name == "Liquidity":
        return "liquidity"
    return "defi"


@register.filter
def breakdown_key(program, counter):
    """Return a key naming one position's breakdown panel, unique on the page.

    **A `pid` is not unique when it is ambiguous**, so an ambiguous position
    falls back to a positional key - and it has to be *two* numbers.
    ``asset.html`` renders positions as a loop inside a loop over program
    groups, so an inner counter alone restarts at 1 in every group and two
    ambiguous positions in different groups collide again. The caller
    namespaces by asset id, so the pair is unique per page.

    Positional is acceptable here and nowhere else in this feature: a breakdown
    panel is opened and closed inside one rendered page, so a key that changes
    on the next render costs nothing. A `pid` that moved between renders would
    silently move a reader's pin to a different position.

    :param program: one serialized entry from an asset's ``programs``
    :type program: dict
    :param counter: positional fallback, as ``"<group>-<position>"``
    :type counter: str
    :return: str
    """
    pid = (program or {}).get("pid")
    if pid and not (program or {}).get("pid_ambiguous"):
        return pid
    return f"n{counter}"


@register.filter
def allocation_bands(consolidated, total):
    """Return the six allocation categories with their values and shares.

    The "where the money is" band, the category figures beside it and the ratio
    donut are three drawings of one set of numbers, so they are computed once
    here rather than three times in the template. A reader who sees the band and
    the figures disagree has no way to tell which one lied.

    ``consolidated`` supplies four categories and ``total`` the fifth: NFTs are
    valued separately from the programs, so
    :class:`utils.structs.Consolidated`'s last field is the NFT *floor*, not the
    NFT holding, and using it here would quietly under-report.

    Shares are of the categories' own sum rather than of ``total.total``. The
    band is a decomposition and its segments have to reach the full width; a
    rounding gap at the right-hand end reads as missing money.

    :param consolidated: consolidated totals
    :type consolidated: :class:`utils.structs.Consolidated`
    :param total: account totals
    :type total: :class:`utils.structs.Total`
    :var values: category key mapped to its value
    :type values: dict
    :var summed: the categories' own sum, the denominator for every share
    :type summed: float
    :return: list of dicts with ``key``, ``label``, ``value`` and ``share``
    :rtype: list
    """
    if consolidated is None:
        return []

    def _field(source, name):
        """Read ``name`` off a namedtuple *or* a dict.

        The two arguments arrive in different shapes and always have:
        ``consolidated`` is a :class:`utils.structs.Consolidated` namedtuple
        built by the view, while ``total`` is ``account.total`` -- a plain dict
        straight out of the serialized payload. Reading both with ``getattr``
        silently returned 0 for every NFT holding, and the band drew four
        categories summing to 100% while omitting what was, on the reference
        address, the largest one.
        """
        if isinstance(source, dict):
            return _number(source.get(name, 0))
        return _number(getattr(source, name, 0))

    values = {
        "balance": _field(consolidated, "balance"),
        "staked": _field(consolidated, "staked"),
        "liquidity": _field(consolidated, "liquidity"),
        "defi": _field(consolidated, "defi"),
        "stable": _field(consolidated, "stable"),
        "nft": _field(total, "nft"),
    }
    # Magnitude, not the signed value: a borrowed position is a negative number
    # and a band cannot be drawn a negative width. It still belongs in the
    # picture, so it contributes its size and keeps its sign in the figure.
    summed = sum(abs(value) for value in values.values())
    return [
        {
            "key": key,
            "label": label,
            "value": values[key],
            "share": (abs(values[key]) / summed * 100) if summed else 0,
        }
        for key, label in ALLOCATION_BANDS
    ]


@register.filter
def in_fiat(fiat, usd):
    """Return `usd` in the reader's `fiat`; a missing `fiat` is USD.

    Used as `{{ fiat|in_fiat:amount }}`: a missing filter input renders, a
    missing filter argument raises. See docs/logbook.md.

    :param fiat: the reader's fiat from `utils.fiat.fiat_for_user`, or ""
    :type fiat: dict
    :param usd: amount in USD
    :type usd: float
    :return: float or None
    """
    rate = fiat.get("rate", 1.0) if isinstance(fiat, dict) else 1.0
    try:
        return float(usd) * float(rate)
    except (TypeError, ValueError):
        return None


@register.simple_tag
def fiat_figure(usd, fiat, arg=-1):
    """Return `usd` in the reader's `fiat`, formatted by `floatformat` with `arg`.

    A tag because its arguments render when missing, as filter arguments do not.

    :param usd: amount in USD, "" when missing
    :type usd: float
    :param fiat: the reader's fiat, "" when missing
    :type fiat: dict
    :param arg: `floatformat` argument
    :type arg: str
    :return: str
    """
    value = in_fiat(fiat, usd)
    return "" if value is None else floatformat(value, arg)


@register.filter
def nft_counts(collections):
    """Return "1,234 NFTs in 56 collections · 12 NFDs" for the NFT section (#29).

    NFD collections (names starting with "NFD ") are counted apart.

    :param collections: the page's NFT collections, dicts or objects
    :type collections: list
    :return: str
    """
    nfts = nfds = groups = 0
    for collection in collections or ():
        get = (
            collection.get
            if isinstance(collection, dict)
            else (lambda key, default=None, item=collection: getattr(item, key, default))
        )
        try:
            amount = int(round(float(get("amount", 0) or 0)))
        except (TypeError, ValueError):
            amount = 0
        if str(get("name", "") or "").startswith("NFD "):
            nfds += amount
        else:
            nfts += amount
            groups += 1

    nft_text = ngettext("%(count)s NFT", "%(count)s NFTs", nfts) % {
        "count": number_format(nfts, force_grouping=True)
    }
    groups_text = ngettext("%(count)s collection", "%(count)s collections", groups) % {
        "count": number_format(groups, force_grouping=True)
    }
    text = gettext("%(nfts)s in %(collections)s") % {"nfts": nft_text, "collections": groups_text}
    if nfds:
        text += " · " + ngettext("%(count)s NFD", "%(count)s NFDs", nfds) % {
            "count": number_format(nfds, force_grouping=True)
        }
    return text
