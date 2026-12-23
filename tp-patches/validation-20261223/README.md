# Nano validation on 23 December 2026

A is upstream dd23541a. B is mistral+main 66eef824. The integration
checkout E is 793937ae. The [draft](../MISTRAL_PR.md) covers A and B.
All changes for the diagnostic builds stayed in disposable files.
Upstream main and PR #1457 still resolved to dd23541a and 64154f09
at the time of validation.

## Measurement files

- See the draft for commands and machine details. Nano model SHA-256
  `e48b54426894d4eb86e13927a19609d6bfef94aacf197681c86a90a049e66d6b`.
- A and B CSV filenames give mode (pp or tg) and pair number. Odd pairs
  ran A first. Even pairs ran B first. Each run used a fresh process.
  [Paired results](paired.csv) give min, median and max across six runs
  per side and across six within-pair changes. Throughput changes use
  100 × (B/A − 1). Positive latency changes mean slower. Zero KV bytes
  with snapshots disabled cannot establish live GPU memory use.
- [Boundary probes](boundary.csv) use the same model, prompt and backend,
  with snapshots disabled, start and max equal to the row's context,
  --ctx-alloc 65665 --step-incr 2048 --gen-tokens 4. One run per point except two stock B runs at 8,192.
  The prealloc diagnostic changes only m5_initial_kv_rows to return ctx.

## Correctness investigations

The real Nano packed tests on B and E failed at the same four positions
in each mode. Worst standard error was 3.2099 and worst quality error
was 2.79939. No argmax assertion failed at those positions. Earlier
failures short-circuit later test cases. This leaves parity unresolved.

On B, setting DS4_M5_BATCH_DSA_PROJECTIONS=0 alone left all four
standard errors unchanged. Setting both DS4_M5_BATCH_GROUPED_MOE=0
and DS4_M5_Q8_PADDED_MPP=0 gave the following maximum absolute errors.
The cold prompts now pass. The short continuation still fails.

| Position | Standard (limit 0.002) | Quality (limit 0.0001) |
|---:|---:|---:|
| 17 | 0.00000191 | 0.00000191 |
| 29 | 0.00000238 | 0.00000238 |
| 20 | 0.6737 | 0.274901 |
| 48 | 0.00000286 | 0.00000238 |
| 22 | 0.961042 | 0.0320761 |
| 51 | 0.00006104 | 0.00004673 |

## Integration-only failures

The E sampling fixture is byte-identical to B. A and B passed. E failed
1,459 assertions. Disabling both NEON blocks inside sample_finite_max
in a separate source copy still gave 1,459 failures. Recompiling the
original E ds4.c test hooks with -fno-finite-math-only after -ffast-math,
keeping the other objects unchanged, passed. This isolates compiler flag
sensitivity. The precise operation responsible remains unresolved.

The E Qwen tool disk key fixture failed to link against three missing
symbols (ds4_engine_is_mistral5, ds4_mistral5_settings and
ds4_session_save_payload). A separate fixture with test stubs passed.
Bypassing this target reproduced both shared DeepSeek golden failures.
The stock E suite remains red.

## Coverage limits

The matching DeepSeek golden model, CUDA and ROCm validation remain
outstanding. No claim is made for SSD throughput, full disk and rename
fault injection, memory impact of the newer #1457 changes, or production
tail latency. Generated responses differed between revisions. Exact
source reconstruction of Edge does not establish inference parity.

## Server data

[Server metrics](server.csv) list each run. The first 15 fields include
AIPerf client metrics. The requests field counts client-valid responses.
The final columns report elapsed seconds, server usage tokens divided
by elapsed seconds, total finishes, finish reasons, MTP state and summed
per-session MTP counters. Client tokenization differs from server usage.
Treat rows with server errors as failed even when client metrics exist.
For example, main with six slots and MTP off returned two partial streams
with content and four empty streams. All six ended in server errors.
The one-token trials do not exercise sustained batched decode.
The candidate can switch to plain decoding adaptively even with MTP enabled.

The server ran on loopback. Docker AIPerf used host.docker.internal:18451.
The harness used --cors in addition
to the flags in the draft, and the following shared environment.
```sh
export DS4_MAX_REQUEST_GATE=$CONCURRENT DS4_MAX_REQUEST_GATE_POLICY=delay
export DS4_CONCURRENT_PP=${DS4_CONCURRENT_PP:-1} DS4_CONCURRENT_TG=$CONCURRENT
export DS4_PP_CHUNK_STEPS=1 DS4_SCHEDULER=polite DS4_SCHDULER_EXCLUSIVE_MS=0
export DS4_QWEN4_PREFILL_CHUNK=8192 DS4_ACTIVE_DECODE_PREFILL_QUANTUM=4096
export DS4_PREFILL_DECODE_GRACE_MS=0 DS4_VISION_KEEP_IMAGES=48 DS4_DISABLE_EMBEDDINGS=1
```
