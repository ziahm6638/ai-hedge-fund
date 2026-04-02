from langchain_core.messages import HumanMessage

from src.agents.macro_regime import macro_regime_agent


def _state():
    return {
        "messages": [HumanMessage(content="test")],
        "data": {
            "tickers": ["AAPL", "MSFT"],
            "start_date": "2024-03-01",
            "end_date": "2024-03-31",
            "analyst_signals": {},
        },
        "metadata": {"show_reasoning": False},
    }


def test_macro_regime_agent_emits_per_ticker_signal_shape(monkeypatch):
    monkeypatch.setattr(
        "src.agents.macro_regime.build_macro_context",
        lambda end_date: {
            "regime": "risk_on",
            "signal": "bullish",
            "confidence": 87,
            "reasoning": "SP500 strong, VIX low, rates stable",
            "metrics": {"sp500_return_20d": 0.08, "vix_level": 13.0, "dgs10_change_20d": 0.01},
        },
    )

    result = macro_regime_agent(_state())
    signals = result["data"]["analyst_signals"]["macro_regime_agent"]

    assert set(signals.keys()) == {"AAPL", "MSFT"}
    assert signals["AAPL"]["signal"] == "bullish"
    assert signals["AAPL"]["confidence"] == 87
    assert "SP500" in signals["AAPL"]["reasoning"]


def test_macro_regime_agent_falls_back_to_neutral_on_missing_data(monkeypatch):
    monkeypatch.setattr("src.agents.macro_regime.build_macro_context", lambda end_date: (_ for _ in ()).throw(RuntimeError("boom")))

    result = macro_regime_agent(_state())
    signals = result["data"]["analyst_signals"]["macro_regime_agent"]

    assert signals["AAPL"]["signal"] == "neutral"
    assert signals["MSFT"]["signal"] == "neutral"


def test_macro_agent_is_registered_in_analyst_config():
    from src.utils.analysts import ANALYST_CONFIG

    assert "macro_regime" in ANALYST_CONFIG
