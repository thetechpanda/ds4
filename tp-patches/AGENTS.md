# Instructions for `tp-patches`

This directory is the existing, canonical patch recipe and PR review area. Keep
the path in place. Its `series.json`, patches, maintenance scripts, and retained
fix inventory describe the experimental tree; do not treat them as disposable
merge scaffolding.

## PR status and review notes

- Keep `ACTIVE_PR_AUDIT.md` as the canonical PR status and performance record.
  Record GitHub state separately from local integration state: `upstream`,
  `merge-local`, `partial-local`, or `not-applied`.
- A GitHub-open PR may already be present in `main` or this local recipe. Verify
  the pinned base and current PR head before changing an integration label.
  Conversely, text in a PR comment saying “merged” is not proof of GitHub merge
  state or code presence. Record conflicts between the page state, comment, and
  local refs explicitly.
- Keep the rolling-week inventory and older still-open optimization PRs in
  distinct lists. Update totals to match each list; do not count an older PR
  twice.
- Keep status inventories focused on GitHub state and local integration.
  Record performance separately in the `ACTIVE_PR_AUDIT.md` ledger, grouped by
  model (DeepSeek/V4, Qwen, GLM and other families), followed by **Engine-wide**
  for model-independent changes. Link status rows to the ledger instead of
  mixing benchmark numbers into chronological rows. Give each performance item
  its PR link, state, hardware, quantization, measured result, baseline and
  remaining validation when reported. Derive any separate summary from this
  ledger rather than making it a second status source.
- Mark performance numbers as PR-reported unless independently reproduced in
  this checkout. Keep correctness/parity evidence separate from speed evidence.
  Include a date for each status snapshot and distinguish PRs from related issue
  patches.
- Do not merge PRs, change GitHub state, or import a candidate into the recipe
  just because it appears in the review list. Those actions require a separate
  explicit task.

## Patch recipe maintenance

- `series.json` is the ordered source of truth for the rebuilt code tree. Keep
  its hashes, tree pins, tracked PR heads, and local-fix records consistent with
  the actual patch sequence.
- Fix regressions introduced by an existing recipe step in the owning patch
  and reroll the affected steps. Merge overlapping local patches when required
  to keep a coherent change; preserve individually labeled PR provenance.
- Preserve every fix documented in `LOCAL_FIXES.md` when rebasing, removing, or
  replacing a bundled patch. A successful patch application alone does not prove
  behavioral equivalence.
- Follow `README.md` and `maintain.py` for recipe rebuilds. Do not change recipe
  code or pins during a PR inventory-only review.

- The active recipe must apply sequentially with `git apply --index` on the
  current upstream `origin/main`. Keep existing feature and PR patch boundaries
  when rerolling, adapting only affected steps and recording any upstream-absorbed
  steps. Verify every tree pin and compare the final rebuilt source tree with
  the intended Edge source tree (excluding `tp-patches`).

- A locally retained PR must have one individually labeled recipe step and a
  matching entry in `series.json`'s PR inventory. Preserve the historical
  source head separately from the observed current head. An upstream-absorbed
  or absent PR may be tracked with no local step.
- When extracting or rerolling historical adaptations, preserve the net diff
  from upstream. Avoid removing upstream content in an early integration patch
  only to re-add the same content in a later PR patch. Record shared hunks and
  verify the intended final source tree and the linear source commit history.

## Mistral performance work

- For the Mistral Nano performance goal, execute `MISTRAL_PERFORMANCE_PLAN.md`
  end to end. Keep its phase status and resume action current and put measured
  results in `ACTIVE_PR_AUDIT.md`. A failed experiment is an iteration, not
  completion of the goal. Follow the plan’s benchmark and completion checks.
