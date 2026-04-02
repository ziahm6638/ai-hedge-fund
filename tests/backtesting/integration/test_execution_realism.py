import pandas as pd

from src.backtesting.engine import BacktestEngine
from src.backtesting.types import BacktestRealismConfig
from tests.backtesting.integration.mocks import MockConfigurableAgent


def _df_for(closes: list[float]) -> pd.DataFrame:
    index = pd.date_range("2024-03-01", periods=len(closes), freq="B", tz="UTC")
    return pd.DataFrame(
        {
            "open": closes,
            "close": closes,
            "high": closes,
            "low": closes,
            "volume": [1_000_000] * len(closes),
        },
        index=index,
    )


def test_backtest_charges_daily_financing_for_open_shorts(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_price_data", lambda *args, **kwargs: _df_for([100.0, 100.0, 100.0]))

    tickers = ["AAPL"]
    agent = MockConfigurableAgent(
        [
            {"AAPL": {"action": "short", "quantity": 10}},
            {},
            {},
        ],
        tickers,
    )

    engine = BacktestEngine(
        agent=agent,
        tickers=tickers,
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.5,
        realism_config=BacktestRealismConfig(short_borrow_annual_rate=0.36),
    )

    engine.run_backtest()
    snapshot = engine._portfolio.get_snapshot()

    assert snapshot["positions"]["AAPL"]["short"] == 10
    assert snapshot["financing_costs_paid"] > 0.0


def test_backtest_forces_cover_when_short_book_exceeds_maintenance_margin(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_price_data", lambda *args, **kwargs: _df_for([100.0, 1_000.0, 1_000.0]))

    tickers = ["AAPL"]
    agent = MockConfigurableAgent(
        [
            {"AAPL": {"action": "short", "quantity": 200}},
            {},
            {},
        ],
        tickers,
    )

    engine = BacktestEngine(
        agent=agent,
        tickers=tickers,
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.5,
        realism_config=BacktestRealismConfig(maintenance_margin_requirement=0.3),
    )

    engine.run_backtest()
    snapshot = engine._portfolio.get_snapshot()

    assert snapshot["liquidation_events"]
    assert any(event["reason"] == "maintenance_margin" for event in snapshot["liquidation_events"])
    assert snapshot["positions"]["AAPL"]["short"] == 0


def test_backtest_with_execution_friction_has_lower_equity_than_zero_friction_run(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_price_data", lambda *args, **kwargs: _df_for([100.0, 100.0, 100.0]))

    tickers = ["AAPL"]
    decisions = [
        {"AAPL": {"action": "buy", "quantity": 10}},
        {"AAPL": {"action": "sell", "quantity": 10}},
        {},
    ]

    no_friction_engine = BacktestEngine(
        agent=MockConfigurableAgent(decisions, tickers),
        tickers=tickers,
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.5,
        realism_config=BacktestRealismConfig(),
    )
    friction_engine = BacktestEngine(
        agent=MockConfigurableAgent(decisions, tickers),
        tickers=tickers,
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.5,
        realism_config=BacktestRealismConfig(spread_bps=10, slippage_bps=20),
    )

    no_friction_engine.run_backtest()
    friction_engine.run_backtest()

    no_friction_final = no_friction_engine.get_portfolio_values()[-1]["Portfolio Value"]
    friction_final = friction_engine.get_portfolio_values()[-1]["Portfolio Value"]

    assert friction_final < no_friction_final
