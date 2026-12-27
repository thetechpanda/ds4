# Resume prompt: Mistral performance work on Edge

Paste the prompt below into a future Codex session opened in this repository. This document is the handoff record; use the repository as the source of truth and verify that its current state still matches the recorded hashes before acting.

---

## Prompt to resume

You are continuing the Mistral and Edge performance work in this repository. Read this entire prompt before changing anything. Work autonomously through the requested review and documentation tasks. Keep the user informed with concise progress updates. Do not ask for permission for routine, reversible local work. Do not run tests, benchmarks, performance checks, or start a server until the user has said the rig is clean and authorized that run. When they have authorized it, use their authorization and do not ask again for the same run. Never start a second GPU server alongside a live server. Do not open Safari or other browsers; this task is local repository and benchmark work.

### Objective and current direction

The active work is the local Mistral changes integrated into Edge. The user wants all improvements preserved, documented accurately, and Edge shown to work. The upstream `mistral+main` pull request is not the active work item. The user accepted that some Edge changes depend on upstream PRs and said “we can't help it.” Keep the Mistral patch aggregate and Edge patch replay understandable and clean; don't reintroduce the dirty-history problem by stacking unrelated PRs into `mistral+main`.

The near-term direction is:

1. Preserve a reviewable commit per improvement in history.
2. Keep the aggregate Mistral patch first in the Edge replay, followed by the Edge integration chain.
3. Maintain the dedicated Mistral performance page and evidence tables, with truthful caveats about output drift and non-isolated measurements.
4. Keep the Nano boot script configured with the selected performance profile enabled.
5. Reapply/replay patches as needed and verify that the Edge integration works, while respecting the rule above about tests and performance checks.
6. Do not push, publish, or rewrite a remote branch unless the user explicitly asks in that session.

### Safety and scope constraints

- The user explicitly said: “don't touch the edge tree” during the earlier branch construction. Later they explicitly asked to update Edge, preserve improvements, update documentation, run required tests once the server was shut, and review/resume. The current intended scope is this local main checkout on branch `edge` and its documented Mistral/Edge work. Do not touch a different working tree or unrelated user files.
- At handoff, the main checkout has two untracked paths: `init.d/` and `tp-patches/archive/20261220/`. Preserve them exactly. Do not clean, reset, stash, overwrite, or stage them unless the user directs it. `init.d/` includes the user's local launcher and shared script; inspect before editing.
- Many other worktrees exist. Do not prune or remove them. The temporary benchmark worktrees for the historical Edge comparison were already removed; the benchmark logs remain under `/tmp`.
- Make a fresh `git status --short`, branch and HEAD check before modifications. Preserve work since the recorded hash. No force-push, destructive cleanup, or replacement of existing histories.
- Avoid generic unsupported speed claims. Report exactly which workload, build, metric, output mode, and caveat support each statement.
- Don't claim mathematical identity for Q8 or floating-point regrouping. A tiny logit change can change a token and continuation. Separate fixture/kernel parity, logit tolerance, and response-text matching.
- The packed independent-session Mistral prefill correctness issue remains unresolved. Do not call it fixed based on cold prompts, synthetic tests, or a setting that only reduced errors.

### Repository snapshot at this handoff

- Checkout: `/Volumes/Repositories/ds4_vanilla`
- Branch: `edge`
- HEAD: `80b4dc31e8e26616d1c69d99b24884154bedcc66` — “Compare the historical Edge backup and current Nano builds with matched serving settings”
- Immediately prior relevant commits:
  - `1adc4fed` — package Edge Nano guide and record matched performance/output checks
  - `b1088eaa` — document Nano launch settings and measured output differences
  - `6939364f` — aggregate Mistral branch commit; branch `mistral+edge`
  - `b51923e3` — `mistral+main` HEAD in its worktree at last check
- `mistral+edge` and `mistral+main` have dedicated existing worktrees under `/private/tmp/ds4-mistral-first` and `/private/tmp/ds4-mistral-main`. Do not assume they remain unchanged; inspect before any work.
- Historical Edge backup ref: `backup/edge-before-update-20261223` at `0393095a`.
- The latest validation prose calls the current measured code `1adc4fed`; the present `edge` HEAD `80b4dc31` adds the comparison artifact and audit. Keep these distinct when reporting source identities.
- A prior user-visible result: in the fresh matched backup/current comparison, current Edge was faster on average (172.53 versus 157.95 active target-generation tokens/s, +9.23%). The order-specific lead ranged from 16.8% to 2.4%, so the evidence is directionally favorable but only two runs per build and has substantial variance. Both builds were slower than an earlier 205.57 t/s record on this machine/day. Don't imply a regression versus backup; don't claim the old 205.57 rate reproduced.

### Key files to read first

Read these before proposing or making further edits:

- `tp-patches/README.md` — patch order, aggregate Mistral patch, replay and branch relationships.
- `tp-patches/ACTIVE_PR_AUDIT.md` — canonical improvement ledger, upstream PR ownership, retained/rejected experiments, latest status and evidence.
- `tp-patches/MISTRAL_PERFORMANCE_PLAN.md` — research plan and work queue. Check for stale “next action” statements before continuing.
- `tp-patches/MISTRAL_PR.md`, `tp-patches/MISTRAL_REVIEW.md`, `tp-patches/MISTRAL_VALIDATION.md`, `tp-patches/MISTRAL_UPSTREAM.md` — upstream submission context and known limitations.
- `docs/MISTRAL5.md` and `docs/MISTRAL5_PERFORMANCE.md` — user-facing Nano and dedicated performance documentation.
- `tp-patches/validation-20261223/README.md` plus its CSVs — exact evidence for correctness probes and benchmark runs.
- `init.d/mistral5-nano.sh` and `init.d/_common.sh` — launch settings, only after checking their current status and provenance.
- `/tmp/ds4-bench-logs/edge-backup.va95wF/STATUS.md` and logs if still present — supplemental raw comparison details. This is transient and may disappear; the committed repo CSV/report are the durable record.

### Patch/history model

- Branch `mistral+main` is the bare Mistral-vs-upstream-main branch. The upstream PR should contain only our Mistral changes against main. Earlier published history was found to include unrelated PR material; this was cleaned locally and a replacement history was authorized/pushed in the past. Do not rebuild or push it unless needed and explicitly directed.
- Branch `mistral+edge` carries the aggregate Mistral patch and then Edge-specific integration changes. The goal was to make the aggregate patch replay first, then follow with Edge patches, preserving individual improvement commits.
- The current checked-out `edge` branch is already beyond the baseline integration and includes docs and validation commits. Do not casually reset it to `mistral+edge` or replay patches over existing state. First compare branch graphs and consult `tp-patches/README.md`/the audit.
- Earlier local branch history described a 48-commit aggregate Mistral source patch. Re-check current counts/hashes because later branch updates may alter them.
- Upstream dependencies include named Antirez PRs in the audit/recipe. Describe them as dependencies where necessary, without pretending that all originated as local Mistral changes.

### Benchmark/correctness facts to preserve

#### Packed prefill correctness

- Real Nano packed independent-session tests on the bare Mistral candidate and Edge failed the same four positions in each mode. Worst standard error was 3.2099 and worst quality error was 2.79939; no argmax assertion failed at those points.
- Turning off `DS4_M5_BATCH_DSA_PROJECTIONS` alone left all four standard errors unchanged.
- Turning off both `DS4_M5_BATCH_GROUPED_MOE` and `DS4_M5_Q8_PADDED_MPP` fixed the recorded cold prompts to around 1e-6, but a short continuation still had a 0.6737 error; cancellation history also produced a 0.961042 standard error. This is not a fix.
- `DS4_M5_PREFILL_BATCH_MODE=serial` routes eligible Edge native prompt groups through ordinary one-at-a-time sync. It matched scalar reference exactly at positions 17, 29, 20, and 48. After cancellation, standard errors were 0.000238 and 0.000299 (under 0.002); quality errors were 0.0000937 and 0.0001335, with the latter above the 0.0001 threshold. This reduces the large drift but does not prove parity across all histories.
- The bare Mistral server does not call Edge's `ds4_sessions_prefill_mistral_batch` API, so this mode is an Edge-only mitigation. It is a policy/environment knob, not evidence the packed implementation is mathematically equivalent.
- Current launch profile chooses `packed` to enable performance. Explain the measured limitation plainly and report the serial option for users prioritizing the tested scalar-like behavior.

#### Current profile numbers

- The documented full Nano profile had four runs averaging 180.59 active TG t/s, 151.02 output t/s, 13.42 s E2E/user, 12.25 s TTFT, and 924.52 average output tokens from a 1,024-token maximum. It had 48 successful requests and 14 EOS finishes. Response lengths vary, so output t/s is not simply the active decode rate.
- Profile: M5 Max 128 GiB, Nano Q8_0-MXFP4 model, PP4/TG12, configured context 262,144, 1,000 input tokens, max 1,024 output tokens, 12 streaming requests, seed 42, adaptive MTP, new cache each run, native prefill with 4,096 cap and initial burst, packed batching, full KV allocation (`DS4_M5_PROGRESSIVE_KV=0`), sparse-up and MTP history lookup enabled. Default sampling: temperature=1, top_p=1, top_k=0, min_p=0.05. MTP lookup is greedy-workload dependent; it was configured but inactive in sampled AIPerf requests.
- Existing tables correctly explain that changes in output length, acceptance, scheduling width and machine state limit direct comparisons. Preserve and update rather than simplifying these caveats away.

#### Backup versus current Edge, 23 Dec 2026

- Durable report: `tp-patches/validation-20261223/README.md`, heading “Backup versus current Edge”. CSV: `tp-patches/validation-20261223/edge-backup.csv`.
- Builds: historical `backup/edge-before-update-20261223` (`0393095a`) versus Edge code `1adc4fed`; separate clean builds; order backup, current, current, backup.
- Same model, freshly cached requests, seed 42, 12 concurrent streaming requests, 1K input/1,024 max output, context 262,144, PP4/TG12, MTP timing, packed prefill, default sampling, sparse-up and lookup off, progressive KV on to match backup's 8,192-row initial allocation. All 48 completed without errors.
- Rows (active PP / active TG / output t/s / TTFT / draft acceptance):
  - Backup: 782.25 / 149.71 / 123.83 / 14.99s / 66.23%
  - Current: 859.99 / 174.86 / 142.87 / 13.62s / 66.26%
  - Current: 1040.68 / 170.20 / 144.90 / 11.20s / 66.16%
  - Backup: 922.01 / 166.19 / 139.24 / 12.69s / 65.68%
- Means: backup active PP 852.13, active TG 157.95, output 131.535, TTFT 13.836s; current active PP 950.335, active TG 172.53 (+9.23%), output 143.885 (+9.39%), TTFT 12.412s (10.3% lower). Small sample; one order's TG lead +16.8%, reverse-order lead +2.4%; meaningful variance and different completion lengths limit causal precision.
- Neither binary reproduced earlier 205.57 active t/s (that earlier figure was two candidate runs: 206.35 and 204.79). Same-day machine/load variation likely matters; exact cause wasn't identified.
- Greedy response check: one 12-worker Go edit workload per build, MTP on and timing disabled, both emitted 276 completion tokens; backup 74.87 and current 73.63 server output t/s; all 12 matched answer, reasoning, finish and token counts. This short one-workload response match is not general text/logit parity.
- Current Edge is therefore “very fast” relative to the historical Edge backup in the direct comparison, with caveats above. Avoid understating that result or turning it into a general performance promise.

#### Test and runtime state

- The user authorized the required test run after stating the server was shut. `make -j4 test-mistral5` passed at the tested head; optional calibration fitting skipped because NumPy was unavailable. `bash -n init.d/mistral5-nano.sh` and `git diff --check` passed at that point.
- Server for backup/current benchmark was stopped, detached comparison worktrees removed. Don't assume the user server is currently stopped on a later date; check before any new benchmark, and obey the authorization condition at the top.
- No tests or performance checks should be added/run just to make a routine docs edit. The user said “do not run tests atm” and later explicitly authorized tests when the server was shut. Later authorization applied to that validation; for a new testing campaign, follow their latest instruction in the new session.

### How to proceed in the new session

1. Start by telling the user you are resuming from this handoff. Verify `pwd`, `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, branch refs and relevant patch files. Preserve the two untracked paths noted above. If any recorded hash or tree state has changed, establish the present state before acting.
2. Read the key docs and compare their status/next-action claims. Identify stale or inconsistent statements, especially current source hashes (`1adc4fed` comparison build versus `80b4dc31` evidence commit), test state, branch/push state, packed correctness, and the earlier 205.57 rate.
3. Continue the concrete outstanding Edge documentation/replay/workability tasks from the actual current files. Prefer completing safe, local, reviewable edits and commits over asking the user what to do. Preserve one clean commit per improvement/history entry. Keep changes scoped; do not edit the upstream PR or push unless asked.
4. Treat the full performance page and audit/validation report as a set: when changing a conclusion or adding a result, update all linked context so truth tables, limitations, source hashes and commands remain consistent. Make the performance profile explain each environment variable and the interaction between combinations. Keep known packed-prefill drift visible and state what serial mode actually guarantees.
5. Before any bench, confirm no other server is on the target port and GPU is idle enough for a valid comparison. A running Nano at high GPU use invalidates comparisons; never run backup and current concurrently. Use separate clean builds and isolated caches, same model bytes/hash, same seed/sampling/workload/environment, alternating build order, and logs. Do not compare rate alone: capture errors, completion/token counts, active and end-to-end TG, PP, TTFT, acceptance and scheduling width. Keep worktree builds disposable and remove only those created for the benchmark.
6. Do not run all suites by reflex. Run only the checks needed for the concrete task and only when authorized. The prior green synthetic `test-mistral5` result doesn't resolve the real-model packed continuation failure.
7. Inspect the final diff and status. Report changed files, commit(s) if made, exact validation and remaining caveats. Do not claim remote publication unless verified.

### Suggested user-facing summary when resuming

The latest matched test found current Edge faster than the historical Edge backup: 172.53 versus 157.95 active target-generation t/s (+9.2%), with all 48 sampled requests successful. The result varied by run order, both builds were below an older 205.57 t/s result, and a short 12-worker greedy check matched outputs. Packed independent-session prefill still has an unresolved real-Nano continuation discrepancy; serial mode reduces the measured error but the quality threshold narrowly fails after cancellation. The server is not known to be running from the prior task, but check before benchmarking.

---

## End of resume prompt
