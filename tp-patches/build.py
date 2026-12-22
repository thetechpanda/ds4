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
    parser.add_argument("--base", help="explicit main commit or ref for a trial rebuild (default: origin/main)")
    parser.add_argument("--out", type=Path, help="new directory for the rebuilt checkout")
    parser.add_argument("--refresh", action="store_true", help="fetch main and PR heads before checking pins")
    args = parser.parse_args()
    recipe = json.loads((HERE / "series.json").read_text())
    inventory = recipe.get("pr_inventory", {})
    if set(inventory) != set(recipe["tracked_heads"]):
        raise SystemExit("PR inventory and tracked head pins must cover the same PRs")
    pr_steps = {}
    for step in recipe["steps"]:
        for source in step.get("components", [step]):
            if not source.get("pr"):
                continue
            number = str(source["pr"])
            if number in pr_steps:
                raise SystemExit(f"PR #{number} has multiple recipe entries")
            pr_steps[number] = step.get("file", f"PR #{number}")
            if source.get("head_at_audit") != recipe["tracked_heads"].get(number):
                raise SystemExit(f"PR #{number} step head differs from its tracked head pin")
    for number, entry in inventory.items():
        if entry["observed_head"] != recipe["tracked_heads"][number]:
            raise SystemExit(f"PR #{number} inventory head differs from its tracked head pin")
        if entry.get("step") != pr_steps.get(number):
            raise SystemExit(f"PR #{number} inventory step differs from the actual recipe")
        if entry["integration"] in {"merge-local", "partial-local"} and number not in pr_steps:
            raise SystemExit(f"PR #{number} is locally integrated but has no PR step")
    if set(pr_steps) - set(inventory):
        raise SystemExit("Every PR step must have an inventory entry")
    prs = sorted(int(number) for number in recipe["tracked_heads"])
    if args.refresh:
        git("fetch", "origin", "main", *(
            f"+refs/pull/{number}/head:refs/remotes/origin/pr/{number}" for number in prs
        ), capture=False)
    moved = []
    for number, expected in recipe["tracked_heads"].items():
        head = git("rev-parse", f"origin/pr/{number}").decode().strip()
        if head != expected:
            moved.append(f"PR #{number} moved: {head}; expected {expected}")
    if moved:
        raise SystemExit("\n".join(moved))
    print(f"All {len(recipe['tracked_heads'])} tracked PR heads match the recorded pins.")
    for step in recipe["steps"]:
        if step["kind"] == "remote":
            git("cat-file", "-e", f"{step['commit']}^{{commit}}")
            if step.get("base"):
                git("cat-file", "-e", f"{step['base']}^{{commit}}")
                subprocess.run(
                    ["git", "merge-base", "--is-ancestor", step["base"], step["commit"]],
                    cwd=SOURCE, check=True,
                )

    base = git("rev-parse", args.base or "origin/main").decode().strip()
    pinned_base = base == recipe["base"]
    if not pinned_base and args.base is None:
        raise SystemExit(
            f"Upstream main moved: {base}; audited base is {recipe['base']}. "
            "Reroll affected patches using --base origin/main and update the tree pins."
        )
    if args.out:
        dest = args.out.resolve()
        dest.mkdir(parents=True, exist_ok=False)
    else:
        dest = Path(tempfile.mkdtemp(prefix="ds4-tp-patches-"))
    try:
        git("clone", "--shared", "--no-checkout", str(SOURCE), str(dest))
        git("checkout", "--detach", base, cwd=dest)
        git("config", "user.name", "TP patch builder", cwd=dest)
        git("config", "user.email", "tp-patches@localhost", cwd=dest)
        for number, step in enumerate(recipe["steps"], 1):
            if step["kind"] == "local":
                patch = (HERE / step["file"]).read_bytes()
                actual = hashlib.sha256(patch).hexdigest()
                if actual != step["sha256"]:
                    raise RuntimeError(f"local patch checksum changed: {step['file']}")
                label = step["file"]
                if step.get("pr"):
                    label = f"PR #{step['pr']}: {step['reason']} ({step['head_at_audit'][:12]})"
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
            commit_args = ["commit", "-qm", label]
            if step.get("source_commits"):
                sources = ", ".join(step["source_commits"])
                commit_args.extend(["-m", f"Historical source commits: {sources}"])
            if step.get("pr"):
                entry = inventory[str(step["pr"])]
                commit_args.extend(["-m", f"Historical PR source head: {entry['historical_source_head']}"])
            if step.get("shared_hunks"):
                paths = ", ".join(sorted({h["path"] for h in step["shared_hunks"]}))
                commit_args.extend(["-m", f"Overlapping historical adaptations: {paths}. See series.json."])
            git(*commit_args, cwd=dest)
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
