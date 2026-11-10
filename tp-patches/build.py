#!/usr/bin/env python3
"""Rebuild the experimental tree from main and pinned PR/local patches."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent


def git(*args, cwd=SOURCE, input_data=None, capture=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, input=input_data, check=True,
        stdout=subprocess.PIPE if capture else None,
    ).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="main commit or ref to rebuild from")
    parser.add_argument("--out", type=Path, help="new directory for the rebuilt checkout")
    parser.add_argument("--refresh", action="store_true", help="fetch main and PR heads before checking pins")
    args = parser.parse_args()
    recipe = json.loads((HERE / "series.json").read_text())
    prs = sorted(int(number) for number in recipe["tracked_heads"])
    if args.refresh:
        git("fetch", "origin", "main", *(
            f"+refs/pull/{number}/head:refs/remotes/origin/pr/{number}" for number in prs
        ), capture=False)
    for number, expected in recipe["tracked_heads"].items():
        head = git("rev-parse", f"origin/pr/{number}").decode().strip()
        if head != expected:
            raise SystemExit(f"PR #{number} moved: {head}; expected {expected}")
    for step in recipe["steps"]:
        if step["kind"] == "remote":
            git("cat-file", "-e", f"{step['commit']}^{{commit}}")
            if step.get("base"):
                git("cat-file", "-e", f"{step['base']}^{{commit}}")
                subprocess.run(
                    ["git", "merge-base", "--is-ancestor", step["base"], step["commit"]],
                    cwd=SOURCE, check=True,
                )

    base = git("rev-parse", args.base).decode().strip()
    pinned_base = base == recipe["base"]
    if args.out:
        dest = args.out.resolve()
        dest.mkdir(parents=True, exist_ok=False)
    else:
        dest = Path(tempfile.mkdtemp(prefix="ds4-tp-patches-"))
    try:
        archive = subprocess.Popen(["git", "archive", base], cwd=SOURCE, stdout=subprocess.PIPE)
        unpack = subprocess.run(["tar", "-xf", "-", "-C", str(dest)], stdin=archive.stdout)
        archive.stdout.close()
        if unpack.returncode or archive.wait():
            raise RuntimeError("could not unpack the base tree")
        git("init", "-q", cwd=dest)
        git("config", "user.name", "TP patch builder", cwd=dest)
        git("config", "user.email", "tp-patches@localhost", cwd=dest)
        git("add", "-f", "-A", cwd=dest)
        git("commit", "-qm", "main base", cwd=dest)
        for number, step in enumerate(recipe["steps"], 1):
            if step["kind"] == "local":
                patch = (HERE / step["file"]).read_bytes()
                actual = hashlib.sha256(patch).hexdigest()
                if actual != step["sha256"]:
                    raise RuntimeError(f"local patch checksum changed: {step['file']}")
                label = step["file"]
            else:
                if step.get("base"):
                    diff_args = ["diff", "--binary", "--full-index", step["base"], step["commit"]]
                else:
                    diff_args = ["show", "--format=", "--binary", "--full-index", step["commit"]]
                if step.get("paths"):
                    diff_args.extend(["--", *step["paths"]])
                patch = git(*diff_args)
                label = f"PR #{step['pr']} {step['commit'][:12]}"
                if step.get("paths"):
                    label += f" ({', '.join(step['paths'])})"
            print(f"{number:02d}/{len(recipe['steps'])} {label}", flush=True)
            git("apply", "--index", "-", cwd=dest, input_data=patch, capture=False)
            tree = git("write-tree", cwd=dest).decode().strip()
            if pinned_base and step.get("tree") and tree != step["tree"]:
                raise RuntimeError(f"tree mismatch after {label}: {tree} != {step['tree']}")
            git("commit", "-qm", label, cwd=dest)
        final = git("rev-parse", "HEAD^{tree}", cwd=dest).decode().strip()
        if pinned_base and final != recipe["target_tree"]:
            raise RuntimeError(f"final tree mismatch: {final} != {recipe['target_tree']}")
        print(f"Built {final} at {dest}")
        if not pinned_base:
            print("Base differs from the audited main; patch application passed, tree pins were skipped.")
    except BaseException:
        print(f"Stopped at {dest}; inspect the checkout and failed patch.", file=sys.stderr)
        raise
    if not args.out:
        shutil.rmtree(dest)


if __name__ == "__main__":
    main()
