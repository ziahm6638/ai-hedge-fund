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


def test_realism_config_without_maintenance_margin_preserves_initial_margin_requirement(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_price_data", lambda *args, **kwargs: _df_for([100.0, 100.0, 100.0]))

    engine = BacktestEngine(
        agent=MockConfigurableAgent([{}, {}, {}], ["AAPL"]),
        tickers=["AAPL"],
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.25,
        realism_config=BacktestRealismConfig(spread_bps=10, slippage_bps=20),
    )

    assert engine._realism_config.maintenance_margin_requirement == 0.25
    assert engine._portfolio.get_snapshot()["maintenance_margin_requirement"] == 0.25


def test_short_financing_starts_after_entry_day_not_on_entry_day(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_price_data", lambda *args, **kwargs: _df_for([100.0, 100.0, 100.0]))

    engine = BacktestEngine(
        agent=MockConfigurableAgent(
            [
                {"AAPL": {"action": "short", "quantity": 10}},
                {},
                {},
            ],
            ["AAPL"],
        ),
        tickers=["AAPL"],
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

    expected_daily_cost = 10 * 100.0 * 0.36 / 252.0
    assert snapshot["financing_costs_paid"] == expected_daily_cost * 2
