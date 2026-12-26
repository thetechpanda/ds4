# Instructions for `tp-patches`

This directory is the existing, canonical patch recipe and PR review area. Keep
the path in place. Its `series.json`, patches, maintenance scripts, and retained
fix inventory describe the experimental tree; do not treat them as disposable
merge scaffolding.

All agents working in this repository—regardless of which directory they
touch—must read and comply with this file alongside `AGENT.md` and
`CONTRIBUTING.md`. Stop and report if any of the three is missing or if
they conflict. Any delegator must explicitly pass this obligation to every
nested child, including `general` and `explore` subagents. Role-appropriate
compliance evidence is required before accepting work; noncompliance is
rejected.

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

Use this ordered checklist for a recipe rebase; clean patch application or a
self-reproduced tree is not behavioral proof.
1. **Isolate and pin.** Record both the old audited base and fetched
   `origin/main` target SHA, plus current Edge source commit, recipe revision and
   relevant PR heads. Work in a new disposable checkout;
   leave the original checkout and delivery refs untouched. Verify a backup,
   inventory untracked/ignored files, and protect user data from destructive
   cleanup or replacement.
2. **Establish ancestry and scope.** Check pinned base and source/PR ancestry;
   identify duplicate ancestors and upstream-absorbed changes before replay.
   Never replay upstream ancestors as recipe changes.
   `series.json` is the ordered source of truth: keep hashes, tree pins,
   tracked PR heads and local-fix records consistent. A locally retained PR
   needs one individually labeled step and matching inventory entry; an absent
   or upstream-absorbed PR may have no local step. Preserve historical source
   head separately from observed head. Do not change recipe code or pins during
   an inventory-only review.
3. **Inventory behavior independently.** Compare upstream's delta from the
   pinned base with old Edge behavior, including features whose patches apply
   cleanly. Trace changed server API signatures through all callers; inspect
   cache sizing, lifetime and eviction paths and tests. For Metal, match shader
   declarations, definitions and dispatch; specifically check PR #1061's
   shared `dsv41_mma_coord` helper interaction. Read source and tests to verify
   agent claims directly:
   reports, patch success and pins are not independent evidence.
4. **Replay cumulatively.** Apply in order with `git apply --index` to pinned
   upstream, evaluating every step against its actual predecessors, not bare
   `main`. Keep feature/PR boundaries when coherent; merge overlapping local
   patches when required; adapt affected steps, record absorbed steps/shared
   hunks, and do not remove upstream content only to restore it later. Fix
   regressions in their owning patch and reroll
   affected successors. Preserve every `LOCAL_FIXES.md` fix and PR provenance;
   archive replaced material before updating hashes and tree pins.
5. **Reconcile source and history.** Independently compare rebuilt source with
   intended Edge source (excluding `tp-patches`). Review the complete linear
   history: commit count, order, subjects, tree changes, non-source commits and
   Mistral/component boundaries. Compare against the pinned old Edge range and
   account for every omission and absorption; never substitute generated
   history. The 192-to-147 total-commit reduction is a historical example, not
   the current range (191). Verify every Mistral boundary and component mapping.
6. **Run gates and state limits.** Follow `README.md` and the scripts. Fetch
   refs, then run `python3 tp-patches/build.py --base <new-sha>` as a trial
   before repinning; tree checks are skipped only when `<new-sha>` differs from
   the audited base. After updating pins for the accepted target, run
   `python3 tp-patches/maintain.py --offline` against the repinned recipe;
   `--skip-tests` is never sufficient. The scripts check recipe pins/history
   and model-free server/Qwen paths, not Metal runtime or DeepSeek numerical
   correctness. Separately run a clean full build (`make clean && make`) and
   affected-path tests required by `CONTRIBUTING.md` and `AGENT.md`. On macOS,
   any Metal library or dispatch
   change—including DeepSeek—requires `make test-mistral5-vision-metal`; it
   compiles the library but is not DeepSeek numerical proof. Run relevant
   numerical/affected-path checks. Do not start CUDA,
   distributed, model inference or other heavy/unavailable checks without
   explicit user approval.
7. **Stop before promotion unless evidenced.** Recheck fetched `origin/main`
   and record its exact current SHA; also recheck the delivery ref and checkout,
   user data and backup. Any drift from the reviewed state means stop and
   investigate. Record commands, machine/backend, results and limitations. All
   reviews and gates must pass before advancing delivery refs or replacing a
   user checkout; obtain and record explicit approval for unavailable checks.
   Missing approval or any failed check blocks promotion.
8. **Post-check and recover safely.** After promotion, recheck refs, pins,
   source tree, untracked/user data and backup availability. If a check fails
   or post-check differs, stop further actions, preserve the isolated
   checkout/logs, and restore only from verified backup through a
   non-destructive recovery path.

## Mistral performance work

- For the Mistral Nano performance goal, execute `MISTRAL_PERFORMANCE_PLAN.md`
  end to end. Keep its phase status and resume action current and put measured
  results in `ACTIVE_PR_AUDIT.md`. A failed experiment is an iteration, not
  completion of the goal. Follow the plan’s benchmark and completion checks.
