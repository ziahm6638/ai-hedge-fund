# Macro Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a lightweight macro regime agent using free public data and apply its output conservatively in risk sizing.

**Architecture:** Create a small macro data module backed by public FRED CSV endpoints, add a `macro_regime_agent` that emits standard analyst signals, register it in the analyst config, and let the risk manager consume it through a bounded multiplier.

**Tech Stack:** Python 3.11+, pytest, pandas, requests, existing `src/agents/*`, `src/tools/*`, and workflow assembly in `src/utils/analysts.py`.

---

### Task 1: Add macro classification tests

**Files:**
- Create: `tests/test_macro_tools.py`
- Create: `src/tools/macro.py`

- [ ] **Step 1: Write the failing tests**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Write minimal implementation**
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit**

### Task 2: Add macro regime agent tests

**Files:**
- Create: `tests/test_macro_agent.py`
- Create: `src/agents/macro_regime.py`

- [ ] **Step 1: Write the failing tests**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Write minimal implementation**
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit**

### Task 3: Register macro agent in workflow config

**Files:**
- Modify: `src/utils/analysts.py`
- Modify: `tests/test_macro_agent.py`

- [ ] **Step 1: Write the failing registry assertion**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Register the agent**
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit**

### Task 4: Add conservative macro risk multiplier

**Files:**
- Modify: `src/agents/risk_manager.py`
- Create: `tests/test_risk_manager_macro.py`

- [ ] **Step 1: Write the failing tests**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Write minimal implementation**
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit**

### Task 5: Run regression verification

**Files:**
- No code changes required unless regressions surface

- [ ] **Step 1: Run focused macro tests**
- [ ] **Step 2: Run backtesting tests to ensure Phase 1 still passes**
- [ ] **Step 3: Run a broader project subset if needed**
- [ ] **Step 4: Fix any regressions and re-run**
- [ ] **Step 5: Commit final adjustments**
