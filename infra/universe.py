"""Symbols the data store tracks. Add a symbol here and the nightly job picks it up."""

# Daily price history
PRICE_SYMBOLS = [
    # index ETFs
    "SPY", "QQQ", "IWM", "DIA",
    # sectors
    "XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLU", "XLB", "XLRE", "XLC", "SMH",
    # cross-asset proxies for the correlation layer
    "TLT", "IEF", "HYG", "UUP", "GLD", "SLV", "IBIT",
]

# Nightly option-chain snapshots (Cboe delayed quotes). "_VIX" is the VIX index.
CHAIN_SYMBOLS = ["SPY", "QQQ", "IWM", "TLT", "GLD", "_VIX"]

# Chain filter: keep contracts expiring within MAX_DTE days and strikes within
# STRIKE_BAND of spot. Keeps a snapshot near 150 KB instead of several MB.
MAX_DTE = 190
STRIKE_BAND = 0.30
