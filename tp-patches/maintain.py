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
        if not args.skip_tests:
            run(["make", "-j4", "ds4", "ds4-server", "ds4_test", "tests/test_qwen4_memory"], cwd=checkout)
            run(["./ds4_test", "--server"], cwd=checkout)
            run(["./tests/test_qwen4_memory"], cwd=checkout)
        print(f"Maintenance check passed: {checkout}")
    except subprocess.CalledProcessError as exc:
        print(f"Stopped at command exit {exc.returncode}. Checkout, if created: {checkout}", file=sys.stderr)
        print("Update the first moved PR pin or failed patch; preserve the fixes in LOCAL_FIXES.md.", file=sys.stderr)
        raise SystemExit(exc.returncode) from exc
    if parent:
        shutil.rmtree(parent)


if __name__ == "__main__":
    main()
