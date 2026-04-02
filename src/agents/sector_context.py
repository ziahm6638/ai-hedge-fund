from __future__ import annotations

import json

from langchain_core.messages import HumanMessage

from src.graph.state import AgentState, show_agent_reasoning
from src.tools.sector import get_sector_etf_trends, get_sector_for_ticker
from src.utils.progress import progress

_NEUTRAL_FALLBACK = {
    "signal": "neutral",
    "confidence": 50,
    "reasoning": "Sector data unavailable; defaulting to neutral",
}


def sector_context_agent(state: AgentState, agent_id: str = "sector_context_agent"):
    data = state["data"]
    tickers: list[str] = data["tickers"]
    end_date: str = data["end_date"]

    progress.update_status(agent_id, None, "Fetching sector ETF trends")
    try:
        sector_trends = get_sector_etf_trends(end_date)
    except Exception:
        sector_trends = {}

    sector_signals: dict[str, dict] = {}

    for ticker in tickers:
        progress.update_status(agent_id, ticker, "Classifying sector")
        sector = get_sector_for_ticker(ticker)
        trend = sector_trends.get(sector)

        if trend is None:
            sector_signals[ticker] = {
                "signal": "neutral",
                "confidence": 50,
                "reasoning": f"No sector ETF data for {sector or 'Unknown sector'}",
                "sector": sector,
            }
        else:
            confidence = 80 if abs(trend["etf_return_20d"]) >= 0.05 else 65
            sector_signals[ticker] = {
                "signal": trend["signal"],
                "confidence": confidence,
                "reasoning": trend.get("reasoning", f"{sector} sector ETF {trend['etf']} 20d return {trend['etf_return_20d']:.1%}"),
                "sector": sector,
                "etf": trend["etf"],
                "etf_return_20d": trend["etf_return_20d"],
            }

        progress.update_status(agent_id, ticker, "Done")

    message = HumanMessage(content=json.dumps(sector_signals), name=agent_id)

    if state["metadata"].get("show_reasoning"):
        show_agent_reasoning(sector_signals, "Sector Context Agent")

    state["data"]["analyst_signals"][agent_id] = sector_signals
    progress.update_status(agent_id, None, "Done")

    return {
        "messages": [message],
        "data": state["data"],
    }
