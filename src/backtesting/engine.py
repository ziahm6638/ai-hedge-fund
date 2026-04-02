from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Sequence, Dict

import pandas as pd
from dateutil.relativedelta import relativedelta

from .controller import AgentController
from .trader import TradeExecutor
from .metrics import PerformanceMetricsCalculator
from .portfolio import Portfolio
from .types import BacktestRealismConfig, PerformanceMetrics, PortfolioValuePoint
from .valuation import calculate_portfolio_value, compute_exposures
from .output import OutputBuilder
from .benchmarks import BenchmarkCalculator

from src.tools.api import (
    get_company_news,
    get_price_data,
    get_prices,
    get_financial_metrics,
    get_insider_trades,
)


class BacktestEngine:
    """Coordinates the backtest loop using the new components.

    This implementation mirrors the semantics of src/backtester.py while
    avoiding any changes to that file. It orchestrates agent decisions,
    trade execution, valuation, exposures and performance metrics.
    """

    def __init__(
        self,
        *,
        agent,
        tickers: list[str],
        start_date: str,
        end_date: str,
        initial_capital: float,
        model_name: str,
        model_provider: str,
        selected_analysts: list[str] | None,
        initial_margin_requirement: float,
        realism_config: BacktestRealismConfig | None = None,
    ) -> None:
        self._agent = agent
        self._tickers = tickers
        self._start_date = start_date
        self._end_date = end_date
        self._initial_capital = float(initial_capital)
        self._model_name = model_name
        self._model_provider = model_provider
        self._selected_analysts = selected_analysts

        base_realism = realism_config or BacktestRealismConfig()
        effective_maintenance_margin = (
            float(base_realism.maintenance_margin_requirement)
            if base_realism.maintenance_margin_requirement is not None
            else (float(initial_margin_requirement) if initial_margin_requirement > 0 else 0.5)
        )
        self._realism_config = replace(
            base_realism,
            maintenance_margin_requirement=effective_maintenance_margin,
        )

        self._portfolio = Portfolio(
            tickers=tickers,
            initial_cash=initial_capital,
            margin_requirement=initial_margin_requirement,
            maintenance_margin_requirement=effective_maintenance_margin,
        )
        self._executor = TradeExecutor(realism_config=self._realism_config)
        self._agent_controller = AgentController()
        self._perf = PerformanceMetricsCalculator()
        self._results = OutputBuilder(initial_capital=self._initial_capital)

        # Benchmark calculator
        self._benchmark = BenchmarkCalculator()

        self._portfolio_values: list[PortfolioValuePoint] = []
        self._table_rows: list[list] = []
        self._performance_metrics: PerformanceMetrics = {
            "sharpe_ratio": None,
            "sortino_ratio": None,
            "max_drawdown": None,
            "long_short_ratio": None,
            "gross_exposure": None,
            "net_exposure": None,
        }

    def _prefetch_data(self) -> None:
        end_date_dt = datetime.strptime(self._end_date, "%Y-%m-%d")
        start_date_dt = end_date_dt - relativedelta(years=1)
        start_date_str = start_date_dt.strftime("%Y-%m-%d")

        for ticker in self._tickers:
            get_prices(ticker, start_date_str, self._end_date)
            get_financial_metrics(ticker, self._end_date, limit=10)
            get_insider_trades(ticker, self._end_date, start_date=self._start_date, limit=1000)
            get_company_news(ticker, self._end_date, start_date=self._start_date, limit=1000)
        
        # Preload data for SPY for benchmark comparison
        get_prices("SPY", self._start_date, self._end_date)


    def _accrue_daily_short_financing(self, current_prices: Dict[str, float]) -> float:
        rate = max(0.0, float(self._realism_config.short_borrow_annual_rate))
        if rate <= 0.0:
            return 0.0

        total_cost = 0.0
        for ticker, pos in self._portfolio.get_positions().items():
            short_qty = int(pos["short"])
            price = float(current_prices.get(ticker, 0.0))
            if short_qty <= 0 or price <= 0:
                continue
            short_market_value = short_qty * price
            daily_cost = short_market_value * rate / 252.0
            total_cost += self._portfolio.accrue_short_financing(ticker, daily_cost)
        return total_cost

    def _maintenance_margin_state(self, current_prices: Dict[str, float]) -> tuple[float, float, float]:
        equity = calculate_portfolio_value(self._portfolio, current_prices)
        exposures = compute_exposures(self._portfolio, current_prices)
        short_exposure = float(exposures["Short Exposure"])
        requirement = short_exposure * max(0.0, float(self._realism_config.maintenance_margin_requirement))
        return equity, short_exposure, requirement

    def _enforce_maintenance_margin(self, current_prices: Dict[str, float]) -> None:
        while True:
            equity, short_exposure, requirement = self._maintenance_margin_state(current_prices)
            deficit = requirement - equity
            if deficit <= 1e-9:
                return

            candidates = []
            for ticker, pos in self._portfolio.get_positions().items():
                price = float(current_prices.get(ticker, 0.0))
                short_qty = int(pos["short"])
                if short_qty > 0 and price > 0:
                    candidates.append((ticker, short_qty * price, short_qty, price))

            if not candidates:
                return

            ticker, _, short_qty, price = max(candidates, key=lambda item: item[1])
            cover_qty = max(1, short_qty)
            executed_qty = self._executor.execute_trade(ticker, "cover", cover_qty, price, self._portfolio)
            if executed_qty <= 0:
                return
            self._portfolio.record_liquidation_event({
                "ticker": ticker,
                "reason": "maintenance_margin",
                "quantity": executed_qty,
                "price": price,
                "deficit_before": deficit,
            })

    def run_backtest(self) -> PerformanceMetrics:
        self._prefetch_data()

        dates = pd.date_range(self._start_date, self._end_date, freq="B")
        if len(dates) > 0:
            self._portfolio_values = [
                {"Date": dates[0], "Portfolio Value": self._initial_capital}
            ]
        else:
            self._portfolio_values = []

        for current_date in dates:
            lookback_start = (current_date - relativedelta(months=1)).strftime("%Y-%m-%d")
            current_date_str = current_date.strftime("%Y-%m-%d")
            previous_date_str = (current_date - relativedelta(days=1)).strftime("%Y-%m-%d")
            if lookback_start == current_date_str:
                continue

            try:
                current_prices: Dict[str, float] = {}
                missing_data = False
                for ticker in self._tickers:
                    try:
                        price_data = get_price_data(ticker, previous_date_str, current_date_str)
                        if price_data.empty:
                            missing_data = True
                            break
                        current_prices[ticker] = float(price_data.iloc[-1]["close"])
                    except Exception:
                        missing_data = True
                        break
                if missing_data:
                    continue
            except Exception:
                continue

            agent_output = self._agent_controller.run_agent(
                self._agent,
                tickers=self._tickers,
                start_date=lookback_start,
                end_date=current_date_str,
                portfolio=self._portfolio,
                model_name=self._model_name,
                model_provider=self._model_provider,
                selected_analysts=self._selected_analysts,
            )
            decisions = agent_output["decisions"]

            executed_trades: Dict[str, int] = {}
            self._accrue_daily_short_financing(current_prices)

            for ticker in self._tickers:
                d = decisions.get(ticker, {"action": "hold", "quantity": 0})
                action = d.get("action", "hold")
                qty = d.get("quantity", 0)
                executed_qty = self._executor.execute_trade(ticker, action, qty, current_prices[ticker], self._portfolio)
                executed_trades[ticker] = executed_qty

            self._enforce_maintenance_margin(current_prices)

            total_value = calculate_portfolio_value(self._portfolio, current_prices)
            exposures = compute_exposures(self._portfolio, current_prices)

            point: PortfolioValuePoint = {
                "Date": current_date,
                "Portfolio Value": total_value,
                "Long Exposure": exposures["Long Exposure"],
                "Short Exposure": exposures["Short Exposure"],
                "Gross Exposure": exposures["Gross Exposure"],
                "Net Exposure": exposures["Net Exposure"],
                "Long/Short Ratio": exposures["Long/Short Ratio"],
            }
            self._portfolio_values.append(point)
            
            # Build daily rows (stateless usage)
            rows = self._results.build_day_rows(
                date_str=current_date_str,
                tickers=self._tickers,
                agent_output=agent_output,
                executed_trades=executed_trades,
                current_prices=current_prices,
                portfolio=self._portfolio,
                performance_metrics=self._performance_metrics,
                total_value=total_value,
                benchmark_return_pct=self._benchmark.get_return_pct("SPY", self._start_date, current_date_str),
            )
            # Prepend today's rows to historical rows so latest day is on top
            self._table_rows = rows + self._table_rows
            # Print full history with latest day first (matches backtester.py behavior)
            self._results.print_rows(self._table_rows)

            # Update performance metrics after printing (match original timing)
            if len(self._portfolio_values) > 3:
                computed = self._perf.compute_metrics(self._portfolio_values)
                if computed:
                    self._performance_metrics.update(computed)

        return self._performance_metrics

    def get_portfolio_values(self) -> Sequence[PortfolioValuePoint]:
        return list(self._portfolio_values)


