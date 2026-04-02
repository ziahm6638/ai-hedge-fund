from src.tools.sector import classify_sector_trend, get_sector_for_ticker, SECTOR_ETF_MAP


def test_sector_etf_map_covers_major_sectors():
    assert "Technology" in SECTOR_ETF_MAP
    assert "Financials" in SECTOR_ETF_MAP
    assert "Energy" in SECTOR_ETF_MAP
    assert "Healthcare" in SECTOR_ETF_MAP
    assert "Industrials" in SECTOR_ETF_MAP


def test_classify_sector_trend_bullish():
    result = classify_sector_trend("Technology", 0.07)
    assert result["signal"] == "bullish"
    assert result["sector"] == "Technology"
    assert result["etf_return_20d"] == 0.07


def test_classify_sector_trend_bearish():
    result = classify_sector_trend("Energy", -0.06)
    assert result["signal"] == "bearish"
    assert result["sector"] == "Energy"


def test_classify_sector_trend_neutral():
    result = classify_sector_trend("Healthcare", 0.01)
    assert result["signal"] == "neutral"


def test_get_sector_for_ticker_known_tickers():
    assert get_sector_for_ticker("AAPL") == "Technology"
    assert get_sector_for_ticker("JPM") == "Financials"
    assert get_sector_for_ticker("XOM") == "Energy"
    assert get_sector_for_ticker("JNJ") == "Healthcare"


def test_get_sector_for_ticker_unknown_returns_unknown():
    result = get_sector_for_ticker("FAKEZZZ999")
    assert result == "Unknown"
