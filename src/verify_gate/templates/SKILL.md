---
name: ai-coding-critical-thinking
description: Enforce critical thinking, pre-flight verification contracts, and hard-evidence auditing when collaborating with AI coding agents (Claude Code, Codex, Cursor, Antigravity) to prevent cognitive surrender, intent debt, and the green-check fallacy.
---

# AI Coding Critical Thinking & Verification Gate

## 1. Core Principle (Anti-Cognitive-Surrender)
- Distinguish the three states: **Cognitive Offloading (Good)** != **Deferral (Slippery Slope)** != **Cognitive Surrender (Forbidden)**.
- Delegate execution to the agent, but retain full human ownership of **problem framing, architectural trade-offs, verification sign-off, and final accountability**.
- Never merge code you cannot explain to a teammate in your own words.

## 2. Pre-Flight Contract (Before Editing Any File)
State 4 things upfront (vague prompts create hidden intent debt):
1. **Initial Hypothesis**: Form your own rough mental model before prompting so fluent AI output does not anchor your judgment.
2. **Explicit Non-Goals**: Name files, modules, or legacy tests that must remain untouched.
3. **Definition of Verified**: Lock objective completion evidence upfront (exact commands, real runtime/UI output, logs, or traces).
4. **Risk Boundaries**: Never let an agent silently decide authz, data definitions, billing, or core architecture trade-offs.

## 3. Execution & Verification Protocol
- **Raw Evidence Before Summary**: Read `git diff`, actual executed commands, and raw terminal output *before* reading the agent's polished summary.
- **Break the Green-Check Fallacy**: A green test only proves one thing did not crash. Always ask:
  1. What edge cases or environments were **NOT** tested?
  2. Did the diff delete assertions, add `@pytest.mark.skip` / `.skip`, swallow exceptions, or suppress linters to force green?
- **Audit Intent Debt**: Before closing a long session, require the agent to list every implicit assumption, shortcut, or default choice it made.
- Run `verify-gate audit --strict` and `verify-gate run --cmd "<your test cmd>"` to produce a tamper-evident `VERIFICATION_RECEIPT.md`.

## 4. Mandatory Handoff Template
```markdown
### 1. Core Change & Rationale (1-2 sentences in plain language)
### 2. Raw Verification Evidence (commands + key outputs + explicit untested gaps)
### 3. Implicit Assumptions & Compromises Made (write "None" if none)
### 4. Real-Name Sign-Off: Would I confidently put my own name on this diff? (Yes / No)
```
