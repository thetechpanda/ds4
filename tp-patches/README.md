# Experimental build recipe

See [AGENTS.md](AGENTS.md) for PR-status, review-document, and patch-maintenance
rules.

This directory rebuilds the experimental code tree from `main`. The audited
base is `b3f50180ec2c7324892be1f50bc83555ccb8d5e7`, fetched on 9 November
2026. `series.json` has eight ordered steps. It retains the experimental changes
and fixes, integrates PRs #1328, #1322, #1323 and #1312, restores the queued
V4.1 decode paths, repairs the Metal shader merge, and applies the native embedding endpoint **last**. The
embedding step includes token-mean vectors (served as a JSON array of floats by
default, or as base64-encoded little-endian float32 bytes for
`encoding_format: "base64"`, the form the official OpenAI SDK requests),
concurrent embedding jobs, a default 8192-token per-input cap configurable with
`DS4_EMBEDDING_INPUT_CAP` (also bounded by server context), and
model IDs based on the full GGUF file hash, computed in the background after the HTTP listener starts, and per-second aggregate embedding throughput logs. The 9 November recipe is in
`archive/20261109/`; the older eighteen-step recipe is in `archive/20261031/`.

Run the maintenance check from a checkout containing this directory:

```sh
python3 tp-patches/maintain.py
python3 tp-patches/maintain.py --out /tmp/ds4-experimental
python3 tp-patches/maintain.py --offline --skip-tests
```

The default command fetches `main`, rebuilds in a temporary checkout, and
runs the model-free server and Qwen memory checks. `--out` keeps the checkout;
`--offline` uses cached refs; `--skip-tests` checks patch application only.
`build.py` is the lower-level patch applicator. It checks each local patch hash,
each tracked PR head and, on the audited base, every intermediate and final tree
pin. Remote steps can use a pinned commit or a pinned base-to-head PR range. The recipe
directory itself is packaging and is excluded from the rebuilt code tree.

For a newer `main`, run the builder with that base, resolve the first failed
patch, and update the patch hashes and tree pins. Preserve every fix in
[LOCAL_FIXES.md](LOCAL_FIXES.md). A clean patch application alone does not
establish behavior; rerun model and hardware checks relevant to the changed
code. The archived recipe records the original local bundles and PR-sourced
steps, including their audited source commits and tree pins.

See [ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md) for the dated PR inventory and
performance record. Its PR integration labels describe that snapshot, not a
fresh GitHub status check.
