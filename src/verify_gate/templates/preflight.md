# Pre-Flight Verification Contract

> Fill this out **before** letting an AI coding agent edit code. Defining "verified" after the work is done invites rationalization.

## 1. Initial Hypothesis (先立假设)
- What is the real root cause or desired behavior?
- What is my rough expected solution before asking the agent?

## 2. Non-Goals (明确的非目标 — 禁止顺手改动)
<!-- List forbidden paths/globs inside backticks; `verify-gate audit` checks these automatically -->
- `deploy/**`
- `migrations/**`

## 3. Definition of Verified (白纸黑字的完工硬证据)
- Exact test / build / lint commands that must pass:
  - `pytest -q`
- Real runtime / UI / trace evidence required (not just a green unit test):
  - e.g. real API response, screenshot, or log output

## 4. Risk Boundaries (禁止 Agent 自行拍板的红线)
- Security / authz / billing / metric definitions require explicit human sign-off before any change.
