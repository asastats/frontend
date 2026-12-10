"""The responses the published OpenAPI schema declares besides the successful ones.

Which endpoint answers what, and why: docs/logbook.md, api/schema.py.

:var ERROR_RESPONSES: documented response by HTTP status
:type ERROR_RESPONSES: dict
:var ACCOUNT_STATUSES: statuses an account endpoint answers besides 200
:type ACCOUNT_STATUSES: tuple
"""

from drf_spectacular.utils import OpenApiResponse

from api.serializers import ErrorSerializer

#: A refused parameter is a list of texts, or an object naming the parameter.
_INVALID = {
    "oneOf": [
        {"type": "array", "items": {"type": "string"}},
        {"type": "object", "additionalProperties": {}},
    ]
}

ERROR_RESPONSES = {
    304: OpenApiResponse(
        description="Not modified: the response still matches `If-None-Match`."
    ),
    400: OpenApiResponse(_INVALID, "A parameter, or the body, is not valid."),
    401: OpenApiResponse(ErrorSerializer, "No valid API token or server key."),
    403: OpenApiResponse(ErrorSerializer, "Your subscription does not include this."),
    404: OpenApiResponse(ErrorSerializer, "Not found."),
    406: OpenApiResponse(ErrorSerializer, "Too many assets asked for."),
    422: OpenApiResponse(
        {"type": "object", "properties": {"detail": {"type": "array", "items": {}}}},
        "A parameter is missing or is not a number.",
    ),
    429: OpenApiResponse(ErrorSerializer, "Too many requests."),
    503: OpenApiResponse(ErrorSerializer, "Unavailable, try again later."),
}

ACCOUNT_STATUSES = (304, 400, 401, 403, 404, 503)


def responses(success, *statuses):
    """Return `extend_schema` responses: `success` for 200, and `statuses`.

    :param success: what 200 carries
    :type success: :class:`rest_framework.serializers.Serializer` or dict
    :param statuses: other HTTP statuses the endpoint answers
    :type statuses: int
    :return: dict
    """
    return {200: success, **{status: ERROR_RESPONSES[status] for status in statuses}}


def one_or_empty(component, empty):
    """Return the responses of an endpoint for one item the account may not hold.

    :param component: the item's component name in the schema
    :type component: str
    :param empty: properties a missing item may carry, when values are converted
    :type empty: dict
    :return: dict
    """
    return responses(
        OpenApiResponse(
            {
                "oneOf": [
                    {"$ref": f"#/components/schemas/{component}"},
                    {
                        "type": "object",
                        "properties": empty,
                        "additionalProperties": False,
                    },
                ]
            },
            "The item, or an object without it if the account does not hold it.",
        ),
        *ACCOUNT_STATUSES,
    )


ONE_ASA = one_or_empty(
    "AsaItem", {"value": {"type": "string"}, "programs": {"type": "array"}}
)
ONE_NFT = one_or_empty("NftItem", {"value": {"type": "string"}})
ONE_NFT_COLLECTION = one_or_empty(
    "NftCollection", {"value": {"type": "string"}, "nfts": {"type": "array"}}
)
