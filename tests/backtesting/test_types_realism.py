from src.backtesting.types import BacktestRealismConfig


def test_backtest_realism_config_defaults_are_non_negative_and_disabled_by_default():
    cfg = BacktestRealismConfig()

    assert cfg.spread_bps == 0.0
    assert cfg.slippage_bps == 0.0
    assert cfg.short_borrow_annual_rate == 0.0
    assert cfg.maintenance_margin_requirement is None
