from __future__ import annotations

from io import StringIO
from typing import Any

import pandas as pd
import requests


FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"


def fetch_fred_series(series_id: str) -> pd.Series:
    response = requests.get(FRED_CSV_URL.format(series_id=series_id), timeout=15)
    response.raise_for_status()

    df = pd.read_csv(StringIO(response.text))
    if series_id not in df.columns:
        raise ValueError(f"Series {series_id} missing from FRED response")

    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    df[series_id] = pd.to_numeric(df[series_id], errors="coerce")
    series = df.dropna(subset=["DATE", series_id]).set_index("DATE")[series_id].sort_index()
    if series.empty:
        raise ValueError(f"Series {series_id} returned no usable observations")
    return series


def classify_macro_regime(*, sp500_return_20d: float, vix_level: float, dgs10_change_20d: float) -> dict[str, Any]:
    bearish_votes = 0
    bullish_votes = 0

    if sp500_return_20d <= -0.03:
        bearish_votes += 1
    elif sp500_return_20d >= 0.03:
        bullish_votes += 1

    if vix_level >= 25.0:
        bearish_votes += 1
    elif vix_level <= 17.0:
        bullish_votes += 1

    if dgs10_change_20d >= 0.25:
        bearish_votes += 1
    elif dgs10_change_20d <= 0.05:
        bullish_votes += 1

    if bearish_votes >= 2:
        regime = "risk_off"
        signal = "bearish"
        dominant_votes = bearish_votes
    elif bullish_votes >= 2:
        regime = "risk_on"
        signal = "bullish"
        dominant_votes = bullish_votes
    else:
        regime = "neutral"
        signal = "neutral"
        dominant_votes = max(bearish_votes, bullish_votes, 1)

    confidence = min(95, 50 + dominant_votes * 15)
    reasoning = (
        f"SP500 20d return {sp500_return_20d:.1%}, "
        f"VIX {vix_level:.1f}, "
        f"10Y change {dgs10_change_20d:.2f}"
    )

    return {
        "regime": regime,
        "signal": signal,
        "confidence": confidence,
        "reasoning": reasoning,
        "metrics": {
            "sp500_return_20d": sp500_return_20d,
            "vix_level": vix_level,
            "dgs10_change_20d": dgs10_change_20d,
        },
    }


def build_macro_context(end_date: str) -> dict[str, Any]:
    cutoff = pd.to_datetime(end_date)
    sp500 = fetch_fred_series("SP500")
    vix = fetch_fred_series("VIXCLS")
    dgs10 = fetch_fred_series("DGS10")

    sp500 = sp500.loc[sp500.index <= cutoff]
    vix = vix.loc[vix.index <= cutoff]
    dgs10 = dgs10.loc[dgs10.index <= cutoff]

    if len(sp500) < 21 or len(vix) < 1 or len(dgs10) < 21:
        raise ValueError("Insufficient macro history to build context")

    sp500_return_20d = float(sp500.iloc[-1] / sp500.iloc[-21] - 1.0)
    vix_level = float(vix.iloc[-1])
    dgs10_change_20d = float(dgs10.iloc[-1] - dgs10.iloc[-21])

    return classify_macro_regime(
        sp500_return_20d=sp500_return_20d,
        vix_level=vix_level,
        dgs10_change_20d=dgs10_change_20d,
    )
