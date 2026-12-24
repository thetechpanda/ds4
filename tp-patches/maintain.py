#!/usr/bin/env python3
"""Refresh sources, rebuild the patch chain, and run model-free checks."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent


def run(args, *, cwd=SOURCE):
    print("+", " ".join(str(arg) for arg in args), flush=True)
    subprocess.run(args, cwd=cwd, check=True)


def source_entries(commit, *, cwd):
    entries = subprocess.check_output(["git", "ls-tree", "-z", commit], cwd=cwd)
    return [entry for entry in entries.split(b"\0") if entry and
            entry.split(b"\t", 1)[1] != b"tp-patches"]


def run_subject(commit):
    return subprocess.check_output(["git", "show", "-s", "--format=%s", commit], cwd=SOURCE).decode().strip()


def verify_edge_history(checkout, recipe):
    base = recipe["base"]
    run(["git", "merge-base", "--is-ancestor", base, "HEAD"])
    merges = subprocess.check_output(["git", "rev-list", "--merges", f"{base}..HEAD"], cwd=SOURCE)
    if merges:
        raise RuntimeError("Edge history contains merge commits above the audited main")
    expected = subprocess.check_output(
        ["git", "rev-list", "--reverse", f"{base}..HEAD"], cwd=checkout
    ).decode().splitlines()
    actual = subprocess.check_output(
        ["git", "rev-list", "--reverse", f"{base}..HEAD"], cwd=SOURCE
    ).decode().splitlines()
    previous = source_entries(base, cwd=SOURCE)
    source_commits = []
    for commit in actual:
        entries = source_entries(commit, cwd=SOURCE)
        if entries != previous:
            source_commits.append((commit, entries))
        previous = entries
    # The distribution patch represents a sequence of reviewable commits.
    steps = recipe["steps"]
    components = steps[0].get("components", [])
    if components:
        for (commit, entries), component in zip(source_commits, components):
            if entries != source_entries(component["review_tree"], cwd=SOURCE):
                raise RuntimeError(f"Mistral history mismatch at {commit}")
            subject = run_subject(commit)
            if subject != component["subject"]:
                raise RuntimeError(f"Unexpected Mistral subject at {commit}")
        if source_commits[len(components) - 1][1] != source_entries(expected[0], cwd=checkout):
            raise RuntimeError("Mistral commits differ from the distribution patch")
        source_commits = source_commits[len(components):]
        expected = expected[1:]
        steps = steps[1:]
    if len(source_commits) != len(expected):
        raise RuntimeError(f"Edge has {len(source_commits)} source commits; recipe has {len(expected)}")
    for (actual_commit, entries), expected_commit, step in zip(source_commits, expected, steps):
        if entries != source_entries(expected_commit, cwd=checkout):
            raise RuntimeError(f"Edge commit {actual_commit} does not match recipe step {step.get('file', step.get('pr'))}")
        subject = run_subject(actual_commit)
        label = f"PR #{step['pr']}" if step.get("pr") else step["file"]
        if step.get("pr"):
            label += ":" if step["kind"] == "local" else " "
        # Locally promoted commits can predate packaging. Allow their exact
        # recorded SHA after the source tree has already matched the step.
        promoted = (step["kind"] == "local" and not step.get("pr") and
                    actual_commit in step.get("source_commits", []))
        if not subject.startswith(label) and not promoted:
            raise RuntimeError(f"Edge commit {actual_commit} must be labeled {label}")
    print(f"Edge history matches all {len(recipe['steps'])} recipe steps above {base[:12]}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use already-fetched main and PR refs")
    parser.add_argument("--out", type=Path, help="keep the rebuilt checkout at this new path")
    parser.add_argument("--skip-tests", action="store_true", help="check patch application only")
    args = parser.parse_args()
    recipe = json.loads((HERE / "series.json").read_text())
    print(f"Audited base: {recipe['base']}")
    print(f"Retained local fixes: {len(recipe['local_fixes'])} (see LOCAL_FIXES.md)")

    if args.out:
        checkout = args.out.resolve()
        parent = None
    else:
        parent = Path(tempfile.mkdtemp(prefix="ds4-maintain-"))
        checkout = parent / "checkout"
    builder = [sys.executable, str(HERE / "build.py"), "--out", str(checkout)]
    if not args.offline:
        builder.append("--refresh")
    try:
        run(builder)
        verify_edge_history(checkout, recipe)
        if not args.skip_tests:
            run(["make", "-j4", "ds4", "ds4-server", "ds4_test", "tests/test_qwen4_memory"], cwd=checkout)
            run(["./ds4_test", "--server"], cwd=checkout)
            run(["./tests/test_qwen4_memory"], cwd=checkout)
        print(f"Maintenance check passed: {checkout}")
    except RuntimeError as exc:
        print(f"{exc}. Checkout: {checkout}", file=sys.stderr)
        raise SystemExit(1) from exc
    except subprocess.CalledProcessError as exc:
        print(f"Stopped at command exit {exc.returncode}. Checkout, if created: {checkout}", file=sys.stderr)
        print("Update the first moved PR pin or failed patch; preserve the fixes in LOCAL_FIXES.md.", file=sys.stderr)
        raise SystemExit(exc.returncode) from exc
    if parent:
        shutil.rmtree(parent)


if __name__ == "__main__":
    main()
