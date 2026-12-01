# RETIRED 2026-12-01: use research/round64_data_official.py (official data/daily prices, no Yahoo; Faudel, Nov 30).
"""Rebuilds the data files that research/round64_darwin_sweep.py (and round58) read from /tmp, using yfinance.

Run once in a fresh environment:  python3 research/round64_data.py
Files: /tmp/sz/daily_max.pkl (nuclear + related, OHLCV, auto-adjusted, full history), /tmp/sz/cross.pkl (VIX, NVDA, ...),
/tmp/wide/wide.pkl (tier-2 big stocks since 2006, Yahoo closes), /tmp/wide/sso.pkl (SPY, SSO, 13-week T-bill yield).
A fresh download can differ slightly from the files the 2026-11 results used (Yahoo revises history), so expect small
differences in the third digit, not different conclusions. Existing files are kept unless --force is given.
"""
import os, sys
import pandas as pd
import yfinance as yf

DAILY = ["ACM", "AEE", "AEP", "AMD", "AMZN", "AR", "ASPI", "AVGO", "BHP", "BWXT", "CCJ", "CEG", "CW", "D", "DLR", "DNN", "DTE", "DUK", "ED", "EIX", "EQIX", "EQT", "ETN", "ETR", "EVRG", "EXC", "EXE", "FCX", "FE", "FLR", "GD", "GE", "GEV", "GOOGL", "HII", "HUBB", "IRM", "J", "KBR", "KMI", "LEU", "LHX", "LMT", "LNG", "LTBR", "META", "MOD", "MP", "MSFT", "MTZ", "MU", "NEE", "NNE", "NOC", "NRG", "NVDA", "NVT", "NXE", "OKE", "OKLO", "ORCL", "PCG", "PEG", "PNW", "POWL", "PPL", "PWR", "RIO", "RRC", "SCCO", "SMR", "SO", "SPY", "TECK", "TLN", "TRGP", "TSM", "TT", "UEC", "URA", "URG", "URNM", "UUUU", "VRT", "VST", "WEC", "WMB", "XEL"]
CROSS = ["AMZN", "CL=F", "GOOGL", "HG=F", "KAP.L", "META", "MSFT", "NG=F", "NVDA", "SMH", "SRUUF", "URA", "XLU", "^TNX", "^VIX"]
WIDE = ["AA", "AAPL", "ABBV", "ABNB", "ABT", "ADBE", "AEP", "AIG", "AMD", "AMGN", "AMT", "AMZN", "APD", "AVGO", "AXP", "BA", "BAC", "BIIB", "BLK", "BMY", "C", "CAT", "CCI", "CI", "CL", "CLF", "CMCSA", "COF", "COIN", "COP", "COST", "CRM", "CSCO", "CSX", "CVS", "CVX", "D", "DD", "DE", "DHR", "DIS", "DOW", "DUK", "DVN", "EMR", "EOG", "EQIX", "ETN", "EXC", "F", "FCX", "FDX", "GD", "GE", "GILD", "GIS", "GM", "GOOGL", "GS", "HAL", "HD", "HON", "HUM", "IBM", "INTC", "ISRG", "ITW", "JNJ", "JPM", "KHC", "KMI", "KO", "LIN", "LLY", "LMT", "LOW", "MCD", "MDT", "MET", "META", "MMM", "MO", "MPC", "MRK", "MRNA", "MS", "MSFT", "MU", "NEE", "NEM", "NFLX", "NKE", "NOC", "NSC", "NUE", "NVDA", "O", "ORCL", "OXY", "PEP", "PFE", "PG", "PLD", "PLTR", "PM", "PNC", "PRU", "PSX", "PYPL", "QCOM", "REGN", "ROKU", "RTX", "SBUX", "SCHW", "SHOP", "SLB", "SNAP", "SO", "SPG", "SQ", "SRE", "TGT", "TMO", "TSLA", "TXN", "UBER", "UNH", "UNP", "UPS", "USB", "VLO", "VRTX", "WFC", "WMB", "WMT", "X", "XEL", "XOM", "ZM"]


def _get(path, fn):
    if os.path.exists(path) and "--force" not in sys.argv:
        print("have", path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df = fn()
    df.to_pickle(path)
    print("wrote", path, df.shape)


if __name__ == "__main__":
    _get("/tmp/sz/daily_max.pkl", lambda: yf.download(DAILY, period="max", auto_adjust=True, progress=False, threads=True))
    _get("/tmp/sz/cross.pkl", lambda: yf.download(CROSS, start="2000-01-01", auto_adjust=True, progress=False, threads=True))
    _get("/tmp/wide/wide.pkl", lambda: yf.download(WIDE, start="2006-01-01", auto_adjust=False, progress=False, threads=True))
    _get("/tmp/wide/sso.pkl", lambda: yf.download(["SPY", "SSO", "^IRX"], start="2006-06-01", auto_adjust=True, progress=False)["Close"])
