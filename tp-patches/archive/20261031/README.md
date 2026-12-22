# Experimental build recipe

See [AGENTS.md](AGENTS.md) for PR-status, review-document, and patch-maintenance
rules.

This directory rebuilds the tracked experimental code tree from upstream `main`.
The audited base is `c97964b8aa77034a8e17afb10ca7a686c40ab511` (30 October
2026). `series.json` is the ordered recipe: twelve local patches and six steps
sourced from six pinned commits across five PRs. It includes the
latest #1175 follow-up for server code; its test is reconciled locally with the
existing Responses test. The #1059 follow-up is locally reconciled because the
branch has a different cache-load signature. The final local feature step adds
native embeddings and full-GGUF-hash model IDs. #1154 is already in `main`.

Run the maintenance check from a checkout containing this directory:

```sh
python3 tp-patches/maintain.py
python3 tp-patches/maintain.py --out /tmp/ds4-experimental
python3 tp-patches/maintain.py --offline --skip-tests
```

The default command fetches `main` and every tracked PR head, rebuilds in a
temporary checkout, and runs the model-free server and Qwen memory checks.
`--out` keeps the rebuilt checkout. `--offline` uses cached refs and
`--skip-tests` checks patch application only. A moved PR head stops before the
build, including when that PR was adapted into a local patch. A failed patch
leaves its checkout in place for inspection.

`build.py` is the lower-level patch applicator. It checks every pinned tree
against the audited base and can be run directly with `--base`, `--out`, or
`--refresh`.
With a newer `main`, patches are attempted in the same order and stop on the
first failed application. Intermediate tree checks apply only to the audited
base. A clean build from that base must produce the exact code tree recorded in
`series.json`. The recipe directory itself is packaging and is not copied into
the rebuilt checkout.

Local patches have an explicit `role` in `series.json`. `bug-fix` steps are
retained fixes, `optimization` steps are local performance work, `integration`
steps reconcile source code and tests, `feature` steps add local capabilities,
and `local-bundle` steps combine older adjacent branch commits.
[LOCAL_FIXES.md](LOCAL_FIXES.md) lists the fixes inside those bundles, so they
cannot be mistaken for disposable merge scaffolding.

When maintenance stops:

1. Compare a moved PR's old and new heads with `git log --oneline OLD..NEW` and
   `git range-diff BASE..OLD BASE..NEW`, using their common base. Update its pinned source commit and
   reconcile only the affected local step. If the code reached `main`, remove
   the redundant source step instead.
2. For a failed patch on new `main`, inspect the preserved checkout and repair
   that first step. Keep every retained fix listed in `LOCAL_FIXES.md`.
3. Update `series.json` hashes and tree pins after rebuilding the desired code,
   then rerun `maintain.py`. Do not accept a successful apply alone as proof of
   the same behaviour; run the model and hardware checks relevant to the edits.

See [ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md) for the past-week PR inventory and
the candidates that were not imported into this experimental tree.
