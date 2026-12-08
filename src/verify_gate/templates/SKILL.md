---
name: ai-coding-critical-thinking
description: Enforce critical thinking, pre-flight verification contracts, evidence-driven E2E/property/differential testing, and tamper-resistant auditing when collaborating with AI coding agents (Claude Code, Codex, Cursor, Antigravity) to prevent cognitive surrender, intent debt, goalpost-moving, and the green-check fallacy.
---

# AI Coding Critical Thinking & Verification Gate

## 1. Core Principle (Anti-Cognitive-Surrender)
- Distinguish the three states: **Cognitive Offloading (Good)** != **Deferral (Slippery Slope)** != **Cognitive Surrender (Forbidden)**.
- **Verification loops are the scaling bottleneck**: Without strong automated verification, a human can supervise only 1–2 agents; with evidence-driven verification, you can safely scale parallel agents.
- Delegate execution to the agent, but retain full human ownership of **problem framing, architectural trade-offs, verification sign-off, and final accountability**.
- Never merge code you cannot explain to a teammate in your own words.

## 2. Pre-Flight Contract (Before Editing Any File)
State 4 things upfront (vague prompts create hidden intent debt):
1. **Initial Hypothesis**: Form your own rough mental model before prompting so fluent AI output does not anchor your judgment.
2. **Explicit Non-Goals**: Name files, modules, or legacy tests that must remain untouched.
3. **Definition of Verified**: Lock objective completion evidence upfront (exact commands, real runtime/UI/E2E output, logs, or traces).
4. **Risk Boundaries**: Never let an agent silently decide authz, data definitions, billing, or core architecture trade-offs.

## 3. High-Leverage Verification Hierarchy (Not All Tests Are Equal)
Run cheap checks first (linter, typecheck, build, fast tests) before pushing, and invest in tests that agents cannot easily fool:
1. **End-to-End (E2E) / Real Execution First**: Boot and exercise the real running app/service/UI (browser/CDP, mobile simulator, or live local API). Unit tests alone can pass while the user-facing feature is broken.
2. **Property-Based Tests (Invariants)**: Use randomized input generators (`Hypothesis`, `fast-check`, `proptest`) to test **invariants, round-trip encoding, idempotency, and optimization equivalence** — breaking shared cognitive blind spots between the author agent and hardcoded unit tests.
3. **Differential Tests (Old System as Oracle)**: For refactors and migrations, feed identical randomized or sampled production inputs to both old and new implementations and diff the outputs.

## 4. Keeping Verifiers Honest (Meta-Verification & Execution Discipline)
- **No Moving the Goalposts**: Never modify verification checklists, pre-flight contracts, or review rules (`REVIEW.md`, `.verify-gate/preflight.md`, `.claude/skills/**`) inside the same PR they judge.
- **Zero Tolerance for Flaky Hacks**: Never silence flaky tests with `@pytest.mark.skip`, `time.sleep` / `asyncio.sleep` / `setTimeout`, or blind retry loops. Fix the root cause — or if unfixable, delete the test with a written rationale.
- **3-Round Self-Fix Cap & Human Escalation**: When verification fails, iterate and self-correct up to **3 rounds** max. If still failing after 3 rounds, stop immediately and hand off raw failure logs to a human.
- **Commit-Bound Evidence & Graduated Gates**: Verification evidence is bound to the exact commit SHA; any new push invalidates prior receipts. Roll out new gates in `observe` mode first (`verify-gate audit --mode observe`) to measure false positives before switching to `enforce` (`--mode enforce` / `--strict`).
- **Raw Evidence Before Summary**: Inspect `git diff`, actual commands run, and raw terminal output *before* reading the agent's polished summary.
- **Turn Misses Into Rules (and Prune)**: Promote recurring failure patterns (seen in >=2 PRs/incidents) into explicit diff-triggered checklist rules, and periodically prune stale rules so verifiers stay sharp and fast.
- Run `verify-gate audit --mode enforce` and `verify-gate run --cmd "<your test cmd>"` to produce a tamper-evident `VERIFICATION_RECEIPT.md`.

## 5. Mandatory Handoff Template
```markdown
### 1. Core Change & Rationale (1-2 sentences in plain language)
### 2. Raw Verification Evidence (exact commit SHA + commands + E2E/property/diff coverage + explicit untested gaps)
### 3. Implicit Assumptions & Compromises Made (write "None" if none)
### 4. Real-Name Sign-Off: Would I confidently put my own name on this diff? (Yes / No)
```
