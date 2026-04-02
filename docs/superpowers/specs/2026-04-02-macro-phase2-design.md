# Macro Phase 2 Design

## Goal
Add a lightweight macro regime layer using free public data so the existing analyst/risk/portfolio pipeline can incorporate top-down context without paid APIs or a graph redesign.

## Approaches considered

### Option A — New macro regime analyst + conservative risk multiplier (recommended)
Create a `macro_regime_agent` that fetches a small set of free macro proxies, classifies the environment as risk-on / neutral / risk-off, emits standard analyst-style signals for each ticker, and lets `risk_manager` apply a modest position-limit multiplier.

**Why this wins:** it plugs directly into the current architecture, keeps the portfolio manager unchanged, and adds macro awareness without destabilizing the current system.

### Option B — Inject macro summary directly into all analyst prompts
This would help investor personas more deeply, but it requires touching many analyst files and prompt shapes, which is broader and riskier for a first macro slice.

### Option C — Macro-only risk manager changes, no analyst
This is smaller, but it hides macro context from the rest of the system and reduces observability. The portfolio manager would not see the macro thesis explicitly.

## Chosen scope
Implement Option A.

## Architecture

### 1. Free macro data module
Add `src/tools/macro.py` with:
- `fetch_fred_series(series_id)` for public FRED CSV downloads
- `classify_macro_regime(...)` for deterministic classification
- `build_macro_context(end_date)` returning a compact summary payload

Initial series:
- `SP500` — risk appetite / equity trend
- `VIXCLS` — volatility / stress
- `DGS10` — long-rate direction / tightening pressure

No API key required.

### 2. Macro regime analyst
Add `src/agents/macro_regime.py`.

Behavior:
- fetch latest macro context once per run
- classify regime as `risk_on`, `neutral`, or `risk_off`
- map regime to analyst signal per ticker:
  - `risk_on` -> bullish
  - `risk_off` -> bearish
  - `neutral` -> neutral
- confidence is deterministic from component agreement
- reasoning includes the actual macro metrics used

The output shape matches existing analyst signals:
- `signal`
- `confidence`
- `reasoning`

### 3. Analyst registry integration
Register the macro agent in `src/utils/analysts.py` so it automatically joins the existing workflow in CLI and app contexts.

### 4. Risk manager integration
Read the macro agent signal inside `src/agents/risk_manager.py` and apply a conservative multiplier to the already-computed volatility/correlation limit.

Initial multipliers:
- bullish macro: `1.05`
- neutral macro: `1.00`
- bearish macro: `0.80`
- missing macro: `1.00`

Clamp the final multiplier to keep it modest.

## Data flow
1. workflow runs `macro_regime_agent`
2. macro agent stores per-ticker signal in `state["data"]["analyst_signals"]`
3. risk manager reads the macro signal and adjusts position limits
4. portfolio manager already sees all non-risk analyst signals, so macro context also becomes part of final decision-making automatically

## Error handling
- network/parsing issues fall back to neutral regime
- missing series values fall back to neutral regime
- risk manager defaults to multiplier `1.0` when macro signal is absent
- no exceptions should escape due to macro data issues

## Testing
- deterministic regime classification from mocked macro values
- macro agent emits correct per-ticker signal structure
- macro agent falls back to neutral on fetch failure
- risk manager helper returns conservative multiplier for bullish/bearish/neutral/missing signals
- workflow registry includes the macro agent

## Non-goals
- PMI ingestion
- sector-level macro mappings
- prompt injection into all investor personas
- paid macro feeds
- economic calendar support

## Next follow-up after this phase
Once the lightweight macro layer is stable, the next iteration should inject the macro summary into selected personas like Druckenmiller, Taleb, Cathie Wood, and Jhunjhunwala for deeper top-down reasoning.