"""CLI entrypoint for verify-gate."""

from __future__ import annotations

import argparse
import json
import sys
from importlib import resources
from pathlib import Path

from verify_gate import __version__
from verify_gate.audit import audit_diff_text, get_git_diff, parse_non_goal_globs
from verify_gate.receipt import run_verification

SKILL_TARGETS: dict[str, Path] = {
    "claude": Path(".claude/skills/ai-coding-critical-thinking/SKILL.md"),
    "codex": Path(".codex/skills/ai-coding-critical-thinking/SKILL.md"),
    "cursor": Path(".cursor/rules/ai-coding-critical-thinking.mdc"),
    "antigravity": Path(".gemini/skills/ai-coding-critical-thinking/SKILL.md"),
}


def _read_template(filename: str) -> str:
    return resources.files("verify_gate.templates").joinpath(filename).read_text(encoding="utf-8")


def cmd_init(args: argparse.Namespace) -> int:
    repo_dir = Path(args.dir).resolve()
    target = repo_dir / ".verify-gate" / "preflight.md"
    if target.exists() and not args.force:
        print(f"Already exists: {target} (use --force to overwrite)")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(_read_template("preflight.md"), encoding="utf-8")
    print(f"Created pre-flight contract: {target}")
    return 0


def _is_enforce_mode(args: argparse.Namespace) -> bool:
    return bool(getattr(args, "strict", False)) or getattr(args, "mode", "observe") == "enforce"


def cmd_audit(args: argparse.Namespace) -> int:
    repo_dir = Path(args.dir).resolve()
    preflight_globs = parse_non_goal_globs(repo_dir / ".verify-gate" / "preflight.md")
    merged_non_goals = list(dict.fromkeys([*preflight_globs, *(args.non_goal or [])]))
    diff_text = get_git_diff(repo_dir, base_ref=args.base, staged=args.staged)
    report = audit_diff_text(
        diff_text,
        non_goal_patterns=merged_non_goals,
        allow_verifier_edits=bool(args.allow_verifier_edits),
    )
    enforce = _is_enforce_mode(args)
    mode_label = "enforce" if enforce else "observe"

    if args.json:
        payload = report.to_dict()
        payload["mode"] = mode_label
        payload["would_block"] = report.high_count > 0
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"verify-gate audit ({mode_label}) | files={len(report.files_changed)} "
            f"(+{report.insertions}/-{report.deletions}) | "
            f"high={report.high_count} medium={report.medium_count}"
        )
        if not report.findings:
            print("PASS: No automated red flags detected in git diff.")
        else:
            for f in report.findings:
                print(f"  [{f.severity.upper()}] {f.rule_id} ({f.file_path}): {f.message}")
                print(f"      -> {f.line_preview}")
            if not enforce and report.high_count > 0:
                print("OBSERVE: Would block in enforce mode (--mode enforce / --strict).")

    if enforce and report.high_count > 0:
        return 2
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    repo_dir = Path(args.dir).resolve()
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = repo_dir / output_path

    _, evidences, report = run_verification(
        repo_dir=repo_dir,
        commands=args.cmd,
        output_path=output_path,
        base_ref=args.base,
        staged=args.staged,
        non_goal_patterns=args.non_goal,
    )

    failed = [e for e in evidences if e.exit_code != 0]
    print(
        f"Verification receipt written to: {output_path}\n"
        f"Commands: {len(evidences) - len(failed)}/{len(evidences)} passed | "
        f"Audit findings: high={report.high_count}, medium={report.medium_count}"
    )
    if failed:
        return 1
    if _is_enforce_mode(args) and report.high_count > 0:
        return 2
    return 0


def cmd_install_skill(args: argparse.Namespace) -> int:
    base_dir = Path.home() if args.global_install else Path(args.dir).resolve()
    rel_target = SKILL_TARGETS[args.target]
    dest = base_dir / rel_target
    if dest.exists() and not args.force:
        print(f"Skill already installed at: {dest} (use --force to overwrite)")
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(_read_template("SKILL.md"), encoding="utf-8")
    print(f"Installed AI Coding Critical Thinking skill for {args.target}: {dest}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="verify-gate",
        description="Hard-evidence verification CLI & Agent Skill kit for AI coding workflows.",
    )
    parser.add_argument("--version", action="version", version=f"verify-gate {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create .verify-gate/preflight.md contract in the repo.")
    p_init.add_argument("--dir", default=".", help="Target repository directory (default: .)")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing preflight.md")
    p_init.set_defaults(func=cmd_init)

    p_audit = sub.add_parser("audit", help="Audit git diff for weakened tests, skips, silent swallows, or scope drift.")
    p_audit.add_argument("--dir", default=".", help="Target repository directory (default: .)")
    p_audit.add_argument("--base", default=None, help="Compare against a git base ref (e.g. origin/main)")
    p_audit.add_argument("--staged", action="store_true", help="Audit staged changes only")
    p_audit.add_argument("--non-goal", action="append", default=[], help="Forbidden path/glob pattern (repeatable)")
    p_audit.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    p_audit.add_argument(
        "--mode",
        choices=("observe", "enforce"),
        default="observe",
        help="Graduated gate mode: observe logs would-block findings; enforce exits 2 on high-severity findings",
    )
    p_audit.add_argument(
        "--allow-verifier-edits",
        action="store_true",
        help="Explicitly allow edits to verifier governance files (REVIEW.md, preflight.md, skills)",
    )
    p_audit.add_argument("--strict", action="store_true", help="Alias for --mode enforce (exit 2 on high findings)")
    p_audit.set_defaults(func=cmd_audit)

    p_run = sub.add_parser("run", help="Run verification commands and emit tamper-evident VERIFICATION_RECEIPT.md.")
    p_run.add_argument("--dir", default=".", help="Target repository directory (default: .)")
    p_run.add_argument("--cmd", action="append", required=True, help="Verification command to execute (repeatable)")
    p_run.add_argument("--output", default="VERIFICATION_RECEIPT.md", help="Output receipt markdown path")
    p_run.add_argument("--base", default=None, help="Compare diff against a git base ref")
    p_run.add_argument("--staged", action="store_true", help="Audit staged diff only")
    p_run.add_argument("--non-goal", action="append", default=[], help="Forbidden path/glob pattern (repeatable)")
    p_run.add_argument(
        "--mode",
        choices=("observe", "enforce"),
        default="observe",
        help="Graduated gate mode for diff audit (default: observe)",
    )
    p_run.add_argument("--strict", action="store_true", help="Alias for --mode enforce (exit 2 on high findings)")
    p_run.set_defaults(func=cmd_run)

    p_skill = sub.add_parser("install-skill", help="Install the bundled AI Coding Critical Thinking SKILL.md.")
    p_skill.add_argument(
        "--target",
        choices=sorted(SKILL_TARGETS.keys()),
        required=True,
        help="Target AI coding agent (claude | codex | cursor | antigravity)",
    )
    p_skill.add_argument("--dir", default=".", help="Project root for local skill install (default: .)")
    p_skill.add_argument("--global", dest="global_install", action="store_true", help="Install under user home directory (~)")
    p_skill.add_argument("--force", action="store_true", help="Overwrite existing skill file")
    p_skill.set_defaults(func=cmd_install_skill)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
