from src.tools.macro import classify_macro_regime


def test_classify_macro_regime_risk_off():
    regime = classify_macro_regime(
        sp500_return_20d=-0.06,
        vix_level=28.0,
        dgs10_change_20d=0.35,
    )

    assert regime["regime"] == "risk_off"
    assert regime["signal"] == "bearish"
    assert regime["confidence"] >= 80


def test_classify_macro_regime_risk_on():
    regime = classify_macro_regime(
        sp500_return_20d=0.07,
        vix_level=14.0,
        dgs10_change_20d=0.02,
    )

    assert regime["regime"] == "risk_on"
    assert regime["signal"] == "bullish"
    assert regime["confidence"] >= 80


def test_classify_macro_regime_neutral_when_signals_mixed():
    regime = classify_macro_regime(
        sp500_return_20d=0.01,
        vix_level=19.0,
        dgs10_change_20d=0.18,
    )

    assert regime["regime"] == "neutral"
    assert regime["signal"] == "neutral"
