from __future__ import annotations

from .portfolio import Portfolio
from .types import ActionLiteral, Action, BacktestRealismConfig


class TradeExecutor:
    """Executes trades against a Portfolio with optional realism adjustments."""

    def __init__(self, realism_config: BacktestRealismConfig | None = None) -> None:
        self._realism_config = realism_config or BacktestRealismConfig()

    def _adjusted_price(self, action: Action, current_price: float) -> float:
        price = float(current_price)
        half_spread = (max(0.0, float(self._realism_config.spread_bps)) / 10_000.0) / 2.0
        slippage = max(0.0, float(self._realism_config.slippage_bps)) / 10_000.0

        if action in {Action.BUY, Action.COVER}:
            return price * (1.0 + half_spread + slippage)
        if action in {Action.SELL, Action.SHORT}:
            return max(0.0, price * (1.0 - half_spread - slippage))
        return price

    def execute_trade(
        self,
        ticker: str,
        action: ActionLiteral,
        quantity: float,
        current_price: float,
        portfolio: Portfolio,
    ) -> int:
        if quantity is None or quantity <= 0:
            return 0

        # Coerce to enum if strings provided
        try:
            action_enum = Action(action) if not isinstance(action, Action) else action
        except Exception:
            action_enum = Action.HOLD

        execution_price = self._adjusted_price(action_enum, float(current_price))
        mid_price = float(current_price)

        if action_enum == Action.BUY:
            qty_filled = portfolio.apply_long_buy(ticker, int(quantity), execution_price)
            if qty_filled > 0:
                portfolio.record_trading_cost(abs(execution_price - mid_price) * qty_filled)
            return qty_filled
        if action_enum == Action.SELL:
            qty_filled = portfolio.apply_long_sell(ticker, int(quantity), execution_price)
            if qty_filled > 0:
                portfolio.record_trading_cost(abs(mid_price - execution_price) * qty_filled)
            return qty_filled
        if action_enum == Action.SHORT:
            qty_filled = portfolio.apply_short_open(ticker, int(quantity), execution_price)
            if qty_filled > 0:
                portfolio.record_trading_cost(abs(mid_price - execution_price) * qty_filled)
            return qty_filled
        if action_enum == Action.COVER:
            qty_filled = portfolio.apply_short_cover(ticker, int(quantity), execution_price)
            if qty_filled > 0:
                portfolio.record_trading_cost(abs(execution_price - mid_price) * qty_filled)
            return qty_filled

        # hold or unknown action
        return 0


