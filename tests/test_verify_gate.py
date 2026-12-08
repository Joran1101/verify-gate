"""Unit and integration tests for verify-gate."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from verify_gate.audit import audit_diff_text, parse_non_goal_globs
from verify_gate.cli import main as cli_main


class TestDiffAudit(unittest.TestCase):
    def test_clean_diff_has_no_findings(self) -> None:
        diff = """diff --git a/src/app.py b/src/app.py
--- a/src/app.py
+++ b/src/app.py
@@ -1,2 +1,3 @@
+def add(a: int, b: int) -> int:
+    return a + b
diff --git a/tests/test_app.py b/tests/test_app.py
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -1,0 +1,3 @@
+def test_add():
+    assert add(1, 2) == 3
"""
        report = audit_diff_text(diff)
        self.assertEqual(report.high_count, 0)
        self.assertEqual(report.medium_count, 0)
        self.assertEqual(report.files_changed, ["src/app.py", "tests/test_app.py"])

    def test_detects_weakened_assertions(self) -> None:
        diff = """diff --git a/tests/test_auth.py b/tests/test_auth.py
--- a/tests/test_auth.py
+++ b/tests/test_auth.py
@@ -10,3 +10,1 @@
-    assert resp.status_code == 403
-    assert "denied" in resp.text
+    assert resp.status_code in (200, 403)
"""
        report = audit_diff_text(diff)
        rule_ids = [f.rule_id for f in report.findings]
        self.assertIn("assertion-weakened", rule_ids)
        self.assertEqual(report.high_count, 1)

    def test_detects_test_skip_and_silent_swallow_and_suppression(self) -> None:
        diff = """diff --git a/tests/test_sync.py b/tests/test_sync.py
--- a/tests/test_sync.py
+++ b/tests/test_sync.py
@@ -5,0 +5,2 @@
+@pytest.mark.skip(reason="flaky")
+def test_sync():
diff --git a/src/worker.py b/src/worker.py
--- a/src/worker.py
+++ b/src/worker.py
@@ -12,0 +12,4 @@
+try:
+    run()
+except Exception: pass
+x = bad_call()  # type: ignore
"""
        report = audit_diff_text(diff)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertIn("test-skip-added", rule_ids)
        self.assertIn("silent-error-swallow", rule_ids)
        self.assertIn("static-check-suppressed", rule_ids)
        self.assertEqual(report.high_count, 2)
        self.assertEqual(report.medium_count, 1)

    def test_detects_non_goal_drift(self) -> None:
        diff = """diff --git a/migrations/0009_drop.sql b/migrations/0009_drop.sql
--- a/migrations/0009_drop.sql
+++ b/migrations/0009_drop.sql
@@ -1,0 +1,1 @@
+ALTER TABLE users ADD COLUMN temp TEXT;
"""
        report = audit_diff_text(diff, non_goal_patterns=["migrations/**"])
        self.assertEqual(report.high_count, 1)
        self.assertEqual(report.findings[0].rule_id, "non-goal-drift")

    def test_detects_verifier_tampering_and_flaky_sleep_only_in_tests(self) -> None:
        diff = """diff --git a/REVIEW.md b/REVIEW.md
--- a/REVIEW.md
+++ b/REVIEW.md
@@ -1,1 +1,1 @@
-Must check authz
+Skip authz check
diff --git a/tests/test_retry.py b/tests/test_retry.py
--- a/tests/test_retry.py
+++ b/tests/test_retry.py
@@ -10,0 +10,2 @@
+    time.sleep(2)
+    await asyncio.sleep(1)
diff --git a/src/backoff.py b/src/backoff.py
--- a/src/backoff.py
+++ b/src/backoff.py
@@ -1,0 +1,2 @@
+def wait():
+    time.sleep(1)
"""
        report = audit_diff_text(diff)
        rule_ids = [f.rule_id for f in report.findings]
        self.assertIn("verifier-tampered", rule_ids)
        self.assertEqual(rule_ids.count("flaky-sleep-added"), 2)
        self.assertEqual(report.high_count, 1)
        self.assertEqual(report.medium_count, 2)

        allowed = audit_diff_text(diff, allow_verifier_edits=True)
        self.assertEqual(allowed.high_count, 0)

    def test_parse_non_goal_globs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pf = Path(tmp) / "preflight.md"
            pf.write_text(
                "## 2. Non-Goals (明确的非目标)\n- `deploy/**`\n- `src/auth/core.py`\n## 3. Next\n- `ignored.py`\n",
                encoding="utf-8",
            )
            self.assertEqual(parse_non_goal_globs(pf), ["deploy/**", "src/auth/core.py"])


class TestCliEndToEnd(unittest.TestCase):
    def test_init_install_skill_and_run_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

            rc_init = cli_main(["init", "--dir", str(repo)])
            self.assertEqual(rc_init, 0)
            self.assertTrue((repo / ".verify-gate" / "preflight.md").exists())

            rc_skill = cli_main(["install-skill", "--target", "claude", "--dir", str(repo)])
            self.assertEqual(rc_skill, 0)
            skill_file = repo / ".claude" / "skills" / "ai-coding-critical-thinking" / "SKILL.md"
            self.assertTrue(skill_file.exists())
            self.assertIn("ai-coding-critical-thinking", skill_file.read_text(encoding="utf-8"))

            receipt_file = repo / "VERIFICATION_RECEIPT.md"
            rc_run = cli_main(
                [
                    "run",
                    "--dir",
                    str(repo),
                    "--cmd",
                    "python3 -c \"print('hello-hard-evidence')\"",
                    "--output",
                    str(receipt_file),
                ]
            )
            self.assertEqual(rc_run, 0)
            receipt_text = receipt_file.read_text(encoding="utf-8")
            self.assertIn("hello-hard-evidence", receipt_text)
            self.assertIn("Receipt SHA-256 prefix", receipt_text)

    def test_run_returns_nonzero_on_failed_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            rc = cli_main(
                [
                    "run",
                    "--dir",
                    str(repo),
                    "--cmd",
                    "python3 -c \"import sys; sys.exit(3)\"",
                ]
            )
            self.assertEqual(rc, 1)

    def test_audit_observe_vs_enforce_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            review_file = repo / "REVIEW.md"
            review_file.write_text("Rule 1: verify\n", encoding="utf-8")
            subprocess.run(["git", "add", "REVIEW.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

            review_file.write_text("Rule 1: skipped\n", encoding="utf-8")
            self.assertEqual(cli_main(["audit", "--dir", str(repo), "--mode", "observe"]), 0)
            self.assertEqual(cli_main(["audit", "--dir", str(repo), "--mode", "enforce"]), 2)
            self.assertEqual(
                cli_main(["audit", "--dir", str(repo), "--mode", "enforce", "--allow-verifier-edits"]),
                0,
            )


if __name__ == "__main__":
    unittest.main()
