"""ASA Stats permission provider backed by the permission-dapp submodule.

This is ASA-Stats deployment glue. It is imported only when
``settings.PERMISSION_PROVIDER`` names it, so the open frontend never imports it
(nor the permission-dapp submodule) unless this deployment configures it. The
permission-dapp repo stays a pure, standalone smart-contract project with no
Django dependency; the dependency points one way only, this adapter ->
``permissiondapp.dapp.*``, never the reverse.
"""

import base64
from datetime import UTC, datetime

from algosdk.error import AlgodHTTPError
from algosdk.v2client.algod import AlgodClient
from django.conf import settings

from core.permission_provider import PermissionProvider
from core.permission_providers import holdings
from permissiondapp.dapp.configuration import (
    PERMISSION_APP_ID,
    SUBSCRIPTION_PERMISSIONS,
    SUBTOPIA_URL_PREFIX,
)
from permissiondapp.dapp.foundation import (
    check_and_update_permission_dapp_boxes,
)
from permissiondapp.dapp.helpers import (
    box_name_from_address,
    deserialize_values_data,
    environment_variables,
)
from permissiondapp.dapp.network import fetch_subscriptions_for_address
from utils.constants.core import ALGOD_EXCEPTIONS


def _mainnet_algod_client():
    """Return a mainnet Algod client built from the dApp's environment, else settings.

    :var env: permission-dApp environment variables
    :type env: dict
    :return: :class:`AlgodClient`
    """
    env = environment_variables()
    if not env["algod_address_mainnet"]:
        return AlgodClient(settings.ALGOD_TOKEN, settings.ALGOD_URL)

    return AlgodClient(env["algod_token_mainnet"], env["algod_address_mainnet"])


def _format_tier_name_as_link(tier_name):
    """Return Subtopia tier link markup for a tier name.

    :param tier_name: subscription tier name
    :type tier_name: str
    :var app_id: subscription tier's decentralized application identifier
    :type app_id: int
    :return: str
    """
    app_id = next(
        app_id
        for app_id, (_, _, name) in SUBSCRIPTION_PERMISSIONS.items()
        if name == tier_name
    )
    return (
        f'<a href="{SUBTOPIA_URL_PREFIX}{app_id}" target="_blank" rel="noopener" '
        f'title="Open Subtopia.io subscription tier page">{tier_name} tier</a>'
    )


def _format_days_diff_message(timestamp):
    """Return formatted message with difference in days between `timestamp` and now.

    :param timestamp: seconds since epoch value to compare with now
    :type timestamp: int
    :var delta: difference between provided timestamp and now
    :type delta: :class:`datetime.timedelta`
    :return: str
    """
    delta = datetime.fromtimestamp(timestamp, UTC) - datetime.now(UTC)
    return f"expires in {delta.days} days" if delta.days >= 0 else "EXPIRED"


def formatted_subscription_timestamps(subscriptions):
    """Return provided subscriptions with values in a form of days left.

    :param subscriptions: collection of tier names and expiration epochs
    :type subscriptions: dict
    :return: dict
    """
    return {
        _format_tier_name_as_link(tier_name): _format_days_diff_message(timestamp)
        for tier_name, timestamp in subscriptions.items()
    }


def _deserialized_box_value(client, app_id, box_name):
    """Fetch a Permission dApp box value and return its deserialized data.

    :param client: Algorand Node client instance
    :type client: :class:`AlgodClient`
    :param app_id: Permission dApp identifier
    :type app_id: int
    :param box_name: base64 encoded box name
    :type box_name: str
    :var response: application box fetch response
    :type response: dict
    :return: list, or None
    """
    try:
        response = client.application_box_by_name(app_id, box_name)
    except AlgodHTTPError as error:
        # Only a 404 means no box; anything else must not read as "no permission".
        if error.code != 404:
            raise

        return None
    return deserialize_values_data(base64.b64decode(response.get("value")).decode("utf8"))


class PermissionDappProvider(PermissionProvider):
    """Permission backend backed by the on-chain Permission dApp and Subtopia."""

    def votes_and_permission(self, address):
        """Fetch votes and permission for an address from the Permission dApp.

        :param address: public Algorand address
        :type address: str
        :var box_name: base64 encoded box name
        :type box_name: str
        :var values: deserialized box values
        :type values: list
        :return: two-tuple
        """
        box_name = box_name_from_address(address)
        try:
            values = _deserialized_box_value(
                _mainnet_algod_client(), PERMISSION_APP_ID, box_name
            )
        except ALGOD_EXCEPTIONS:  # an unreachable node must not block signing in
            return None

        return tuple(values[:2]) if values is not None else (0, 0)

    def earned_permission(self, profile):
        """Return the permission the profile's ASASTATS holding gives.

        :param profile: authorized profile
        :type profile: :class:`core.models.Profile`
        :return: int
        """
        return holdings.earned_permission(profile)

    def holding_terms(self):
        """Return the published terms for permission from holding.

        :return: dict
        """
        return holdings.holding_terms()

    def holding_status(self, profile):
        """Return what the profile page shows about a holding.

        :param profile: authorized profile
        :type profile: :class:`core.models.Profile`
        :return: dict, or None
        """
        return holdings.holding_status(profile)

    def subscriptions(self, address):
        """Fetch and format the address's subscriptions for the profile page.

        :param address: public Algorand address
        :type address: str
        :var subscriptions: raw subscription data from chain
        :type subscriptions: object
        :return: render-ready collection, or None
        """
        # **An unreachable node is deliberately allowed to 500 this page.**
        # `fetch_subscriptions_for_address` tolerates a node that answers with
        # an error -- it catches AlgodHTTPError per tier and moves on -- but a
        # connection failure, or a misconfigured address, propagates and takes
        # /profile/ down for every authorized reader.
        #
        # That is the choice, made 2026-09-06: rendering the page with the
        # subscriptions block silently missing would tell a paying subscriber
        # that they have no subscription, which is worse than an error page,
        # and an error page is the version somebody notices. Do not "harden"
        # this into a swallowed exception.
        subscriptions = fetch_subscriptions_for_address(_mainnet_algod_client(), address)
        if not subscriptions:
            return None
        return formatted_subscription_timestamps(subscriptions)

    def refresh(self):
        """Update the mainnet Permission dApp boxes from chain.

        :return: None
        """
        check_and_update_permission_dapp_boxes(network="mainnet")

    def tier_link(self, tier_name):
        """Return Subtopia tier link markup for a tier name.

        :param tier_name: subscription tier name
        :type tier_name: str
        :return: str
        """
        return _format_tier_name_as_link(tier_name)
