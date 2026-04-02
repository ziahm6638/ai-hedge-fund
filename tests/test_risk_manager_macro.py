from src.agents.risk_manager import calculate_macro_risk_multiplier


def test_macro_bearish_reduces_limits():
    assert calculate_macro_risk_multiplier({"signal": "bearish"}) == 0.8


def test_macro_bullish_slightly_increases_limits():
    assert calculate_macro_risk_multiplier({"signal": "bullish"}) == 1.05


def test_macro_neutral_keeps_limits_unchanged():
    assert calculate_macro_risk_multiplier({"signal": "neutral"}) == 1.0


def test_missing_macro_signal_defaults_to_neutral_multiplier():
    assert calculate_macro_risk_multiplier({}) == 1.0
    assert calculate_macro_risk_multiplier(None) == 1.0
