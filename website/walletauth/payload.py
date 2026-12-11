"""Module containing the check of the JSON body the wallet endpoints are sent."""

from rest_framework.exceptions import ParseError

from utils.helpers import is_storable_text

#: Every field of these bodies that has to be text.
TEXT_FIELDS = ("address", "chain", "nonce", "next", "signedTransaction", "signature")


def request_payload(request):
    """Return the body of `request`, refusing one that is not an object of texts.

    :param request: incoming request
    :type request: :class:`rest_framework.request.Request`
    :return: dict
    """
    payload = request.data
    if not hasattr(payload, "get"):
        raise ParseError()

    for field in TEXT_FIELDS:
        value = payload.get(field)
        if value is not None and not is_storable_text(value):
            raise ParseError()

    return payload
