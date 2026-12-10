"""Module containing api app's URL configurations."""

from django.urls import include, path, re_path
from django_minify_html.decorators import no_html_minification
from drf_spectacular.utils import extend_schema, extend_schema_view
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerSplitView,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api import prices, staking, supply, value
from api import views as api_views
from api.schema import responses

schema_view = SpectacularAPIView.as_view()
# The split view serves its config script as a file: the CSP allows no inline script.
swagger_view = SpectacularSwaggerSplitView.as_view(
    url_name="api_schema", template_name="api/swagger_ui.html"
)
redoc_view = SpectacularRedocView.as_view(
    url_name="api_schema", template_name="api/redoc.html"
)


def _token_view(view):
    """Return `view`, its refusals in the schema.

    :param view: simplejwt's token view class
    :type view: :class:`rest_framework.views.APIView`
    :return: callable
    """
    documented = extend_schema(
        responses=responses(view().get_serializer_class(), 400, 401, 404)
    )
    return extend_schema_view(post=documented)(type(view.__name__, (view,), {})).as_view()


schema_view = no_html_minification(schema_view)
swagger_view = no_html_minification(swagger_view)
redoc_view = no_html_minification(redoc_view)


def _nested_account_patterns(type):
    """Return collection of URL resolvers for provided account type.

    :param type: account type (address, bundle, or NFD name)
    :type type: str
    :return: list
    """
    return [
        path(
            r"",
            getattr(api_views, f"{type}View").as_view(),
            name=f"api_v2_{type.lower()}",
        ),
        path(
            r"asas/",
            getattr(api_views, f"{type}ViewAsas").as_view(),
            kwargs={"id": True},
            name=f"api_v2_{type.lower()}_asas",
        ),
        path(
            r"asas/<int:id>/",
            getattr(api_views, f"{type}ViewAsasAsset").as_view(),
            name=f"api_v2_{type.lower()}_asas_asset",
        ),
        path(
            r"nfts/",
            getattr(api_views, f"{type}ViewNfts").as_view(),
            kwargs={"id": True},
            name=f"api_v2_{type.lower()}_nfts",
        ),
        path(
            r"nfts/<int:id>/",
            getattr(api_views, f"{type}ViewNftsAsset").as_view(),
            name=f"api_v2_{type.lower()}_nfts_asset",
        ),
        path(
            r"nftcollections/",
            getattr(api_views, f"{type}ViewNftCollections").as_view(),
            kwargs={"name": True},
            name=f"api_v2_{type.lower()}_nftcollections",
        ),
        path(
            r"nftcollections/<str:name>/",
            getattr(api_views, f"{type}ViewNftCollectionsCollection").as_view(),
            name=f"api_v2_{type.lower()}_nftcollections_collection",
        ),
        path(
            r"entities/",
            getattr(api_views, f"{type}Entities").as_view(),
            name=f"api_v2_{type.lower()}_entities",
        ),
    ]


urlpatterns = [
    ## Prices and asset facts; first, so no account pattern ever takes them
    path(
        "prices/<int:asset_id>/candles/",
        prices.PriceCandlesView.as_view(),
        name="api_v2_prices_candles",
    ),
    path(
        "prices/<int:asset_id>/daily/",
        prices.PriceDailyView.as_view(),
        name="api_v2_prices_daily",
    ),
    path(
        "prices/<int:asset_id>/chart/",
        prices.PriceChartView.as_view(),
        name="api_v2_prices_chart",
    ),
    path(
        "asas/<int:asset_id>/supply/",
        supply.AssetSupplyView.as_view(),
        name="api_v2_asas_supply",
    ),
    path(
        "asas/<int:asset_id>/staking/",
        staking.AssetStakingView.as_view(),
        name="api_v2_asas_staking",
    ),
    path(
        "asas/<int:asset_id>/value/",
        value.AssetValueView.as_view(),
        name="api_v2_asas_value",
    ),
    ## API
    re_path(r"$", api_views.RawPostView.as_view(), name="api_v2_raw"),
    # `^`, or `include` finds an account anywhere in the path
    re_path(
        r"^(?P<address>[0-9A-Za-z]{58})/",
        include(_nested_account_patterns("Address")),
    ),
    re_path(
        r"^(?P<bundle>[0-9A-Za-z]{40})/",
        include(_nested_account_patterns("Bundle")),
    ),
    re_path(
        r"^(?P<nfd_name>[-\w]*\.*[-\w]+\.(algo|Algo|ALGO))/",
        include(_nested_account_patterns("NfdName")),
    ),
    ## API token
    path("token/", _token_view(TokenObtainPairView), name="token_obtain_pair"),
    path("token/refresh/", _token_view(TokenRefreshView), name="token_refresh"),
    ## OpenAPI schema
    path("schema/", schema_view, name="api_schema"),
    path("schema/swagger-ui/", swagger_view, name="swagger-ui"),
    path("schema/redoc/", redoc_view, name="redoc"),
    path("settings/", api_views.SettingsView.as_view(), name="api_v2_settings"),
    re_path(
        r"(?P<name>[-\w]*\.*[-\w]+)/$",
        api_views.BundleNameView.as_view(),
        name="api_v2_name",
    ),
]
