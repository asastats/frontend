"""Module containing api app's serializers."""

from algosdk.constants import ADDRESS_LEN
from django.conf import settings
from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework.serializers import (
    BooleanField,
    CharField,
    ChoiceField,
    DecimalField,
    FloatField,
    IntegerField,
    ListField,
    Serializer,
    StringRelatedField,
    URLField,
)

from api.data import (
    API_EXAMPLE_ADDRESS1,
    API_EXAMPLE_ADDRESS2,
    API_EXAMPLE_ADDRESS3,
    API_EXAMPLE_BUNDLE1,
    API_EXAMPLE_NFD_NAME1,
    API_EXAMPLE_NFD_NAME2,
    NFT_SALE_TYPES,
)
from api.position_id import annotate_positions


# # ERRORS
@extend_schema_serializer(component_name="Error")
class ErrorSerializer(Serializer):
    """Describe a refusal, for the schema.

    :var ErrorSerializer.detail: what went wrong, in the caller's language
    :type ErrorSerializer.detail: :class:`CharField`
    :var ErrorSerializer.code: machine-readable reason, with some refusals
    :type ErrorSerializer.code: :class:`CharField`
    """

    detail = CharField()
    code = CharField(required=False)


# # INPUT
@extend_schema_serializer(
    component_name="AddressesInput",
    examples=[
        OpenApiExample("Single address", value={"addresses": API_EXAMPLE_ADDRESS1}),
        OpenApiExample(
            "Addresses",
            value={"addresses": f"{API_EXAMPLE_ADDRESS1};{API_EXAMPLE_ADDRESS2}"},
        ),
        OpenApiExample(
            "NFD name",
            value={"addresses": f"{API_EXAMPLE_NFD_NAME1}"},
        ),
        OpenApiExample(
            "Addresses and names",
            value={
                "addresses": (
                    f"{API_EXAMPLE_ADDRESS1} {API_EXAMPLE_NFD_NAME1} "
                    f"{API_EXAMPLE_ADDRESS2}"
                )
            },
        ),
        OpenApiExample(
            "NFD names",
            value={"addresses": f"{API_EXAMPLE_NFD_NAME1},{API_EXAMPLE_NFD_NAME2}"},
        ),
    ],
)
class BundleHashFromAddressesSerializer(Serializer):
    """Serialize collection of addresses and .algo names.

    :var BundleRetrieveSerializer.addresses: collection of public Algorand addresses
    :type BundleRetrieveSerializer.addresses: :class:`CharField`
    """

    addresses = CharField()


@extend_schema_serializer(
    component_name="Bundle",
    examples=[
        OpenApiExample("Regular bundle", value={"bundle": API_EXAMPLE_BUNDLE1}),
        OpenApiExample("From address", value={"bundle": API_EXAMPLE_ADDRESS1}),
        OpenApiExample("From NFD name", value={"bundle": API_EXAMPLE_ADDRESS3}),
    ],
)
class BundleHashSerializer(Serializer):
    """Serialize bundle hash.

    :var BundleRetrieveSerializer.bundle: unique hash for public Algorand addresses
    :type BundleRetrieveSerializer.bundle: :class:`CharField`
    """

    bundle = CharField(min_length=40, max_length=ADDRESS_LEN)


@extend_schema_serializer(component_name="NfdName")
class NfdNameSerializer(Serializer):
    """Serialize .algo name.

    :var NfdNameSerializer.nfd_name: NFD .algo name
    :type NfdNameSerializer.nfd_name: :class:`CharField`
    """

    nfd_name = CharField(max_length=ADDRESS_LEN)


@extend_schema_serializer(component_name="NftSaleType")
class NftSaleTypeQuerySerializer(Serializer):
    type = ChoiceField(required=False, choices=NFT_SALE_TYPES)


# # PROVIDERS
@extend_schema_serializer(component_name="Provider")
class ProviderSerializer(Serializer):
    """Serialize dApp provider.

    :var ProviderSerializer.name: provider's unique name
    :type ProviderSerializer.name: :class:`CharField`
    :var ProviderSerializer.info: provider's information
    :type ProviderSerializer.info: :class:`CharField`
    """

    name = CharField()
    info = CharField(required=False)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: provider's serializer instance
        :type instance: :class:`ProviderSerializer`
        :var result: provider  serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {key: value for key, value in result.items() if value is not None}


# # ASA
@extend_schema_serializer(component_name="Phrase")
class PhraseSerializer(Serializer):
    """Describe the English of a text with values in it, for the schema.

    :var PhraseSerializer.msgid: the text, its values as `{}` placeholders
    :type PhraseSerializer.msgid: :class:`CharField`
    :var PhraseSerializer.args: the values
    :type PhraseSerializer.args: :class:`ListField`
    :var PhraseSerializer.plural: the text's plural form
    :type PhraseSerializer.plural: :class:`CharField`
    :var PhraseSerializer.count: the number that picks the form
    :type PhraseSerializer.count: :class:`IntegerField`
    """

    msgid = CharField()
    args = ListField(child=CharField())
    plural = CharField(required=False)
    count = IntegerField(required=False)


@extend_schema_serializer(component_name="AsaProgram")
class AsaProgramSerializer(Serializer):
    """Serialize dApp program object.

    :var AsaProgramSerializer.type: program's type
    :type AsaProgramSerializer.type: :class:`CharField`
    :var AsaProgramSerializer.name: program's name
    :type AsaProgramSerializer.name: :class:`CharField`
    :var AsaProgramSerializer.provider: program's provider
    :type AsaProgramSerializer.provider: :class:`ProviderSerializer`
    :var AsaProgramSerializer.url: program's URL
    :type AsaProgramSerializer.url: :class:`URLField`
    :var AsaProgramSerializer.code: unique program's code
    :type AsaProgramSerializer.code: :class:`CharField`
    """

    type = CharField(required=False)
    name = CharField(required=False)
    provider = ProviderSerializer(required=False)
    url = URLField(required=False)
    code = CharField(required=False)
    name_phrase = PhraseSerializer(required=False)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: ASA program's serializer instance
        :type instance: :class:`AsaProgramSerializer`
        :var result: ASA program  serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {key: value for key, value in result.items() if value is not None}


@extend_schema_serializer(component_name="UserAsaProgramDistributionLink")
class DistributionLinkSerializer(Serializer):
    """Serialize dApp program distribution link object.

    :var DistributionLinkSerializer.provider: program distribution's provider
    :type DistributionLinkSerializer.provider: :class:`ProviderSerializer`
    :var DistributionLinkSerializer.text: program distribution's link text
    :type DistributionLinkSerializer.text: :class:`CharField`
    :var DistributionLinkSerializer.url: program distribution's URL
    :type DistributionLinkSerializer.url: :class:`URLField`
    """

    provider = ProviderSerializer()
    text = CharField()
    url = URLField()


@extend_schema_serializer(component_name="UserAsaProgramDistribution")
class DistributionSerializer(Serializer):
    """Serialize asset dApp program distribution object.

    :var DistributionSerializer.value: asset's value in ALGO
    :type DistributionSerializer.value: :class:`DecimalField`
    :var DistributionSerializer.amount: asset's amount
    :type DistributionSerializer.amount: :class:`IntegerField`
    :var DistributionSerializer.links: program distribution link serializer
    :type DistributionSerializer.links: :class:`DistributionLinkSerializer`
    """

    value = DecimalField(max_digits=20, decimal_places=6)
    amount = IntegerField()
    link = DistributionLinkSerializer()


@extend_schema_serializer(component_name="LinkedData")
class LinkedDataSerializer(Serializer):
    """Serialize data linked to ASA program item.

    :var LinkedDataSerializer.provider: linked data's provider serializer
    :type LinkedDataSerializer.provider: :class:`ProviderSerializer`
    :var LinkedDataSerializer.text: linked data accompanied text
    :type LinkedDataSerializer.text: str
    :var LinkedDataSerializer.link: link to provider's website
    :type LinkedDataSerializer.link: :class:`URLField`
    :var LinkedDataSerializer.value: asset's value in ALGO
    :type LinkedDataSerializer.value: :class:`DecimalField`
    :var LinkedDataSerializer.amount: asset's amount
    :type LinkedDataSerializer.amount: :class:`IntegerField`
    :var LinkedDataSerializer.balance: asset's balance
    :type LinkedDataSerializer.balance: :class:`IntegerField`
    :var LinkedDataSerializer.info: addintional information for linked data
    :type LinkedDataSerializer.info: str
    :var LinkedDataSerializer.id: unique identifier for linked data
    :type LinkedDataSerializer.id: str
    :var LinkedDataSerializer.share: percentage of the source token held there
    :type LinkedDataSerializer.share: :class:`DecimalField`
    """

    provider = ProviderSerializer(required=False)
    text = CharField()
    link = URLField(required=False)
    value = DecimalField(max_digits=20, decimal_places=6, required=False)
    amount = IntegerField(required=False)
    balance = IntegerField(required=False)
    info = CharField(required=False)
    id = IntegerField(required=False)
    share = DecimalField(max_digits=5, decimal_places=2, required=False)
    info_phrase = PhraseSerializer(required=False)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: linked data's serializer instance
        :type instance: :class:`LinkedDataSerializer`
        :var result: linked data serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {key: value for key, value in result.items() if value is not None}


@extend_schema_serializer(component_name="UserAsaProgram")
class AsaItemProgramSerializer(Serializer):
    """Serialize asset dApp program object.

    :var AsaItemProgramSerializer.program: program's serializer
    :type AsaItemProgramSerializer.program: :class:`ProgramSerializer`
    :var AsaItemProgramSerializer.value: asset's value in ALGO
    :type AsaItemProgramSerializer.value: :class:`DecimalField`
    :var AsaItemProgramSerializer.amount: asset's amount
    :type AsaItemProgramSerializer.amount: :class:`IntegerField`
    :var AsaItemProgramSerializer.proxy: placeholder
    :type AsaItemProgramSerializer.proxy: :class:`StringRelatedField`
    :var AsaItemProgramSerializer.distribution: user's program distribution serializer
    :type AsaItemProgramSerializer.distribution: :class:`DistributionSerializer`
    :var AsaItemProgramSerializer.linked: serilazer of data linked to ASA item program
    :type AsaItemProgramSerializer.linked: :class:`LinkedDataSerializer`
    :var AsaItemProgramSerializer.pid: position's stable identifier
    :type AsaItemProgramSerializer.pid: :class:`CharField`
    :var AsaItemProgramSerializer.pid_ambiguous: whether `pid` names more than one
    :type AsaItemProgramSerializer.pid_ambiguous: :class:`BooleanField`
    """

    program = AsaProgramSerializer()
    value = DecimalField(max_digits=20, decimal_places=6, required=False)
    amount = IntegerField(required=False)
    proxy = StringRelatedField(many=True, required=False)
    distribution = DistributionSerializer(many=True, required=False)
    linked = LinkedDataSerializer(many=True, required=False)
    # Declared so the schema documents them, read-only so DRF does not reach
    # into an instance that has no such attribute: a position is identifiable
    # only together with its asset, which this serializer never sees.
    # :class:`AsaItemSerializer` fills in the real values afterwards.
    pid = CharField(read_only=True, required=False)
    pid_ambiguous = BooleanField(read_only=True, required=False)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: ASA item program's serializer instance
        :type instance: :class:`AsaItemProgramSerializer`
        :var result: ASA item program serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {key: value for key, value in result.items() if value is not None}


@extend_schema_serializer(component_name="OffchainLink")
class AsaLinkSerializer(Serializer):
    """Serialize dApp program object.

    :var AsaLinkSerializer.provider: link's provider serializer
    :type AsaLinkSerializer.provider: :class:`ProviderSerializer`
    :var AsaLinkSerializer.link: link to ASA page on provider's website
    :type AsaLinkSerializer.link: :class:`URLField`
    :var AsaLinkSerializer.title: link's description
    :type AsaLinkSerializer.title: :class:`URLField`
    """

    provider = ProviderSerializer()
    link = URLField()
    title = CharField()
    title_phrase = PhraseSerializer(required=False)


@extend_schema_serializer(component_name="Asa")
class AsaSerializer(Serializer):
    """Serialize ASA object.

    :var AsaSerializer.id: asset's unique identifier
    :type AsaSerializer.id: :class:`IntegerField`
    :var AsaSerializer.name: asset's name
    :type AsaSerializer.name: :class:`CharField`
    :var AsaSerializer.unit: asset's unit name
    :type AsaSerializer.unit: :class:`CharField`
    :var AsaSerializer.total: asset's total supply
    :type AsaSerializer.total: :class:`IntegerField`
    :var AsaSerializer.decimals: asset's number of digits after decimal point
    :type AsaSerializer.decimals: :class:`IntegerField`
    :var AsaSerializer.url: asset's URL field
    :type AsaSerializer.url: :class:`CharField`
    :var AsaSerializer.links: asset's offchain links
    :type AsaSerializer.links: :class:`AsaLinkSerializer`
    :var AsaSerializer.category: "stable" for stablecoins and wrapped assets
    :type AsaSerializer.category: :class:`CharField`
    """

    id = IntegerField()
    name = CharField(allow_null=True)
    unit = CharField(allow_null=True)
    total = IntegerField()
    decimals = IntegerField()
    url = CharField(allow_null=True)
    links = AsaLinkSerializer(many=True)
    # the engine's; null for other assets and from an older engine
    category = CharField(required=False, allow_null=True)


@extend_schema_serializer(component_name="AsaItem")
class AsaItemSerializer(Serializer):
    """Serialize account's ASA item.

    :var AsaItemSerializer.value: asset's total value in ALGO
    :type AsaItemSerializer.value: :class:`DecimalField`
    :var AsaItemSerializer.asset: asset's serializer
    :type AsaItemSerializer.asset: :class:`AsaSerializer`
    :var AsaItemSerializer.amount: asset's total amount
    :type AsaItemSerializer.amount: :class:`IntegerField`
    :var AsaItemSerializer.price: ASA's price in ALGO
    :type AsaItemSerializer.price: :class:`DecimalField`
    :var AsaItemSerializer.programs: collection of asset's program serializers
    :type AsaItemSerializer.programs: :class:`AsaItemProgramSerializer`
    """

    value = DecimalField(max_digits=20, decimal_places=6, required=False)
    asset = AsaSerializer()
    amount = IntegerField(required=False)
    price = DecimalField(max_digits=20, decimal_places=6, required=False, allow_null=True)
    programs = AsaItemProgramSerializer(many=True)

    def to_representation(self, instance):
        """Serialize, then give every position a stable identifier.

        Done here rather than on :class:`AsaItemProgramSerializer` because a
        position is only identifiable together with its asset, and this is the
        first place both are in hand. Working on the serialized output also
        keeps it independent of whatever shape the engine hands in.

        :param instance: ASA item's serializer instance
        :type instance: :class:`AsaItemSerializer`
        :return: dict
        """
        result = super().to_representation(instance)
        asset = result.get("asset") or {}
        annotate_positions(asset.get("id"), result.get("programs"))
        return result


# # NFT
@extend_schema_serializer(component_name="NftCurrency")
class NftCurrencySerializer(Serializer):
    """Serialize NFT currency object.

    :var NftCurrencySerializer.amount: currency's amount
    :type NftCurrencySerializer.amount: :class:`IntegerField`
    :var NftCurrencySerializer.asset: asset's serializer
    :type NftCurrencySerializer.asset: :class:`AsaSerializer`
    """

    amount = IntegerField()
    asset = AsaSerializer(allow_null=True)


@extend_schema_serializer(component_name="NftListing")
class NftListingSerializer(Serializer):
    """Serialize NFT listing object.

    :var NftListingSerializer.price: NFT's listed price in ALGO
    :type NftListingSerializer.price: :class:`DecimalField`
    :var NftListingSerializer.market: NFT market provider's serializer
    :type NftListingSerializer.market: :class:`ProviderSerializer`
    :var NftListingSerializer.link: link to listed NFT's page on NFT market website
    :type NftListingSerializer.link: :class:`URLField`
    :var NftListingSerializer.currency: NFT listing's currency object
    :type NftListingSerializer.currency: :class:`NftCurrencySerializer`
    """

    price = DecimalField(max_digits=20, decimal_places=6)
    market = ProviderSerializer()
    link = URLField()
    currency = NftCurrencySerializer(allow_null=True)


@extend_schema_serializer(component_name="NftPurchase")
class NftPurchaseSerializer(Serializer):
    """Serialize NFT purchase object.

    :var NftPurchaseSerializer.price: NFT's listed price in ALGO
    :type NftPurchaseSerializer.price: :class:`DecimalField`
    :var NftPurchaseSerializer.market: NFT market provider's serializer
    :type NftPurchaseSerializer.market: :class:`ProviderSerializer`
    :var NftPurchaseSerializer.link: link to transaction's page in blockchain explorer
    :type NftPurchaseSerializer.link: :class:`URLField`
    :var NftPurchaseSerializer.epoch: seconds since epoch when purchase happened
    :type NftPurchaseSerializer.epoch: :class:`IntegerField`
    :var NftPurchaseSerializer.currency: NFT purchase's currency object
    :type NftPurchaseSerializer.currency: :class:`NftCurrencySerializer`
    """

    price = DecimalField(max_digits=20, decimal_places=6)
    market = ProviderSerializer()
    link = URLField()
    epoch = IntegerField()
    currency = NftCurrencySerializer(allow_null=True)


@extend_schema_serializer(component_name="NftTrait")
class NftTraitSerializer(Serializer):
    """Serialize NFT trait object.

    :var NftTraitSerializer.name: NFT trait name
    :type NftTraitSerializer.name: :class:`CharField`
    :var NftTraitSerializer.value: NFT trait value
    :type NftTraitSerializer.value: :class:`CharField`
    """

    name = CharField()
    value = CharField()


@extend_schema_serializer(component_name="NftUrl")
class NftUrlSerializer(Serializer):
    """Serialize NFT URL object.

    :var NftUrlSerializer.typ: NFT URL type
    :type NftUrlSerializer.typ: :class:`CharField`
    :var NftUrlSerializer.url: URL value
    :type NftUrlSerializer.url: :class:`URLField`
    """

    typ = CharField()
    url = CharField()


@extend_schema_serializer(component_name="Nft")
class NftSerializer(Serializer):
    """Serialize NFT object.

    :var NftSerializer.id: unique NFT identifier
    :type NftSerializer.id: :class:`IntegerField`
    :var NftSerializer.name: NFT's name
    :type NftSerializer.name: :class:`CharField`
    :var NftSerializer.unit: NFT's unit name
    :type NftSerializer.unit: :class:`CharField`
    :var NftSerializer.total: NFT's total supply
    :type NftSerializer.total: :class:`IntegerField`
    :var NftSerializer.decimals: NFT's number of digits after decimal point
    :type NftSerializer.decimals: :class:`IntegerField`
    :var NftSerializer.creator: NFT's creator address
    :type NftSerializer.creator: :class:`CharField`
    :var NftSerializer.image: relative path to NFT's image representation
    :type NftSerializer.image: :class:`CharField`
    :var NftSerializer.thumbnail: relative path to NFT's thumbnail
    :type NftSerializer.thumbnail: :class:`CharField`
    :var NftSerializer.urls: NFTs URL serializers
    :type NftSerializer.urls: :class:`NftUrlSerializer`
    :var NftSerializer.listings: NFT's listing serializer
    :type NftSerializer.listings: :class:`NftListingSerializer`
    :var NftSerializer.last_purchase: NFT's last purchase serializer
    :type NftSerializer.last_purchase: :class:`NftPurchaseSerializer`
    :var NftSerializer.max_purchase: NFT's maximum purchase serializer
    :type NftSerializer.max_purchase: :class:`NftPurchaseSerializer`
    :var NftSerializer.title: NFT's title metadata
    :type NftSerializer.title: :class:`CharField`
    :var NftSerializer.description: NFT's description attribute
    :type NftSerializer.description: :class:`CharField`
    :var NftSerializer.rarity: NFT's rarity attribute
    :type NftSerializer.rarity: :class:`CharField`
    :var NftSerializer.traits: NFT's traits serializers
    :type NftSerializer.traits: :class:`NftTraitSerializer`
    """

    id = IntegerField()
    name = CharField(required=False)
    unit = CharField(allow_null=True)
    total = IntegerField()
    decimals = IntegerField()
    creator = CharField()
    image = CharField(required=False)
    thumbnail = CharField(required=False)
    urls = NftUrlSerializer(many=True, required=False, allow_null=True)
    listings = NftListingSerializer(many=True, required=False, allow_null=True)
    floor = NftListingSerializer(
        many=True, required=False, allow_null=True
    )  # TODO: will be removed from here
    last_purchase = NftPurchaseSerializer(required=False, allow_null=True)
    max_purchase = NftPurchaseSerializer(required=False, allow_null=True)
    title = CharField(required=False)
    description = CharField(required=False)
    rarity = CharField(required=False)
    traits = NftTraitSerializer(many=True, required=False, allow_null=True)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: ASA item program's serializer instance
        :type instance: :class:`AsaItemProgramSerializer`
        :var result: ASA item program serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {
            key: value
            for key, value in result.items()
            if value is not None or key == "unit"
        }


@extend_schema_serializer(component_name="NftItem")
class NftItemSerializer(Serializer):
    """Serialize user's NFT item object.

    :var NftItemSerializer.value: NFT's value in ALGO
    :type NftItemSerializer.value: :class:`DecimalField`
    :var NftItemSerializer.nft: NFT serializer
    :type NftItemSerializer.nft: :class:`NftSerializer`
    :var NftItemSerializer.amount: NFT's amount
    :type NftItemSerializer.amount: :class:`IntegerField`
    :var NftItemSerializer.price: NFT's price in ALGO
    :type NftItemSerializer.price: :class:`DecimalField`
    """

    value = DecimalField(max_digits=20, decimal_places=6)
    nft = NftSerializer()
    amount = IntegerField()
    price = DecimalField(max_digits=20, decimal_places=6)


@extend_schema_serializer(component_name="NftCollection")
class NftCollectionSerializer(Serializer):
    """Serialize NFT object.

    :var NftCollectionSerializer.value: NFT collection's value in ALGO
    :type NftCollectionSerializer.value: :class:`DecimalField`
    :var NftCollectionSerializer.name: NFT's collection name
    :type NftCollectionSerializer.name: :class:`CharField`
    :var NftCollectionSerializer.amount: total number of NFTs in collection
    :type NftCollectionSerializer.amount: :class:`IntegerField`
    :var NftCollectionSerializer.nfts: collection's NFT item serializers
    :type NftCollectionSerializer.nfts: :class:`NftItemSerializer`
    :var NftCollectionSerializer.floor: collection's minimum price listing
    :type NftCollectionSerializer.floor: :class:`NftListingSerializer`
    """

    value = DecimalField(max_digits=20, decimal_places=6)
    name = CharField()
    amount = IntegerField()
    nfts = NftItemSerializer(many=True)
    #: the collection's id, as the live pass's floor events name it
    id = CharField(allow_null=True, required=False)
    # floor = NftListingSerializer()  # TODO: will be moved here


# # ACCOUNT
@extend_schema_serializer(component_name="EntitiesSerializer")
class EntitiesSerializer(Serializer):
    """Serialize account's programs, providers, and markets.

    :var EntitiesSerializer.programs: account's dApp programs
    :type EntitiesSerializer.programs: :class:`AsaProgramSerializer`
    :var EntitiesSerializer.providers: account's dApp providers
    :type EntitiesSerializer.providers: :class:`ProviderSerializer`
    :var EntitiesSerializer.markets: account's NFT markets
    :type EntitiesSerializer.markets: :class:`ProviderSerializer`
    """

    programs = AsaProgramSerializer(many=True)
    providers = ProviderSerializer(many=True)
    markets = ProviderSerializer(many=True)


@extend_schema_serializer(component_name="NotEvaluatedItem")
class NotevalItemSerializer(Serializer):
    """Serialize not-evaluated asset object.

    :var NotevalItemSerializer.asset: asset's serializer
    :type NotevalItemSerializer.asset: :class:`AsaSerializer`
    :var NotevalItemSerializer.amount: asset's amount
    :type NotevalItemSerializer.amount: :class:`IntegerField`
    :var NotevalItemSerializer.programs: collection of asset's program serializers
    :type NotevalItemSerializer.programs: :class:`AsaItemProgramSerializer`
    """

    id = IntegerField()
    asset = AsaSerializer(allow_null=True)
    amount = IntegerField()
    programs = AsaItemProgramSerializer(many=True)
    reason = CharField()
    note = CharField()


@extend_schema_serializer(component_name="Total")
class TotalSerializer(Serializer):
    """Serialize total object.

    :var TotalSerializer.algo: total ALGO amount
    :type TotalSerializer.algo: :class:`DecimalField`
    :var TotalSerializer.asa: total value of ASAs in ALGO
    :type TotalSerializer.asa: :class:`DecimalField`
    :var TotalSerializer.nft: total value of NFTs in ALGO
    :type TotalSerializer.nft: :class:`DecimalField`
    :var TotalSerializer.total: total account value in ALGO
    :type TotalSerializer.total: :class:`DecimalField`
    :var TotalSerializer.totalusdc: total account value in USDC
    :type TotalSerializer.totalusdc: :class:`DecimalField`
    :var TotalSerializer.priceusdc: current ALGO price in USDC
    :type TotalSerializer.priceusdc: :class:`DecimalField`
    :var TotalSerializer.pricealgo: current USDC price in ALGO
    :type TotalSerializer.pricealgo: :class:`DecimalField`
    :var TotalSerializer.noteval: total number of not evaluated assets
    :type TotalSerializer.noteval: :class:`IntegerField`
    :var TotalSerializer.totalwonft: account's total value without NFTs in ALGO
    :type TotalSerializer.totalwonft: :class:`DecimalField`
    :var TotalSerializer.totalwonftusdc: account's total value without NFTs in USDC
    :type TotalSerializer.totalwonftusdc: :class:`DecimalField`
    """

    algo = DecimalField(max_digits=20, decimal_places=6)
    asa = DecimalField(max_digits=20, decimal_places=6)
    nft = DecimalField(max_digits=20, decimal_places=6)
    total = DecimalField(max_digits=20, decimal_places=6)
    totalusdc = DecimalField(max_digits=20, decimal_places=6)
    priceusdc = DecimalField(max_digits=20, decimal_places=6)
    pricealgo = DecimalField(max_digits=20, decimal_places=6)
    noteval = IntegerField()
    totalwonft = DecimalField(max_digits=20, decimal_places=6)
    totalwonftusdc = DecimalField(max_digits=20, decimal_places=6)


@extend_schema_serializer(component_name="AccountInfo")
class AccountInfoSerializer(Serializer):
    """Serialize account information object.

    :var AccountInfoSerializer.addresses: collection of public addresses
    :type AccountInfoSerializer.addresses: :class:`CharField`
    :var AccountInfoSerializer.bundle: unique hash for public Algorand addresses
    :type AccountInfoSerializer.bundle: :class:`CharField`
    :var AccountInfoSerializer.values_in: currency of all serialized values fields
    :type AccountInfoSerializer.values_in: :class:`ChoiceField`
    :var AccountInfoSerializer.online: does any address participate in consensus
    :type AccountInfoSerializer.online: :class:`BooleanField`
    :var AccountInfoSerializer.points: total number of Algoland points
    :type AccountInfoSerializer.points: :class:`IntegerField`
    """

    addresses = ListField(child=CharField(min_length=ADDRESS_LEN, max_length=ADDRESS_LEN))
    bundle = CharField(min_length=40, max_length=40, allow_null=True)
    values_in = ChoiceField(choices=["ALGO", *settings.FIAT_CURRENCIES])
    online = BooleanField(allow_null=True)
    points = IntegerField()


@extend_schema_serializer(component_name="SystemInfo")
class SystemInfoSerializer(Serializer):
    """Serialize system information object.

    :var SystemInfoSerializer.warning: system's warning message
    :type SystemInfoSerializer.warning: :class:`DecimalField`
    :var SystemInfoSerializer.information: system's information message
    :type SystemInfoSerializer.information: :class:`DecimalField`
    """

    warning = CharField(required=False)
    information = CharField(required=False)

    def to_representation(self, instance):
        """Return collection of non-empty field-value pairs.

        :param instance: system information's serializer instance
        :type instance: :class:`SystemInfoSerializer`
        :var result: system information serializer's field name and value pairs
        :type result: dict
        :return: dict
        """
        result = super().to_representation(instance)
        return {key: value for key, value in result.items() if value is not None}


@extend_schema_serializer(component_name="EvaluatedAccount")
class EvaluatedAccountSerializer(Serializer):
    """Serialize evaluated account.

    :var EvaluatedAccountSerializer.account_info: extra account data serializer
    :type EvaluatedAccountSerializer.account_info: :class:`AccountInfoSerializer`
    :var EvaluatedAccountSerializer.system_info: system info object serializer
    :type EvaluatedAccountSerializer.system_info: :class:`SystemInfoSerializer`
    :var EvaluatedAccountSerializer.total: total values and prices serializer
    :type EvaluatedAccountSerializer.total: :class:`TotalSerializer`
    :var EvaluatedAccountSerializer.asaitems: collection of ASA item serializers
    :type EvaluatedAccountSerializer.asaitems: :class:`AsaItemSerializer`
    :var EvaluatedAccountSerializer.nfts: NFT collection serializers
    :type EvaluatedAccountSerializer.nfts: :class:`NftCollectionSerializer`
    :var EvaluatedAccountSerializer.notevals: collection of Noteval serializers
    :type EvaluatedAccountSerializer.notevals: :class:`NotevalItemSerializer`
    """

    account_info = AccountInfoSerializer()
    system_info = SystemInfoSerializer(required=False)
    total = TotalSerializer()
    asaitems = AsaItemSerializer(many=True)
    nftcollections = NftCollectionSerializer(many=True)
    notevals = NotevalItemSerializer(many=True, required=False)


@extend_schema_serializer(component_name="VestigeAssetPrice")
class VestigeAssetPriceSerializer(Serializer):
    """Describe one price object of the Vestige-compatible prices, for the schema.

    :var VestigeAssetPriceSerializer.network_id: always 0, Algorand mainnet
    :type VestigeAssetPriceSerializer.network_id: :class:`IntegerField`
    :var VestigeAssetPriceSerializer.asset_id: asset identifier, 0 for ALGO
    :type VestigeAssetPriceSerializer.asset_id: :class:`IntegerField`
    :var VestigeAssetPriceSerializer.denominating_asset_id: asset the price is in
    :type VestigeAssetPriceSerializer.denominating_asset_id: :class:`IntegerField`
    :var VestigeAssetPriceSerializer.price: price of one whole unit, 0.0 if none
    :type VestigeAssetPriceSerializer.price: :class:`FloatField`
    :var VestigeAssetPriceSerializer.confidence: 1.0 with a price, 0.0 without
    :type VestigeAssetPriceSerializer.confidence: :class:`FloatField`
    :var VestigeAssetPriceSerializer.total_lockup: whole units in the priced pools
    :type VestigeAssetPriceSerializer.total_lockup: :class:`FloatField`
    """

    network_id = IntegerField()
    asset_id = IntegerField()
    denominating_asset_id = IntegerField()
    price = FloatField()
    confidence = FloatField()
    total_lockup = FloatField()


class PriceAssetSerializer(Serializer):
    """Describe the asset of a price response, for the schema.

    :var PriceAssetSerializer.id: asset identifier, 0 for ALGO
    :type PriceAssetSerializer.id: :class:`IntegerField`
    :var PriceAssetSerializer.name: asset name
    :type PriceAssetSerializer.name: :class:`CharField`
    :var PriceAssetSerializer.unit: asset unit name
    :type PriceAssetSerializer.unit: :class:`CharField`
    :var PriceAssetSerializer.decimals: asset's number of decimals
    :type PriceAssetSerializer.decimals: :class:`IntegerField`
    """

    id = IntegerField()
    name = CharField()
    unit = CharField()
    decimals = IntegerField()


class PriceCandleSerializer(Serializer):
    """Describe one candle, for the schema.

    :var PriceCandleSerializer.t: bucket start, unix seconds
    :type PriceCandleSerializer.t: :class:`IntegerField`
    :var PriceCandleSerializer.o: price in force at the bucket start
    :type PriceCandleSerializer.o: :class:`FloatField`
    :var PriceCandleSerializer.h: highest price in the bucket
    :type PriceCandleSerializer.h: :class:`FloatField`
    :var PriceCandleSerializer.l: lowest price in the bucket
    :type PriceCandleSerializer.l: :class:`FloatField`
    :var PriceCandleSerializer.c: last price in the bucket
    :type PriceCandleSerializer.c: :class:`FloatField`
    :var PriceCandleSerializer.n: price changes in the bucket
    :type PriceCandleSerializer.n: :class:`IntegerField`
    """

    t = IntegerField()
    o = FloatField()
    h = FloatField()
    l = FloatField()  # noqa: E741 - the published key
    c = FloatField()
    n = IntegerField()


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "goBTC daily in USD",
            value={
                "asset": {
                    "id": 386192725,
                    "name": "goBTC",
                    "unit": "goBTC",
                    "decimals": 8,
                },
                "quote": "usd",
                "interval": "1d",
                "as_of": 1795910400,
                "next": None,
                "candles": [
                    {
                        "t": 1795824000,
                        "o": 94197.0,
                        "h": 96100.5,
                        "l": 93020.1,
                        "c": 95510.2,
                        "n": 37,
                    }
                ],
            },
        )
    ]
)
class PriceCandlesSerializer(Serializer):
    """Describe a page of candles, for the schema.

    :var PriceCandlesSerializer.asset: the asset priced
    :type PriceCandlesSerializer.asset: :class:`PriceAssetSerializer`
    :var PriceCandlesSerializer.quote: currency the prices are in
    :type PriceCandlesSerializer.quote: :class:`CharField`
    :var PriceCandlesSerializer.interval: bucket length
    :type PriceCandlesSerializer.interval: :class:`CharField`
    :var PriceCandlesSerializer.as_of: second up to which prices are known
    :type PriceCandlesSerializer.as_of: :class:`IntegerField`
    :var PriceCandlesSerializer.next: `start` of the following page, or null
    :type PriceCandlesSerializer.next: :class:`IntegerField`
    :var PriceCandlesSerializer.candles: the page's candles
    :type PriceCandlesSerializer.candles: :class:`PriceCandleSerializer`
    """

    asset = PriceAssetSerializer()
    quote = CharField()
    interval = CharField()
    as_of = IntegerField()
    next = IntegerField(allow_null=True)
    candles = PriceCandleSerializer(many=True)


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Asset supply",
            value={
                "asset_id": 386192725,
                "decimals": 8,
                "total": "21000000.00000000",
                "circulating": "105.50000000",
                "circulating_share": 0.0,
                "method": "reserve",
                "reserve": "20999894.50000000",
                "burned": "0.00000000",
            },
        )
    ]
)
class AssetSupplySerializer(Serializer):
    """Describe an asset's supply, for the schema.

    :var AssetSupplySerializer.method: "arc62" or "reserve"
    :type AssetSupplySerializer.method: :class:`CharField`
    """

    asset_id = IntegerField()
    decimals = IntegerField()
    total = CharField()
    circulating = CharField()
    circulating_share = FloatField()
    method = CharField()
    reserve = CharField(allow_null=True)
    burned = CharField(allow_null=True)


class AssetValueVenueSerializer(Serializer):
    """One pool's part of a Maximum Value Engine value, for the schema."""

    name = CharField()
    amount = IntegerField()
    value = FloatField()


class AssetValueSerializer(Serializer):
    """An asset amount's Maximum Value Engine value (#48), for the schema."""

    asset_id = IntegerField()
    amount = IntegerField()
    currency = CharField()
    value = FloatField()
    proxy = BooleanField()
    venues = AssetValueVenueSerializer(many=True)


class StakingOptionSerializer(Serializer):
    """Describe one open staking pool, for the schema.

    :var StakingOptionSerializer.kind: "stake", "farm" or "liquid"
    :type StakingOptionSerializer.kind: :class:`CharField`
    """

    provider = CharField()
    name = CharField()
    kind = CharField()
    app_id = IntegerField()
    url = CharField()


class AssetStakingSerializer(Serializer):
    """Describe an asset's open staking pools, for the schema."""

    asset_id = IntegerField()
    options = StakingOptionSerializer(many=True)
