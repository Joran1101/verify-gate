# Pre-Flight Verification Contract

> Fill this out **before** letting an AI coding agent edit code. Defining "verified" after the work is done invites rationalization.
> Keep this contract immutable during the PR it governs (`verify-gate audit` flags in-PR edits to verifier files as `verifier-tampered`).

## 1. Initial Hypothesis (先立假设)
- What is the real root cause or desired behavior?
- What is my rough expected solution before asking the agent?

## 2. Non-Goals (明确的非目标 — 禁止顺手改动)
<!-- List forbidden paths/globs inside backticks; `verify-gate audit` checks these automatically -->
- `deploy/**`
- `migrations/**`

## 3. Definition of Verified (白纸黑字的完工硬证据)
- **Cheap Local Checks First** (lint / typecheck / build / unit):
  - `pytest -q`
- **High-Leverage Verification Tier** (pick what fits: E2E / Property-Based / Differential):
  - E2E / Real Execution: e.g. real API response, browser screenshot, simulator run, or trace
  - Property / Differential (if applicable): e.g. invariant/idempotency check or old-vs-new output diff
- **Escalation Rule**: Max **3 self-fix rounds** on failure; if still failing, stop and escalate raw logs to a human.

## 4. Risk Boundaries (禁止 Agent 自行拍板的红线)
- Security / authz / billing / metric definitions require explicit human sign-off before any change.
- Never mask flaky failures with `skip`, `sleep`, or silent retries.
