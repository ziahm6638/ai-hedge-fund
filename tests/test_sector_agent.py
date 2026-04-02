from langchain_core.messages import HumanMessage

from src.agents.sector_context import sector_context_agent


def _state(tickers=None):
    return {
        "messages": [HumanMessage(content="test")],
        "data": {
            "tickers": tickers or ["AAPL", "XOM"],
            "start_date": "2024-03-01",
            "end_date": "2024-03-31",
            "analyst_signals": {},
        },
        "metadata": {"show_reasoning": False},
    }


def test_sector_context_agent_emits_per_ticker_signal_shape(monkeypatch):
    monkeypatch.setattr(
        "src.agents.sector_context.get_sector_etf_trends",
        lambda end_date: {
            "Technology": {"signal": "bullish", "etf_return_20d": 0.06, "etf": "XLK", "sector": "Technology"},
            "Energy":     {"signal": "bearish", "etf_return_20d": -0.05, "etf": "XLE", "sector": "Energy"},
        },
    )
    monkeypatch.setattr("src.agents.sector_context.get_sector_for_ticker", lambda t: {"AAPL": "Technology", "XOM": "Energy"}.get(t, "Unknown"))

    result = sector_context_agent(_state())
    signals = result["data"]["analyst_signals"]["sector_context_agent"]

    assert set(signals.keys()) == {"AAPL", "XOM"}
    assert signals["AAPL"]["signal"] == "bullish"
    assert signals["XOM"]["signal"] == "bearish"
    assert "Technology" in signals["AAPL"]["reasoning"]
    assert "Energy" in signals["XOM"]["reasoning"]


def test_sector_context_agent_unknown_sector_is_neutral(monkeypatch):
    monkeypatch.setattr("src.agents.sector_context.get_sector_etf_trends", lambda end_date: {})
    monkeypatch.setattr("src.agents.sector_context.get_sector_for_ticker", lambda t: "Unknown")

    result = sector_context_agent(_state(["MSFT"]))
    signals = result["data"]["analyst_signals"]["sector_context_agent"]

    assert signals["MSFT"]["signal"] == "neutral"


def test_sector_context_agent_falls_back_on_fetch_error(monkeypatch):
    monkeypatch.setattr(
        "src.agents.sector_context.get_sector_etf_trends",
        lambda end_date: (_ for _ in ()).throw(RuntimeError("network")),
    )

    result = sector_context_agent(_state())
    signals = result["data"]["analyst_signals"]["sector_context_agent"]

    for sig in signals.values():
        assert sig["signal"] == "neutral"


def test_sector_agent_registered_in_analyst_config():
    from src.utils.analysts import ANALYST_CONFIG
    assert "sector_context" in ANALYST_CONFIG
