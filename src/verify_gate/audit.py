"""Static diff auditor for detecting AI coding intent debt and green-check fallacy signals."""

from __future__ import annotations

import fnmatch
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class AuditFinding:
    severity: str  # "high" | "medium"
    rule_id: str
    file_path: str
    line_preview: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class AuditReport:
    files_changed: list[str]
    insertions: int
    deletions: int
    findings: list[AuditFinding]

    @property
    def high_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "high")

    @property
    def medium_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "medium")

    def to_dict(self) -> dict[str, object]:
        return {
            "files_changed": self.files_changed,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "high_count": self.high_count,
            "medium_count": self.medium_count,
            "findings": [f.to_dict() for f in self.findings],
        }


_CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".java", ".kt", ".rs", ".rb", ".php", ".c", ".cpp", ".h", ".cs", ".swift", ".sh",
}

_TEST_FILE_PATTERNS = (
    "test_*.py",
    "*_test.py",
    "*.test.ts",
    "*.test.tsx",
    "*.test.js",
    "*.spec.ts",
    "*.spec.tsx",
    "*.spec.js",
    "*_test.go",
)

_ASSERTION_PATTERNS = (
    re.compile(r"^\s*assert\b"),
    re.compile(r"^\s*self\.assert[A-Z]\w*\s*\("),
    re.compile(r"^\s*(with\s+)?pytest\.raises\s*\("),
    re.compile(r"^\s*expect\s*\("),
    re.compile(r"^\s*require\.(Equal|NoError|True|False|Error)\s*\("),
)

_SKIP_PATTERNS = (
    re.compile(r"^\s*@pytest\.mark\.(skip|skipif|xfail)\b"),
    re.compile(r"^\s*pytest\.(skip|xfail)\s*\("),
    re.compile(r"^\s*(it|test|describe)\.skip\s*\("),
    re.compile(r"^\s*x(it|test|describe)\s*\("),
    re.compile(r"^\s*t\.Skip(f|Now)?\s*\("),
)

_SILENT_SWALLOW_PATTERNS = (
    re.compile(r"^\s*except(\s+Exception(\s+as\s+\w+)?)?\s*:\s*pass\s*$"),
    re.compile(r"^\s*catch\s*\([^)]*\)\s*\{\s*\}\s*$"),
)

_SUPPRESSION_PATTERNS = (
    re.compile(r"(?<!['\"])#\s*type:\s*ignore\b"),
    re.compile(r"(?<!['\"])#\s*noqa\b"),
    re.compile(r"//\s*@ts-(ignore|nocheck|expect-error)\b"),
    re.compile(r"(//|/\*)\s*eslint-disable\b"),
)

_FLAKY_SLEEP_PATTERNS = (
    re.compile(r"^\s*(await\s+)?(time\.sleep|asyncio\.sleep)\s*\("),
    re.compile(r"^\s*(await\s+)?setTimeout\s*\("),
)

_VERIFIER_GOVERNANCE_PATTERNS = (
    "REVIEW.md",
    ".verify-gate/preflight.md",
    ".claude/skills/*",
    ".codex/skills/*",
    ".gemini/skills/*",
    ".cursor/rules/*",
)


def is_verifier_governance_file(path: str) -> bool:
    normalized = path.replace("\\", "/")
    for pat in _VERIFIER_GOVERNANCE_PATTERNS:
        if pat.endswith("/*"):
            if normalized.startswith(pat[:-1]):
                return True
        elif normalized == pat or normalized.endswith("/" + pat):
            return True
    return False


def is_code_file(path: str) -> bool:
    return Path(path).suffix.lower() in _CODE_EXTENSIONS


def is_test_file(path: str) -> bool:
    if not is_code_file(path):
        return False
    name = Path(path).name
    parts = Path(path).parts
    if any(p in {"tests", "__tests__", "test"} for p in parts):
        return True
    return any(fnmatch.fnmatch(name, pat) for pat in _TEST_FILE_PATTERNS)


def parse_non_goal_globs(preflight_path: Path) -> list[str]:
    """Extract glob/path patterns from lines like `- `src/auth/**`` under Non-Goals."""
    if not preflight_path.exists():
        return []
    text = preflight_path.read_text(encoding="utf-8")
    in_section = False
    patterns: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            in_section = "non-goal" in line.lower() or "非目标" in line
            continue
        if in_section and line.startswith("-"):
            for match in re.findall(r"`([^`]+)`", line):
                candidate = match.strip()
                if candidate and not candidate.startswith("<") and ("/" in candidate or "*" in candidate or "." in candidate):
                    patterns.append(candidate)
    return patterns


def get_git_diff(repo_dir: Path, base_ref: str | None = None, staged: bool = False) -> str:
    cmd = ["git", "diff", "--unified=0"]
    if staged:
        cmd.append("--cached")
    elif base_ref:
        cmd.append(f"{base_ref}...HEAD")
    else:
        cmd.append("HEAD")
    proc = subprocess.run(
        cmd,
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        # Fallback for repositories with no commits yet
        fallback = subprocess.run(
            ["git", "diff", "--unified=0", "--cached"] if staged else ["git", "diff", "--unified=0"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        return fallback.stdout
    return proc.stdout


def audit_diff_text(
    diff_text: str,
    non_goal_patterns: Iterable[str] = (),
    *,
    allow_verifier_edits: bool = False,
) -> AuditReport:
    """Analyze a unified git diff and surface high/medium verification risk signals."""
    files_changed: list[str] = []
    findings: list[AuditFinding] = []
    insertions = 0
    deletions = 0

    current_file: str | None = None
    removed_assertions_by_file: dict[str, list[str]] = {}
    added_assertions_by_file: dict[str, int] = {}

    non_goals = [p for p in non_goal_patterns if p.strip()]

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            current_file = None
            continue
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            if current_file not in files_changed:
                files_changed.append(current_file)
            if not allow_verifier_edits and is_verifier_governance_file(current_file):
                findings.append(
                    AuditFinding(
                        severity="high",
                        rule_id="verifier-tampered",
                        file_path=current_file,
                        line_preview=f"modified verifier governance file `{current_file}`",
                        message="Modified verification rules/checklists inside the same diff — confirm goalposts were not moved.",
                    )
                )
            for pat in non_goals:
                if fnmatch.fnmatch(current_file, pat) or current_file.startswith(pat.rstrip("*")):
                    findings.append(
                        AuditFinding(
                            severity="high",
                            rule_id="non-goal-drift",
                            file_path=current_file,
                            line_preview=f"matched non-goal pattern `{pat}`",
                            message="Modified a path explicitly listed under Non-Goals (possible scope creep).",
                        )
                    )
            continue
        if current_file is None or line.startswith("--- ") or line.startswith("@@ "):
            continue

        if line.startswith("+"):
            insertions += 1
            content = line[1:]
            if is_test_file(current_file):
                if any(p.search(content) for p in _ASSERTION_PATTERNS):
                    added_assertions_by_file[current_file] = added_assertions_by_file.get(current_file, 0) + 1
                if any(p.search(content) for p in _SKIP_PATTERNS):
                    findings.append(
                        AuditFinding(
                            severity="high",
                            rule_id="test-skip-added",
                            file_path=current_file,
                            line_preview=content.strip()[:120],
                            message="Added a test skip/xfail directive — verify this is not hiding a regression.",
                        )
                    )
                if any(p.search(content) for p in _FLAKY_SLEEP_PATTERNS):
                    findings.append(
                        AuditFinding(
                            severity="medium",
                            rule_id="flaky-sleep-added",
                            file_path=current_file,
                            line_preview=content.strip()[:120],
                            message="Added sleep/setTimeout in a test — fix root cause instead of masking flakiness.",
                        )
                    )
            if is_code_file(current_file) and any(p.search(content) for p in _SILENT_SWALLOW_PATTERNS):
                findings.append(
                    AuditFinding(
                        severity="high",
                        rule_id="silent-error-swallow",
                        file_path=current_file,
                        line_preview=content.strip()[:120],
                        message="Added a silent exception swallow — verify failures are not hidden.",
                    )
                )
            if is_code_file(current_file) and any(p.search(content) for p in _SUPPRESSION_PATTERNS):
                findings.append(
                    AuditFinding(
                        severity="medium",
                        rule_id="static-check-suppressed",
                        file_path=current_file,
                        line_preview=content.strip()[:120],
                        message="Added a linter/type-checker suppression comment — confirm justification.",
                    )
                )

        elif line.startswith("-"):
            deletions += 1
            content = line[1:]
            if is_test_file(current_file) and any(p.search(content) for p in _ASSERTION_PATTERNS):
                removed_assertions_by_file.setdefault(current_file, []).append(content.strip()[:120])

    # Flag net reduction of assertions in any modified test file
    for fpath, removed_list in removed_assertions_by_file.items():
        added_count = added_assertions_by_file.get(fpath, 0)
        if len(removed_list) > added_count:
            findings.append(
                AuditFinding(
                    severity="high",
                    rule_id="assertion-weakened",
                    file_path=fpath,
                    line_preview=f"-{len(removed_list)} assertions / +{added_count} assertions (e.g. `{removed_list[0]}`)",
                    message="Net reduction in test assertions — confirm the agent did not weaken tests to force green CI.",
                )
            )

    return AuditReport(
        files_changed=files_changed,
        insertions=insertions,
        deletions=deletions,
        findings=findings,
    )
