"""Round 86 (data): daily closes 2007-2026 for the nuclear core and ~90 candidates that might rise when uranium falls
(Faudel, Nov 30 2026: "what if we do the complete opposite, a sector that moves up when uranium is down").
Saves research/next_sector/round86_px.pkl (adjusted closes). yfinance, research use only."""
import os, pickle
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "URA", "URNM", "NLR"]
CANDIDATES = {
    # US sectors and industries
    "XLU": "utilities", "XLP": "consumer staples", "XLV": "health care", "XLE": "energy", "XLF": "financials",
    "XLI": "industrials", "XLB": "materials", "XLK": "technology", "XLY": "consumer discretionary", "XLRE": "real estate",
    "XLC": "communications", "VNQ": "REITs", "ITB": "homebuilders", "KRE": "regional banks", "KIE": "insurance",
    "XOP": "oil & gas producers", "OIH": "oil services", "XME": "metals & mining", "ITA": "aerospace & defense",
    "XAR": "aerospace & defense (equal weight)", "IHE": "pharma", "XBI": "biotech", "IBB": "biotech (large)",
    "XRT": "retail", "PBJ": "food & beverage", "IYT": "transports", "JETS": "airlines", "XTN": "transports (equal)",
    "PHO": "water", "TAN": "solar", "ICLN": "clean energy", "LIT": "lithium", "REMX": "rare earths", "SLX": "steel",
    "COPX": "copper miners", "MOO": "agribusiness", "WOOD": "timber", "SOXX": "semiconductors", "IGV": "software",
    "HACK": "cybersecurity", "SKYY": "cloud", "FDN": "internet", "XHB": "home builders & suppliers", "IYZ": "telecom",
    "BJK": "gaming/casinos", "PEJ": "leisure", "XPH": "pharma (equal weight)", "IHI": "medical devices", "IHF": "health insurers",
    "FXG": "staples (alpha)", "SPLV": "low volatility", "USMV": "min volatility", "QUAL": "quality", "NOBL": "dividend aristocrats",
    "SDY": "dividend", "VIG": "dividend growth", "MTUM": "momentum", "VLUE": "value",
    # gold, metals, commodities
    "GLD": "gold", "SLV": "silver", "GDX": "gold miners", "GDXJ": "junior gold miners", "SIL": "silver miners", "PPLT": "platinum",
    "USO": "oil", "UNG": "natural gas", "DBA": "agriculture", "DBC": "commodities", "CORN": "corn", "WEAT": "wheat",
    "CPER": "copper", "KOL": "coal (to 2020)",
    # bonds, cash, currencies
    "TLT": "long Treasuries", "IEF": "7-10y Treasuries", "SHY": "short Treasuries", "BIL": "T-bills", "TIP": "inflation-linked",
    "LQD": "corporate bonds", "HYG": "junk bonds", "EDV": "extra-long Treasuries", "ZROZ": "zero-coupon long Treasuries",
    "UUP": "US dollar", "FXY": "Japanese yen", "FXF": "Swiss franc", "FXE": "euro",
    # hedges, volatility, alternatives
    "BTAL": "anti-beta (long low-beta, short high-beta)", "SH": "short S&P 500", "PSQ": "short Nasdaq 100", "VIXY": "VIX futures",
    "TAIL": "tail-risk hedge", "DBMF": "managed futures (trend)", "KMLM": "managed futures (KFA)", "CTA": "managed futures (Simplify)",
    "QAI": "hedge-fund replication", "MNA": "merger arbitrage", "BITO": "bitcoin futures",
    # international
    "EEM": "emerging markets", "FXI": "China large caps", "EWJ": "Japan", "EWZ": "Brazil", "INDA": "India", "EWW": "Mexico",
    "RSX": "Russia (to 2022)", "EWC": "Canada", "EWA": "Australia",
    "SPY": "S&P 500", "SSO": "2x S&P 500 (the bot's parking)",
}

if __name__ == "__main__":
    syms = NUCLEAR + list(CANDIDATES)
    px = yf.download(syms, start="2007-01-01", auto_adjust=True, progress=False, threads=True)["Close"]
    px = px.dropna(how="all")
    pickle.dump({"px": px, "names": CANDIDATES, "nuclear": NUCLEAR}, open(os.path.join(HERE, "round86_px.pkl"), "wb"))
    have = {s: str(px[s].first_valid_index().date()) if s in px and px[s].notna().any() else None for s in syms}
    print(len(px), "days;", sum(1 for v in have.values() if v), "of", len(syms), "symbols")
    print({s: d for s, d in have.items() if d is None or d > "2010-12-31"})
