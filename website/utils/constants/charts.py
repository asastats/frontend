"""Module containing chart constants."""

HIDE_LAST_PERCENT = 0.005
PIE_CHART_MAXIMUM_ITEMS = 15
ASASTATS_COLORS = ("#575757", "#00c896", "#005a34", "#ababab")
ASASTATS_COLOR_OTHERS = ASASTATS_COLORS[-1]
DISTRIBUTION_COLORS = {
    "Balance": "#005a34",
    "Staked": "#00c896",
    "Liquidity": "#575757",
    "DeFi": "#ababab",
    "Stable & wrapped": "#8a3fbf",
}
# label -> `utils.structs.Consolidated` field; same order as DISTRIBUTION_COLORS
DISTRIBUTION_KEYS = {
    "Balance": "balance",
    "Staked": "staked",
    "Liquidity": "liquidity",
    "DeFi": "defi",
    "Stable & wrapped": "stable",
}
CHART_NFT_COLOR = "#c82500"
DISTINCT_COLORS = (
    "#e6194B",
    "#3cb44b",
    "#ffe119",
    "#4363d8",
    "#f58231",
    "#42d4f4",
    "#f032e6",
    "#fabed4",
    "#469990",
    "#dcbeff",
    "#9A6324",
    "#fffac8",
    "#800000",
    "#aaffc3",
    "#000075",
    "#a9a9a9",
    "#ffffff",
    "#000000",
)
DISTINCT_COLORS_2 = (
    "#b86e80",
    "#7aa680",
    "#c1b66e",
    "#7d89b3",
    "#be9476",
    "#7db2bd",
    "#bc77b8",
    "#866587",
    "#8d7b82",
    "#65716e",
    "#847b8f",
    "#746565",
    "#8f8e7e",
    "#736565",
    "#6f8f7d",
    "#656568",
    "#2f2f2f",
    "#777777",
    "#000000",
)
