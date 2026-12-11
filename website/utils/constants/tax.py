"""Module containing tax CSV files creation constants."""

from django.utils.translation import gettext_lazy as _

TAX_FORM_PROVIDERS = [
    ("koinly", "Koinly"),
    ("cryptocom", "Crypto.com"),
    ("cointracker", "CoinTracker"),
    ("cointracking", "CoinTracking"),
]
#: Providers the engine exports; the form refuses and the template greys out the rest.
TAX_FORM_IMPLEMENTED_PROVIDERS = ("koinly", "cointracking")
TAX_FORM_NOT_IMPLEMENTED_ERROR = _("Only Koinly and CoinTracking are available for now.")
TAX_FORM_COINTRACKING_HELP_TEXT = _(
    "CoinTracking: choose UTC as the time zone when importing, and keep your "
    "CoinTracking account currency the same as the currency of the worth amounts "
    "below. Algorand assets other than ALGO, USDC and a few majors are named by "
    "ASA ID (such as A13OCV6K) so CoinTracking cannot mistake them for other coins; "
    "the assets file in the archive lists each one"
)
TAX_FORM_KOINLY_HELP_TEXT = _(
    "Koinly: liquidity pool tokens now keep the same name in all your reports. If you "
    "imported a report made before this change, delete those transactions in Koinly "
    "and import a new full report."
)
TAX_FORM_USE_MVE_HELP_TEXT = _(
    "Select to calculate fiat values concerning available asset AMM liquidity "
    "at that time or leave it unselected for applying asset price per unit only"
)
TAX_FORM_NON_ZERO_HELP_TEXT = _(
    "Select to add an additional CSV file to archive "
    "with only non-zero entries (in USD)"
)

#: `group` choices; the values are the engine's `TAX_GROUP_PERIODS` plus "none" (#1063).
TAX_FORM_GROUP_CHOICES = (
    ("none", _("No grouping")),
    ("week", _("Per week")),
    ("month", _("Per month")),
)
TAX_FORM_GROUP_HELP_TEXT = _(
    "Fewer rows for tax software that charges per row: network fees paid on their own, "
    "and rewards, airdrops and other income that only arrive, become one row per week "
    "or month for each kind and asset. Trades and pool moves are never grouped."
)

#: The processing screen's note; kept in step with TAX_DURATION_MESSAGE (issue #1063).
TAX_PROCESSING_NOTE = _(
    "This can take from a few minutes to many hours. The first report for an address "
    "fetches its whole history from the blockchain; later reports use the stored data. "
    "You can leave this page: when the report is ready, this page and the CSV export "
    "button on the address page offer the download."
)
#: CSV reports kept per reader; starting another deletes the oldest (#1479).
TAX_REPORTS_KEPT = 20
TAX_REPORTS_AGREE_ERROR = _("Accept the agreement statement to download a report.")
TAX_REPORTS_PROCESSING_ERROR = _(
    "A report for this account is already being processed."
)
TAX_REPORTS_START_ERROR = _(
    "The report could not be started. Try again later, or start a full report."
)
TAX_CANCEL_FAILED_MESSAGE = _(
    "The report could not be cancelled; it may have just finished. Reload this page."
)
TAX_DURATION_MESSAGE = _(
    "The procedure entails retrieving every address transaction and handling it "
    "through our engine. The first request for an address will last the longest as "
    "all the related transactions are fetched from the blockchain. In contrast, the "
    "subsequent requests use cached data and the actual process consists only of the "
    "actual evaluation in the engine. (*)\n"
    "The entire procedure could take a few minutes to many hours, depending on whether "
    "it is the first request for an address, the volume of address transactions, and "
    "the number of addresses in our engine's queue.\n"
    "As soon as your report is ready, this page and the CSV export button on the "
    "address page offer the download.\n"
    "(*) All the ASA Stats Governors' addresses and a few hundred other addresses "
    "are prefetched and tested during the development.\n"
)
