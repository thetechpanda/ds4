<p align="center">
  <img src="panda-modding-logo.png" alt="PANDA!" width="400">
</p>

# Experimental build recipe

See [AGENTS.md](AGENTS.md) for PR-status, review-document, and patch-maintenance
rules. For ongoing Nano performance work, follow the [Mistral performance execution plan](MISTRAL_PERFORMANCE_PLAN.md).

This directory rebuilds the experimental code tree from upstream `main` at
`18495dcc` (full SHA and tree pins in `series.json`). The 114-step recipe starts with
`0000-mistral.patch`. The first step applies directly to that base with
`git apply --index` and produces the standalone Mistral layer of the rebased recipe; the
remaining Edge steps produce the audited Edge source tree. The historical
`mistral+main` branch is preserved at its original revision. The 48 individual
commits on that branch are recorded under `components` with their review trees.
Historical component file names, hashes and original trees describe the
historical recipe at `0393095a`. The older 126-step records describe the
pre-aggregation recipe; the current step count and tree pins above are
authoritative. References below to steps 0027–0073 use those historical IDs.

The historical `mistral+edge` continues from those review commits with the Edge series through
0026.01. Steps 0000.01–0000.04 add ARM sampling, direct KV writing, MPP scratch
and shared BF16 activation tiles. Step 0026.01 connects the standalone changes
to Edge scheduling, tool handling, checkpoint policy and tests. Edge adds the
serving guide and performance tables in 0026.02, and the matched backup/current
comparison in 0026.03. Steps 0026.04–0026.07 capture Nano cancellation and
packed-prefill work through the bit-exact replay. Step 0026.08 adds opt-in GDP
decode overlap and restores long cached scalar prefill limits at `PP=1`.
Step 0026.09 removes the slower GDP state-overlap experiment; gate
projection overlap remains available.
Steps 0026.13–0026.14 add `DS4_M5_DSA_WIDE_DECODE=1` as an opt-in for
medium-context sparse decode with fewer than 32K keys. The measured
gains at 8K and 17K Nano contexts are recorded in [the audit](ACTIVE_PR_AUDIT.md).
Step 0026.15 adds `DS4_M5_PP_QKV_OVERLAP=1` as an opt-in for
overlapping resident Q8 prompt projections on M5.
Step 0026.18 retains the previous Edge temporary-file ignore rules. Step
0026.19 corrects live dashboard PP/TG measurement and removes the combined
throughput row.
Step 0026.22 imports PR #1281 and corrects the earlier #1059 rendered-key
lookup. A materially deeper disk checkpoint can replace a short resident prefix.
Failed rendered-token validation tries the remaining eligible candidates before
counting a hit. Step 0026.23 imports PR #1410, retaining healthy disk checkpoints
when prompt synchronization is interrupted. The model-free cache and server
fixtures cover these paths; matched Mistral cache measurements are pending.
Steps 0026.24–0026.27 add checkpoint age weighting, Mistral fixed payload accounting, cold anchor priority and stale EVICT pruning. The 111-step checkpoint candidate passed replay, model-free server checks, and a two-request Mistral cache smoke check. Steps 0026.28 and 0026.29 add PR #1534 page extraction and PR #1522 JSON parsing. Step 0026.30 adds opt-in Mistral live prefill checkpoints from PR #1499.
The packaging commits maintain this directory.
See the [upstream submission plan](MISTRAL_UPSTREAM.md).

**2026-12-27 — trellis expert staging fix folded into owning component.**
The 64-row Mistral expert kernel (`m5_expert_tile_r`) staged weights with an
unguarded `qwen4_mm_stage8` call that cannot decode TQ2/TQ2_5 calibrated 2-bit
blocks (marker: block scale d < 0), producing NaN on the `m5_f32_trellis`
parity case. The fix replaces the call with the trellis-aware `m5_stage8`
under `#ifdef DS4_TRELLIS_H`, mirroring the legacy kernel's pattern. Folded
into `0033-pr1435-mistral-prefill-kernels.patch` (step 0000 component) per the
rebase checklist. 21 patches regenerated, 78 retained. No speed,
large-inference, CUDA, or distributed claims. The superseded pre-fix candidate
packaging (commit 5ba66000) is archived in-tree at `archive/20261227/` and
preserved at backup ref `backup/edge-3386db40-pre-trellis-fix`.

The original integration bundle was reconstructed
from historical sources and projected onto the net diff against upstream;
upstream lines that are unchanged in the final tree are never temporarily
removed and restored by the extraction. Shared source provenance is recorded
per step. Step 0001 contains the remaining upstream integration adjustments.
Step 0005 is absorbed by the base. Step 0025 retains Edge documentation and
step 0026 restores upstream V4.1 Metal candidate scoring. Step 0027 fixes
Mistral 5 graph dispatch during batched decode. Step 0028 enables Mistral's
existing per-session MTP verifier in batched server mode, carrying each
request's sampling parameters and RNG through the decode worker. Step 0029
batches resident Metal Mistral target decode and speculative verification
rows across sessions, sharing dense and expert projections while retaining
independent attention KV and recurrent histories. Draft prediction and
acceptance remain per session. Set `DS4_M5_SESSION_BATCH=0` to compare against
the sequential evaluator, or `DS4_M5_SESSION_BATCH_LOG=1` to report native
batch widths. The repeated-edit history-draft benchmark uses
`BENCH_DRIVER=history` with `BENCH_HISTORY_MODE=repeat` or `staggered`; set
`DS4_M5_MTP_LOOKUP` before starting the server for each run. The runner saves
`history.json` in its run directory. Point `BENCH_HISTORY_REFERENCE` at the
baseline result on a candidate run to check exact response text and report the
aggregate completion-token throughput ratio. Step 0008 includes
`DS4_DISABLE_EMBEDDINGS=1` to disable the
text embedding endpoint and skip the full-model hash. The rebuilt source tree
matches the audited Edge source tree.

`BENCH_DRIVER=restart` runs the existing continuation driver to create a
64K checkpoint, stops and relaunches the server against the same isolated
cache directory, then replays the saved request. It checks the prompt and
request hashes, exact response and usage, dashboard KV hit/bytes-read deltas,
and the server's reported disk-load time. Its `checkpoint.json` and
`restore.json` remain in the benchmark run directory for review. Set
`BENCH_RESTART_TARGETS=128000`, `BENCH_RESTART_COLD_MAX_TOKENS` to at least
128K, and a context above 128K for a larger reusable checkpoint.
Set `BENCH_RESTART_INCLUDE_LIVE=1` to save the checkpoint artifact first,
measure the continuation driver's one-turn cached-generation follow-up on the
original server, then restart and replay the saved checkpoint request. The
follow-up is logged in `checkpoint-create.jsonl`; it does not replace the
checkpoint artifact or alter the later canonical response and usage comparison.
Near 240K, replay may load the longest available continued checkpoint that is
a byte-prefix of the saved request instead of an exact-length checkpoint. The
restore record reports the actual restored token count, cache file, and disk
load time; the remaining prompt suffix is prefetched before response comparison.
`BENCH_KEEP_CACHE=1` retains a run's cache. Later code comparisons
can set `BENCH_RESTART_REPLAY_ONLY=1`, `BENCH_RESTART_CACHE_DIR` to that
benchmark-owned cache, and `BENCH_RESTART_CHECKPOINT` to its artifact; this
starts one fresh server and replays without rebuilding the long prefix. The
runner refuses an existing cache without its benchmark ownership marker.

Steps 0043–0051 integrate the nine pending Mistral optimization PRs, including
optional sparse expert maps (`DS4_M5_SPARSE_UP=1`), SSD paired chunks
(`DS4_M5_SSD_PAIR=1`), typed FP16 Metal attention/index cache, and progressive
8,192-row initial KV allocation bounded by the requested context when
`DS4_M5_PROGRESSIVE_KV=1`. The default reserves the full context. `--quality`
retains FP32 resident caches and disk snapshots keep the M5S1 format. #1465
retains its progressive allocation feature and tests; competing M1/M5 Ultra
kernels are deferred in the PR scope and audit ledger.

Step 0052 enables direct MXFP4 SIMD fragments for resident M5 Nano grouped
prefill at actual 768/4096 expert dimensions. Set
`DS4_M5_PP_EXPERT_MXFP4_DIRECT=0` to compare against the staged-weight kernel.
`DS4_M5_PP_EXPERT_ROUTE_WIDTHS=0` disables the 24- and 48-route specializations.
`DS4_M5_PP_EXPERT_TILES` overrides resident prefill tile partitions for
controlled experiments. Small native generation batches retain their prior
kernels.

Step 0053 retains the already verified closing Mistral EOS in live KV when it is the only unreported speculative token, avoiding a full recurrent prefix replay. Other stop boundaries retain normal rewind.

Steps 0055–0056 accelerate Mistral snapshot conversion and write the cache payload once. `DS4_KV_SNAPSHOT_NEON=0` and `DS4_KV_SNAPSHOT_DIRECT=0` provide scalar/staged controls. M5S1 disk compatibility is preserved.

Step 0058 adds bounded native Mistral prefill packing for initial polite bursts before any current generation takes a decode turn. To use the measured Nano settings, set `DS4_M5_NATIVE_PREFILL=1`, `DS4_M5_NATIVE_PREFILL_INITIAL_BURST=1`, `DS4_M5_NATIVE_PREFILL_BATCH_BUDGET=4096`, `DS4_CONCURRENT_PP=4` and `--prefill-chunk 4096`. The native feature is disabled when its flag is unset or 0; long scalar turns retain a 2048 row cap.

The Edge scheduler calls `ds4_sessions_prefill_mistral_batch` for eligible
native prompt groups. `DS4_M5_PREFILL_BATCH_MODE=packed` uses the default
packed execution. `serial` keeps group scheduling but syncs each session
separately to avoid packed-width kernel differences. Cancellation histories
can still leave small differences. See the [Nano performance and output
comparisons](../docs/MISTRAL5_PERFORMANCE.md).

Steps 0059–0062 import the upstream Mistral vision improvements and BF16 activation precision fix. Actual embedded Nano image encoding is accelerated by Metal projection and grouped vision attention, with F32 activation staging to prevent overflow in later vision layers.

Step 0064 enables independent Q8 padded projections to overlap for native M5 batches of 12–31 rows. `DS4_M5_BATCH_QKV_OVERLAP=0` selects the prior sequential projection path.

Step 0065 preserves the EOS-inclusive Mistral live frontier for visible-only tool responses when clients omit reasoning. It uses the existing 0053 stop-boundary handling and the PR #1477 visible key adaptation.

Step 0067 adapts PR #1456 to native Mistral Metal sessions. `DS4_M5_MTP_LOOKUP=1` enables verified history drafts in greedy repeated-edit workloads; `DS4_M5_MTP_LOOKUP_LOG=1` reports verification and bypass counts. The option is disabled by default due to neutral or slightly slower generic long-context generation.

The unified PR inventory records GitHub state, local integration, historical
source head, observed current head and the corresponding recipe step. Six
historical tracked PRs have no separate local delta. See the dated
[PR audit](ACTIVE_PR_AUDIT.md) for review decisions. The prior 24-step recipe
is retained in `archive/20261221/`.

The image-only batching helper can be used like this:

```sh
python3 tools/ds4-vision-batch.py -p "Transcribe visible text." images/ -o results.jsonl
```

It batches up to 24 images per request by default, retries missing answers one
image at a time, and resumes completed items from the JSONL output. Pack sizing
uses an estimate; the server's configured image budget controls actual
encoding. Video, per-image budget overrides, and persistent image caching are
not included in this local adaptation.

Patch 0010 adds `DS4_SCHEDULER=exclusive` and `DS4_SCHEDULER=polite`
for batched serving and divides prefill turns among waiting requests.
Exclusive gives decode a 3000 ms grace period by default, configurable with
`DS4_SCHDULER_EXCLUSIVE_MS`. Polite gives prefill priority immediately.
Both let prefill take over at a safe decode boundary.
The patch also adds `DS4_CONCURRENT_TG` and `DS4_CONCURRENT_PP` to limit
decode turns and prompt admission independently. Capped decode rotates in
chunks sized by `DS4_TG_CHUNK_STEPS`.
See [server scheduling](../docs/SERVER.md#multiple-sessions).

Patch 0011 saves image-conditioned KV and checks it before the text snapshot
fallback when a conversation returns. See [disk KV cache](../docs/SERVER.md#disk-kv-cache).

Patch 0012 also prefers a compatible deeper text disk checkpoint over the
in-memory prefix snapshot. See [prefix recovery](../docs/PREFIX-RECOVERY.md).

Patch 0013 gives tool definitions a canonical order so a client can reorder
its tool list and reuse the cached prompt prefix.

Patch 0014 renders system and developer messages in conversation order,
including when they arrive alongside tool results in a live continuation.

Patch 0015 rotates prefill slices across all ready sessions.
`DS4_CONCURRENT_PP` sets how many prompts share the prefill turn budget.

Patch 0016 adds `DS4_PP_CHUNK_STEPS`, defaults both concurrency caps and
chunk sizes to four, and sets the exclusive prefill wait to 1500 ms.

Patch 0017 lets decode use idle gaps in exclusive prefill and identifies
batched requests in queue, progress, and optional batch timing logs.

Patch 0018 serves a performance dashboard at `/dashboard` on the DS4
server port. It charts slot occupancy, requests, and PP/TG throughput, and
shows per-slot PP, TG, and time to first token, including a recent completion
history. Tile and axis values render compact: 1, 10, 100, 10k, 100k, 1.1m,
1.2m. Each request summary records the measured queue-to-finish `duration`,
and `/dashboard/stats` gains the disk KV store's live state when
`--kv-disk-dir` is set: `kv_enabled`, the store path and budget, the in-memory
index snapshot, and cumulative activity counters; with no store configured
only `kv_enabled:false` is emitted and the other keys are absent, not zero.
A model-free stats driver renders the `/dashboard/stats` JSON for the unit
tests.

Patch 0019 carries Edge's tracked rolling-context research notes and local
ignore entries, and makes the vision batch client executable.

Patch 0020 gives Qwen an open tool call up to 24 retries when it samples a
model stop token. Explicit stop sequences and output limits still apply.
The checked-in Edge server includes every recipe step, including 0023 and 0024.

Patch 0021 caps concurrent in-flight generation requests (chat, responses,
completions and messages; `/v1/embeddings` is exempt) with a request
admission gate. `DS4_MAX_REQUEST_GATE=N` is clamped to the resident slot
count, and an invalid value exits 2. `DS4_MAX_REQUEST_GATE_POLICY` sets the
treatment of parked requests: `reject` answers 429 with a `Retry-After`
derived from completed-request durations and an API-aware body; `delay`
sends streaming requests the SSE headers and `:` comment keepalives while
they park, while non-streaming requests wait server-side and show up in the
log and dashboard only; `silent` sends no client-visible bytes until
admitted.

Patch 0022 exposes the request admission gate's live counters on
`/dashboard/stats` while the gate is enabled: `gate_limit`, `gate_in_flight`,
`gate_waiting`, `gate_rejected`, and `gate_max_wait_ms`. With the gate
disabled the keys are absent, not zero.

Patch 0023 makes the server logs report real numbers: decode progress and
batch-summary tokens-per-second are wall-clock and include prefill pauses.
Every `decode batches` line reports the in-window prefill-pause seconds
(`paused_s`), and a decode parked by a prefill phase emits a zero-batch line
for the parked interval at most once per second. Long prefill chunks log
progress lines mid-chunk (at most one per 512 tokens). The prefill-yield and
batch-summary lines are written to stderr only after `model_mu` is released.

Patch 0024 bounds the decode gap during prefill: while decodes are active,
the phase schedulers cap the prefill quantum at
`DS4_ACTIVE_DECODE_PREFILL_QUANTUM` (default 1024, accepted 256-4096), and a
bounded decode grace `DS4_PREFILL_DECODE_GRACE_MS` (default 250, accepted
0-1000; 0 disables it) lets the decode worker run after each prefill chunk,
before the next chunk enters. The grace releases early when every active
decode finishes. With no active decodes the engine's own prefill cap is
preserved.

Run the maintenance check from a checkout containing this directory:

```sh
python3 tp-patches/maintain.py
python3 tp-patches/maintain.py --out /tmp/ds4-experimental
python3 tp-patches/maintain.py --offline --skip-tests
```

The default command fetches `main`, rebuilds in a temporary checkout, and
verifies the checked-in Edge history against each individual recipe step, and
runs the model-free server and Qwen memory checks. `--out` keeps the checkout;
`--offline` uses cached refs; `--skip-tests` checks patch application only.
`build.py` is the lower-level patch applicator. It checks each local patch hash,
all tracked PR heads (including historical sources) and every intermediate and final tree
pin. Remote steps can use a pinned commit or a pinned base-to-head PR range. The builder creates one commit per step on the actual upstream commit. The first step combines the Mistral review commits for distribution. The
maintenance check enforces one source entry per locally integrated PR and a matching
inventory entry. The recipe
directory itself is packaging and is excluded from the rebuilt code tree.

For a newer `main`, run `python3 tp-patches/build.py --base origin/main`,
resolve each affected patch individually, and update the base, patch hashes
and tree pins. Keep patch boundaries and PR provenance. The default build and
maintenance commands require the current upstream main to match the audited
base. Preserve every fix in
[LOCAL_FIXES.md](LOCAL_FIXES.md). A clean patch application alone does not
establish behavior; rerun model and hardware checks relevant to the changed
code. The archived recipe records the original local bundles and PR-sourced
steps, including their audited source commits and tree pins.

See [ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md) for the dated PR inventory and
performance record. Its PR integration labels describe that snapshot, not a
fresh GitHub status check.

For an isolated real Nano image-conditioned disk restore and changed-image invalidation test, run `DS4_DISABLE_EMBEDDINGS=1 python3 tp-patches/bench-mistral-vision-restart.py --repo "$PWD" --ctx 8192 --extra-server-arg=--mtp --extra-server-arg=--batched-session --extra-server-arg=1`. It creates a marked temporary cache, saves requests, traces, server logs and a JSON report, and verifies exact responses after restart.
