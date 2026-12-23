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

## Serial-policy follow-up

The local Mistral branch was extended after the measurements above with
`b668c6f7` and `b51923e3`. The aggregate patch now has 48 reviewable source
commits. No speed or performance check was run for these commits.

`DS4_M5_PREFILL_BATCH_MODE=serial` runs each member through ordinary
single-session sync. It only affects `ds4_sessions_prefill_mistral_batch`;
the bare Mistral server does not call that API. Edge calls it for eligible
native prompt groups. On real Nano, serial mode matched
the scalar reference exactly at positions 17, 29, 20 and 48. After the
cancellation sequence, standard errors were 0.000238 at position 22 and
0.000299 at 51, below the 0.002 limit. Quality mode was 0.0000937 at 22 and
0.0001335 at 51, so it exceeded the 0.0001 limit at the final check. This
reduces the large mixed-width continuation error while leaving a smaller
quality-mode cancellation-history discrepancy.

`make -j4 test-mistral5` passed on Mistral head `b51923e3`. It exercises packed
and serial behavior with synthetic Mistral 5 fixtures. Real Nano serial checks
used the model and the two native-prefill test options. No response-text
divergence has been established from these logit checks.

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

## Edge launcher measurements

[Sampled coding runs](edge-profile.csv) report client rates and server usage
separately. The first two rows reproduce the earlier Edge records from disk.
The remaining rows used the rebuilt `6939364f` binary. Each contains 12
requests with a new cache. The timing-enabled row is separate from the four
initial runs and the two blocks in run order 0–7. See the
[performance guide](../../docs/MISTRAL5_PERFORMANCE.md) for commands.

[Greedy comparisons](edge-greedy.csv) used the local Nano launcher with
the listed overrides. Matches are counts out of 12 by worker against
`ref`. The digest is SHA-256 of a JSON list in worker order. Each item
contains answer, reasoning, finish, prompt tokens and completion tokens.
Serialization used Python `json.dumps` with `separators=(',', ':')` and
UTF-8 encoding. Timing, scheduling order and labels are excluded.

## Backup versus current Edge

The [direct comparison](edge-backup.csv) uses separate clean builds of
`backup/edge-before-update-20261223` (`0393095a`) and `edge` (`1adc4fed`).
Only two audit files differ between the backup and the earlier benchmark
commit `430329d1`. The earlier 205.57 active t/s came from two runs on
that source. The comparison here uses fresh measurements for both builds.

We built each detached checkout with `make -j4 ds4-server`. Starting
from a clean shell, we ran the following in backup, current, current,
backup order with the same resident Nano model on the M5 Max.

```sh
CONCURRENT=12 BENCH_CONTEXT=262144 BENCH_ISL=1000 BENCH_OSL=1024 \
BENCH_TIMEOUT=1800 BENCH_MODEL="$MODEL" DS4_CONCURRENT_PP=4 \
DS4_M5_NATIVE_PREFILL=1 DS4_M5_NATIVE_PREFILL_INITIAL_BURST=1 \
DS4_M5_NATIVE_PREFILL_BATCH_BUDGET=4096 DS4_M5_PROGRESSIVE_KV=1 \
./tp-patches/bench-mistral.sh "$CHECKOUT" "$LABEL" --prefill-chunk 4096
```

Each run used 12 streaming requests, a new cache, seed 42, packed prefill,
MTP timing and default sampling. Sparse-up and lookup were off. The backup
always starts with 8,192 KV rows on this backend. Setting progressive KV
on the current build matches that behavior. This isolates the revision
comparison from the full allocation used by the local launcher. The
acceptance column divides total accepted drafts by total MTP cycles.

| Order | Build | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) | Draft acceptance |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Backup | 782.25 | 149.71 | 123.83 | 14.99 | 66.23% |
| 2 | Current | 859.99 | 174.86 | 142.87 | 13.62 | 66.26% |
| 3 | Current | 1040.68 | 170.20 | 144.90 | 11.20 | 66.16% |
| 4 | Backup | 922.01 | 166.19 | 139.24 | 12.69 | 65.68% |

All 48 requests finished with zero errors. Current Edge averaged 172.53
active TG against 157.95 for the backup. Its lead shrank from 16.8% to
2.4% in reverse order. Mean TTFT fell from 13.84 to 12.41 seconds.
Neither build reproduced the earlier 205.57 t/s. This comparison found
no slowdown attributable to the revision. Two runs per side and variable
completion lengths limit the precision of the speed estimate.

For a check at similar batch widths, we selected the MTP profile windows
reporting 12.00 sessions and 23.62 rows. The two original Edge runs had
median target times of 77.84 and 77.21 ms (three windows each). The fresh
backup runs took 108.78 and 93.49 ms (two windows each). Median acceptance
was 65.6% in both original runs and 65.25% and 66.0% on the fresh backup.
More time went into target verification even on the same source. The
measurements do not identify the cause of that variation.

### Greedy response comparison

With the same allocation and batching settings, we disabled timing and
ran the [12-worker Go edit workload](../../docs/MISTRAL5_PERFORMANCE.md#greedy-code-edits-by-setting)
once per build. Both produced 276 completion tokens. All 12 matched by
worker for answer, reasoning, finish and token counts. Both digests matched
the launcher control in `edge-greedy.csv`. Rates were 74.87 and 73.63
server output tokens/s respectively. The sampled coding batches had
different completion totals. This short greedy check cannot establish
general text or logit parity.
