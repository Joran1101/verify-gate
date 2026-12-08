# verify-gate

**Hard-evidence verification CLI & Agent Skill kit for AI coding workflows.**  
Prevent **cognitive surrender**, **intent debt**, and the **green-check fallacy** when working with Claude Code, Codex, Cursor, or Antigravity.

[中文文档](./README_CN.md) · [Author Site (mybanli.fun)](https://mybanli.fun)

---

## Why `verify-gate`?

AI coding agents write code faster than humans can review it. Because their summaries are fluent and tests often turn green, it is dangerously easy to slip from healthy **Cognitive Offloading** into **Deferral** and eventually **Cognitive Surrender**:

- **The Green-Check Fallacy**: The same agent writes both the code and the test — or silently deletes assertions / adds `@pytest.mark.skip` to make CI pass.
- **Intent Debt**: Vague prompts let agents quietly touch out-of-scope files or swallow exceptions (`except Exception: pass`) without telling you.
- **Summary Bias**: Reading an agent's polished summary before checking the raw `git diff` and real terminal output anchors your judgment.

`verify-gate` injects lightweight, zero-dependency mechanical guardrails right into your terminal and coding agent:

1. **`verify-gate init`** — Generates `.verify-gate/preflight.md` to lock in your hypothesis, Non-Goals, and Definition of Verified *before* editing code.
2. **`verify-gate audit`** — Scans your `git diff` for weakened test assertions, newly added skips/xfails, silent exception swallows, linter/type-check suppressions, and Non-Goal scope drift.
3. **`verify-gate run --cmd "..."`** — Executes your real verification commands and emits a tamper-evident `VERIFICATION_RECEIPT.md` (with raw stdout/stderr tails, diff stats, audit findings, SHA-256 prefix, and a mandatory human sign-off checklist).
4. **`verify-gate install-skill`** — One-command installer for the bundled `ai-coding-critical-thinking` `SKILL.md` across **Claude Code, Codex, Cursor, and Antigravity**.

---

## Quick Start

Zero third-party runtime dependencies — pure Python 3.10+ standard library.

```bash
pip install -e .
```

### 1. Define "Verified" before coding

```bash
verify-gate init
```

Edit `.verify-gate/preflight.md` to declare your hypothesis, Non-Goal paths (e.g. `` `migrations/**` ``), and required proof.

### 2. Audit your AI-generated diff (Observe → Enforce)

```bash
# Start in observe mode to inspect would-block findings safely:
verify-gate audit --mode observe

# Switch to enforce mode (or --strict) in pre-commit / CI:
verify-gate audit --mode enforce
verify-gate audit --base origin/main --json --mode enforce
```

### 3. Run real checks and emit a Verification Receipt

```bash
verify-gate run \
  --cmd "python -m unittest discover -s tests -v" \
  --output VERIFICATION_RECEIPT.md \
  --strict
```

### 4. Install the bundled Agent Skill

```bash
# Project-level install
verify-gate install-skill --target claude
verify-gate install-skill --target codex
verify-gate install-skill --target cursor
verify-gate install-skill --target antigravity

# Or global install under ~/
verify-gate install-skill --target claude --global
```

---

## Built-in Diff Audit Rules

| Rule ID | Severity | What it catches |
|---|---|---|
| `assertion-weakened` | `HIGH` | Net reduction of test assertions (`assert`, `expect`, `assertEqual`, `pytest.raises`, `require.*`) in a modified test file |
| `test-skip-added` | `HIGH` | Newly added `@pytest.mark.skip/xfail`, `it.skip`, `xit`, `t.Skip` |
| `silent-error-swallow` | `HIGH` | Newly added bare `except: pass`, `except Exception: pass`, or empty `catch (...) {}` |
| `non-goal-drift` | `HIGH` | Modifications touching paths explicitly forbidden under `Non-Goals` |
| `verifier-tampered` | `HIGH` | In-PR edits to verification governance files (`REVIEW.md`, `.verify-gate/preflight.md`, `.claude/skills/*`, `.codex/skills/*`, `.gemini/skills/*`, `.cursor/rules/*`) — prevents moving the goalposts (opt out explicitly with `--allow-verifier-edits`) |
| `flaky-sleep-added` | `MEDIUM` | Newly added `time.sleep`, `asyncio.sleep`, or `setTimeout` inside test files to mask flakiness |
| `static-check-suppressed` | `MEDIUM` | Newly added `# type: ignore`, `# noqa`, `@ts-ignore`, `@ts-nocheck`, `eslint-disable` |

---

## License

MIT © [Jiawei Xu (Joran1101)](https://github.com/Joran1101)
