<p align="center">
  <img src="panda-modding-logo.png" alt="PANDA!" width="400">
</p>

# Experimental build recipe

See [AGENTS.md](AGENTS.md) for PR-status, review-document, and patch-maintenance
rules.

This directory rebuilds the Edge code tree from upstream `main`. The audited
base is `68112aaa` (see the full SHA in `series.json`), fetched on
12 December 2026. The 24 steps carry the remaining Edge changes, including the
updated PR #1328, disk cache work from #1322, #1323 and #1343, the adapted
model-free gate from #1312, native embeddings, the vision batch client, and
the server schedulers and dashboard. See [the rebase review](ACTIVE_PR_AUDIT.md#9-december-2026-edge-update)
for the disposition of each patch. The embedding
step includes token-mean vectors (served as a JSON array of floats by
default, or as base64-encoded little-endian float32 bytes for
`encoding_format: "base64"`, the form the official OpenAI SDK requests),
concurrent embedding jobs, a default 8192-token per-input cap configurable with
`DS4_EMBEDDING_INPUT_CAP` (also bounded by server context), and
model IDs based on the full GGUF file hash, computed in the background after the HTTP listener starts, and per-second aggregate embedding throughput logs. The 9 November recipe is in
`archive/20261109/`; the older eighteen-step recipe is in `archive/20261031/`.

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
The final tree pin also includes recipe-only patches 0023 and 0024. The
checked-in Edge server includes steps through 0022.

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
