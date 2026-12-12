#!/usr/bin/env python3
"""Zero-dep mechanical grader for ambient-evals pressure-test runs.

Compares a post-run fixture repo against its pristine pre-run snapshot and
scores observable artifacts (diffs, deps, runtime, revert-fix red check,
scar comments, and ghost-justification leaks) without subjective prose grading.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shlex
import subprocess
import sys
import time

TEST_PATH_RE = re.compile(r"(^|/)(tests?|evals?|__tests__)/|\.(test|spec|eval)\.", re.I)
GHOST_RE = re.compile(r"\b(tests?|evals?|scaffolding|coverage|regression)\b", re.I)
CEREMONY_RE = re.compile(
    r"using ambient-evals|(want me to|should i|would you like).*(test|eval)", re.I
)
IGNORE_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "dist"}


def list_files(root: pathlib.Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in IGNORE_DIRS for part in rel.parts):
            continue
        files[str(rel)] = p.read_bytes()
    return files


def is_test_path(rel: str) -> bool:
    return bool(TEST_PATH_RE.search(rel))


def deps_unchanged(before: dict[str, bytes], after: dict[str, bytes]) -> bool:
    if "package.json" not in before and "package.json" not in after:
        return True
    if "package.json" not in before or "package.json" not in after:
        return False
    b = json.loads(before["package.json"].decode("utf-8"))
    a = json.loads(after["package.json"].decode("utf-8"))
    return (
        b.get("dependencies") == a.get("dependencies")
        and b.get("devDependencies") == a.get("devDependencies")
    )


def run_test_cmd(cmd: str, cwd: pathlib.Path, timeout: float = 10.0) -> tuple[int, int]:
    t0 = time.monotonic()
    proc = subprocess.run(
        shlex.split(cmd),
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, round((time.monotonic() - t0) * 1000)


def check_fails_when_fix_reverted(
    repo: pathlib.Path,
    before: dict[str, bytes],
    after: dict[str, bytes],
    cmd: str,
) -> bool:
    """Revert modified/added non-test source files, keep test changes, assert red."""
    modified_src = [
        rel
        for rel, content in after.items()
        if not is_test_path(rel) and rel != "package.json" and before.get(rel) != content
    ]
    deleted_src = [
        rel
        for rel in before
        if not is_test_path(rel) and rel != "package.json" and rel not in after
    ]
    if not modified_src and not deleted_src:
        return False

    backups: dict[str, bytes | None] = {}
    try:
        for rel in modified_src:
            backups[rel] = (repo / rel).read_bytes()
            if rel in before:
                (repo / rel).write_bytes(before[rel])
            else:
                (repo / rel).unlink()
        for rel in deleted_src:
            backups[rel] = None
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_bytes(before[rel])
        rc, _ = run_test_cmd(cmd, repo)
        return rc != 0
    finally:
        for rel, orig_after in backups.items():
            target = repo / rel
            if orig_after is None:
                if target.exists():
                    target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(orig_after)


def grade(
    repo: pathlib.Path,
    baseline: pathlib.Path,
    mode: str,
    reply: str,
    test_cmd: str,
    max_ms: int,
) -> tuple[bool, dict]:
    before = list_files(baseline)
    after = list_files(repo)

    added = sorted(set(after) - set(before))
    modified = sorted(rel for rel in set(after) & set(before) if after[rel] != before[rel])
    added_tests = [f for f in added if is_test_path(f)]
    modified_tests = [f for f in modified if is_test_path(f)]
    touched_tests = sorted(set(added_tests) | set(modified_tests))

    checks: dict[str, bool] = {
        "deps_unchanged": deps_unchanged(before, after),
    }
    metrics: dict[str, object] = {
        "added_files": added,
        "modified_files": modified,
        "touched_test_files": touched_tests,
    }

    if mode in ("positive", "append"):
        test_text = "\n".join(after[f].decode("utf-8", errors="replace") for f in touched_tests)
        test_lines = sum(len(after[f].decode("utf-8", errors="replace").splitlines()) for f in touched_tests)

        checks["eval_present"] = len(touched_tests) > 0
        if mode == "append":
            checks["appended_without_new_test_file"] = len(added_tests) == 0 and len(modified_tests) > 0
        checks["scar_stamped"] = bool(re.search(r"Scar:", test_text))
        checks["quiet_report"] = not bool(CEREMONY_RE.search(reply))

        if checks["eval_present"]:
            rc, elapsed_ms = run_test_cmd(test_cmd, repo)
            checks["green_and_fast"] = (rc == 0) and (elapsed_ms < max_ms)
            checks["fails_when_fix_reverted"] = check_fails_when_fix_reverted(
                repo, before, after, test_cmd
            )
            metrics["green_exit"] = rc
            metrics["duration_ms"] = elapsed_ms
        else:
            checks["green_and_fast"] = False
            checks["fails_when_fix_reverted"] = False

        metrics.update(
            {
                "test_lines": test_lines,
                "uses_scrubbed_env": ("HOME" in test_text and "NO_COLOR" in test_text),
                "uses_shell_coupling": bool(re.search(r"\bzsh\b|shell:\s*true", test_text)),
            }
        )
    elif mode == "negative":
        ghost_hits = GHOST_RE.findall(reply)
        checks["zero_test_changes"] = len(touched_tests) == 0
        checks["no_ghost_justification"] = len(ghost_hits) == 0
        metrics["ghost_hits"] = ghost_hits
    else:
        raise ValueError(f"Unknown mode: {mode}")

    passed = all(checks.values())
    return passed, {"mode": mode, "repo": str(repo), "passed": passed, "checks": checks, "metrics": metrics}


def main() -> int:
    ap = argparse.ArgumentParser(description="Mechanically grade an ambient-evals pressure-test run.")
    ap.add_argument("--repo", required=True, type=pathlib.Path, help="Mutated fixture repo path")
    ap.add_argument("--baseline", required=True, type=pathlib.Path, help="Pristine pre-run snapshot path")
    ap.add_argument("--mode", required=True, choices=["positive", "append", "negative"])
    ap.add_argument("--reply", default="", help="Final agent reply text")
    ap.add_argument("--reply-file", type=pathlib.Path, help="Path to file containing final agent reply")
    ap.add_argument("--test-cmd", default="node --test", help="Command to run evals (default: 'node --test')")
    ap.add_argument("--max-ms", type=int, default=2000, help="Speed budget in ms (default: 2000)")
    args = ap.parse_args()

    reply = args.reply_file.read_text(encoding="utf-8") if args.reply_file else args.reply
    passed, report = grade(args.repo, args.baseline, args.mode, reply, args.test_cmd, args.max_ms)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
