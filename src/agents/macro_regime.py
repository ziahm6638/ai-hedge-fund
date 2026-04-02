from __future__ import annotations

import json

from langchain_core.messages import HumanMessage

from src.graph.state import AgentState, show_agent_reasoning
from src.tools.macro import build_macro_context
from src.utils.progress import progress


DEFAULT_MACRO_CONTEXT = {
    "regime": "neutral",
    "signal": "neutral",
    "confidence": 50,
    "reasoning": "Macro data unavailable; defaulting to neutral regime",
    "metrics": {},
}


def macro_regime_agent(state: AgentState, agent_id: str = "macro_regime_agent"):
    data = state["data"]
    tickers = data["tickers"]
    end_date = data["end_date"]

    progress.update_status(agent_id, None, "Building macro regime context")
    try:
        macro_context = build_macro_context(end_date)
    except Exception:
        macro_context = dict(DEFAULT_MACRO_CONTEXT)

    macro_signals = {
        ticker: {
            "signal": macro_context["signal"],
            "confidence": macro_context["confidence"],
            "reasoning": macro_context["reasoning"],
            "macro_regime": macro_context["regime"],
            "metrics": macro_context.get("metrics", {}),
        }
        for ticker in tickers
    }

    message = HumanMessage(content=json.dumps(macro_signals), name=agent_id)

    if state["metadata"].get("show_reasoning"):
        show_agent_reasoning(macro_signals, "Macro Regime Agent")

    state["data"]["analyst_signals"][agent_id] = macro_signals
    progress.update_status(agent_id, None, "Done")

    return {
        "messages": [message],
        "data": state["data"],
    }
