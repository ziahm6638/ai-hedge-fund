from src.agents.risk_manager import calculate_sector_risk_multiplier


def test_sector_bearish_reduces_limits():
    assert calculate_sector_risk_multiplier({"signal": "bearish"}) == 0.85


def test_sector_bullish_slightly_increases_limits():
    assert calculate_sector_risk_multiplier({"signal": "bullish"}) == 1.05


def test_sector_neutral_unchanged():
    assert calculate_sector_risk_multiplier({"signal": "neutral"}) == 1.0


def test_missing_sector_signal_defaults_to_one():
    assert calculate_sector_risk_multiplier({}) == 1.0
    assert calculate_sector_risk_multiplier(None) == 1.0
