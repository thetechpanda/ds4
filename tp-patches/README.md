# Experimental build recipe

See [AGENTS.md](AGENTS.md) for PR-status, review-document, and patch-maintenance
rules.

This directory rebuilds the experimental code tree from `main`. The audited
base is `b3f50180ec2c7324892be1f50bc83555ccb8d5e7`, fetched on 9 November
2026. `series.json` has two ordered local patches: an integration of the
retained experimental changes and fixes with this base, followed by the native
embedding endpoint. The embedding step includes token-mean vectors, concurrent
embedding jobs, and model IDs based on the full GGUF file hash. The previous
eighteen-step recipe and its patch files are in `archive/20261031/`.

Run the maintenance check from a checkout containing this directory:

```sh
python3 tp-patches/maintain.py
python3 tp-patches/maintain.py --out /tmp/ds4-experimental
python3 tp-patches/maintain.py --offline --skip-tests
```

The default command fetches `main`, rebuilds in a temporary checkout, and
runs the model-free server and Qwen memory checks. `--out` keeps the checkout;
`--offline` uses cached refs; `--skip-tests` checks patch application only.
`build.py` is the lower-level patch applicator. It checks each patch hash and,
on the audited base, every intermediate and final tree pin. The recipe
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
