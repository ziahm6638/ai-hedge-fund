from __future__ import annotations

from typing import Any

import pandas as pd


# GICS sector → SPDR Select Sector ETF
SECTOR_ETF_MAP: dict[str, str] = {
    "Technology":             "XLK",
    "Financials":             "XLF",
    "Healthcare":             "XLV",
    "Energy":                 "XLE",
    "Consumer Discretionary": "XLY",
    "Consumer Staples":       "XLP",
    "Industrials":            "XLI",
    "Materials":              "XLB",
    "Utilities":              "XLU",
    "Real Estate":            "XLRE",
    "Communication Services": "XLC",
}

# Static GICS sector lookup for common tickers (fallback before yfinance call)
_STATIC_SECTOR_MAP: dict[str, str] = {
    # Technology
    "AAPL": "Technology", "MSFT": "Technology", "NVDA": "Technology",
    "AMD": "Technology", "INTC": "Technology", "AVGO": "Technology",
    "QCOM": "Technology", "TXN": "Technology", "ORCL": "Technology",
    "CRM": "Technology", "ADBE": "Technology", "NOW": "Technology",
    "IBM": "Technology", "HPQ": "Technology", "CSCO": "Technology",
    # Communication Services
    "GOOGL": "Communication Services", "GOOG": "Communication Services",
    "META": "Communication Services", "NFLX": "Communication Services",
    "SNAP": "Communication Services", "TWTR": "Communication Services",
    "T": "Communication Services", "VZ": "Communication Services",
    "TMUS": "Communication Services", "DIS": "Communication Services",
    # Consumer Discretionary
    "AMZN": "Consumer Discretionary", "TSLA": "Consumer Discretionary",
    "NKE": "Consumer Discretionary", "MCD": "Consumer Discretionary",
    "SBUX": "Consumer Discretionary", "TGT": "Consumer Discretionary",
    "HD": "Consumer Discretionary", "LOW": "Consumer Discretionary",
    "BKNG": "Consumer Discretionary", "MAR": "Consumer Discretionary",
    # Consumer Staples
    "WMT": "Consumer Staples", "PG": "Consumer Staples", "KO": "Consumer Staples",
    "PEP": "Consumer Staples", "COST": "Consumer Staples", "PM": "Consumer Staples",
    "MO": "Consumer Staples", "MDLZ": "Consumer Staples", "CL": "Consumer Staples",
    # Healthcare
    "JNJ": "Healthcare", "UNH": "Healthcare", "PFE": "Healthcare",
    "ABBV": "Healthcare", "MRK": "Healthcare", "LLY": "Healthcare",
    "TMO": "Healthcare", "ABT": "Healthcare", "MDT": "Healthcare",
    "BMY": "Healthcare", "AMGN": "Healthcare", "GILD": "Healthcare",
    "ISRG": "Healthcare", "CVS": "Healthcare", "CI": "Healthcare",
    # Financials
    "JPM": "Financials", "BAC": "Financials", "WFC": "Financials",
    "GS": "Financials", "MS": "Financials", "C": "Financials",
    "BRK.B": "Financials", "AXP": "Financials", "V": "Financials",
    "MA": "Financials", "BLK": "Financials", "SCHW": "Financials",
    # Energy
    "XOM": "Energy", "CVX": "Energy", "COP": "Energy",
    "SLB": "Energy", "EOG": "Energy", "MPC": "Energy",
    "PSX": "Energy", "VLO": "Energy", "OXY": "Energy",
    # Industrials
    "CAT": "Industrials", "DE": "Industrials", "BA": "Industrials",
    "GE": "Industrials", "HON": "Industrials", "MMM": "Industrials",
    "UPS": "Industrials", "FDX": "Industrials", "LMT": "Industrials",
    "RTX": "Industrials", "NOC": "Industrials",
    # Materials
    "LIN": "Materials", "APD": "Materials", "SHW": "Materials",
    "NUE": "Materials", "FCX": "Materials", "DOW": "Materials",
    "DD": "Materials", "NEM": "Materials",
    # Utilities
    "NEE": "Utilities", "DUK": "Utilities", "SO": "Utilities",
    "D": "Utilities", "EXC": "Utilities", "AEP": "Utilities",
    # Real Estate
    "AMT": "Real Estate", "PLD": "Real Estate", "EQIX": "Real Estate",
    "CCI": "Real Estate", "SPG": "Real Estate", "O": "Real Estate",
}


def get_sector_for_ticker(ticker: str) -> str:
    if ticker in _STATIC_SECTOR_MAP:
        return _STATIC_SECTOR_MAP[ticker]
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        sector = info.get("sector") or info.get("sectorKey") or ""
        if sector:
            return sector
    except Exception:
        pass
    return "Unknown"


def classify_sector_trend(sector: str, etf_return_20d: float) -> dict[str, Any]:
    if etf_return_20d >= 0.03:
        signal = "bullish"
    elif etf_return_20d <= -0.03:
        signal = "bearish"
    else:
        signal = "neutral"

    return {
        "sector": sector,
        "etf": SECTOR_ETF_MAP.get(sector, "N/A"),
        "etf_return_20d": etf_return_20d,
        "signal": signal,
        "reasoning": f"{sector} sector ETF {SECTOR_ETF_MAP.get(sector, 'N/A')} 20d return {etf_return_20d:.1%}",
    }


def get_sector_etf_trends(end_date: str) -> dict[str, dict[str, Any]]:
    import yfinance as yf

    cutoff = pd.to_datetime(end_date)
    start = (cutoff - pd.Timedelta(days=45)).strftime("%Y-%m-%d")
    end = cutoff.strftime("%Y-%m-%d")

    etf_tickers = list(SECTOR_ETF_MAP.values())
    data = yf.download(etf_tickers, start=start, end=end, progress=False, auto_adjust=True)

    closes = data["Close"] if "Close" in data.columns else data
    closes = closes.dropna(how="all")

    if len(closes) < 21:
        raise ValueError(f"Insufficient sector ETF history (only {len(closes)} rows)")

    results: dict[str, dict[str, Any]] = {}
    for sector, etf in SECTOR_ETF_MAP.items():
        if etf not in closes.columns:
            continue
        col = closes[etf].dropna()
        if len(col) < 21:
            continue
        ret = float(col.iloc[-1] / col.iloc[-21] - 1.0)
        results[sector] = classify_sector_trend(sector, ret)

    return results
