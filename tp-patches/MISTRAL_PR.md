# Optimize Mistral 5 Nano inference on Metal

## What

Mistral sessions own a separate Metal graph. Route batched decode through it
and share the target and draft projections across sessions. Keep each
session’s sampler, recurrent state, KV rows and rollback boundary independent.

The Metal changes group routed experts, reuse attention reads and scratch,
and overlap independent projections. They also cover paired SSD prefill,
progressive KV allocation and the vision projector. The server changes
preserve verified turn boundaries and distinguish sampled controls from
literal tool syntax.

## Measurements

**Draft · correctness issue open.** Measured on 23 December 2026 with Apple M5 Max,
128 GiB, macOS 26.7.3, Apple clang 21.0.0 and Metal. Main is `dd23541a`
and the measured candidate is `66eef824`. Both used the same resident
`NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4.gguf` with embedded vision and MTP.
The current source branch also contains `b668c6f7` and `b51923e3`; no
performance check has been run on that later head.

### Single-session measurements

Medians of 6 complete pairs following a 2,048-token warm-up, alternating
main-first and candidate-first. PP times only the next **2,048 input tokens**
ending at each context. TG measures 128 greedy output tokens. First decode
time excludes prompt processing and HTTP latency. Percent changes use the
two medians. The raw CSVs label main A and candidate B.

| Context | PP main → candidate (tokens/s) | PP change | TG main → candidate (tokens/s) | TG change | First decode main → candidate (ms) |
|---:|---:|---:|---:|---:|---:|
| 2,048 | 766.00 → 1006.19 | +31.4% | 50.53 → 55.31 | +9.5% | 24.31 → 21.69 |
| 4,096 | 674.41 → 850.91 | +26.2% | 51.36 → 53.05 | +3.3% | 21.04 → 19.86 |
| 8,192 | 641.42 → 854.48 | +33.2% | 50.97 → 50.74 | -0.5% | 20.89 → 31.45 |
| 16,384 | 622.71 → 837.82 | +34.5% | 49.89 → 53.24 | +6.7% | 21.52 → 43.13 |
| 32,768 | 593.62 → 809.76 | +36.4% | 47.51 → 51.45 | +8.3% | 23.01 → 55.58 |
| 65,536 | 580.83 → 797.55 | +37.3% | 43.76 → 51.95 | +18.7% | 27.02 → 89.05 |

The last row adds tokens 63,489 through 65,536 to an existing prefix.
At 65,536 the first decode was slower in all six pairs (+49.62 to
+66.70 ms). Separate four-token probes on the candidate measured 21.12,
78.52 and 18.22 ms at 65,535, 65,536 and 65,537 respectively. Changing
only `m5_initial_kv_rows` to allocate the full context reduced the
65,536 probe to 22.30 ms and the 8,192 probe from 32.73 to 21.32 ms.
This implicates KV growth when the next decode crosses capacity.
The control used one run per size with --ctx-alloc 65665 and equal
--ctx-start and --ctx-max. It trades higher initial allocation for
lower boundary latency and is excluded from the paired measurements.
These are separate measurements from server time to first token.
Follow-up commit `b668c6f7` makes full-context allocation the default and
keeps progressive allocation behind `DS4_M5_PROGRESSIVE_KV=1`. The table
predates that policy change, and no paired speed comparison has been run
for it.

<details>
<summary>Individual runs at 65,536 tokens and reproduction commands</summary>

| Run | Order | Last 2,048 input tokens/s (A → B) | Output tokens/s (A → B) | First decode ms (A → B) |
|---:|---|---:|---:|---:|
| 1 | AB | 522.66 → 705.27 | 42.13 → 50.25 | 28.40 → 95.10 |
| 2 | BA | 520.52 → 765.13 | 38.55 → 45.84 | 30.09 → 92.89 |
| 3 | AB | 562.98 → 793.99 | 44.11 → 51.95 | 26.56 → 83.45 |
| 4 | BA | 598.67 → 801.10 | 43.41 → 52.22 | 27.48 → 88.33 |
| 5 | AB | 602.84 → 816.70 | 44.32 → 52.48 | 26.38 → 76.00 |
| 6 | BA | 673.99 → 810.26 | 49.07 → 51.95 | 23.07 → 89.77 |

The original combined sweep failed on main while saving the first snapshot
at 2,048 tokens. Both revisions therefore use prefix replay for generation.
The prefill-only sweep advances continuously. Replay is outside the timed
generation window.

```sh
make clean && make -j8 && make -j8 ds4-bench ds4-server ds4_test
export DS4_BENCH_DISABLE_SNAPSHOT=1
./ds4-bench --metal -m "$MODEL" --prompt-file speed-bench/promessi_sposi.txt \
  --ctx-start 2048 --ctx-max 65536 --step-incr 2048 --gen-tokens 0 --csv pp.csv
./ds4-bench --metal -m "$MODEL" --prompt-file speed-bench/promessi_sposi.txt \
  --ctx-start 2048 --ctx-max 65536 --step-mul 2 --gen-tokens 128 --csv tg.csv
```

</details>

### Vision

The same standalone encoding harness measured six timed encodes per image
after one warm-up. Median times in ms for the 1,000 × 800 fixtures were
14,450.8 → 5,439.4 for text.png and 14,176.5 → 5,292.3 for spatial.png.
Embeddings were finite and repeatable within each revision. Hashes differed
between revisions. The candidate changes image preprocessing.

### Streaming server

One batch per configuration, with one request per slot, a fresh disk cache
and an 8,192-token context. AIPerf 0.13.0 used streaming chat, the builtin
tokenizer, coding prompts and seed 42. The lengths below are requested.
Throughput divides actual server completion tokens by client benchmark
duration, including prompt time. TTFT is the client mean. Each cell gives
main → candidate. Completion counts exclude server errors, including
partial responses counted as valid by the client.

| Input / output | MTP requested | Slots | Completed | Aggregate output tokens/s | TTFT ms | Candidate accepted / cycles |
|---|---|---:|---|---|---|---|
| 1000 / 1024 | no | 1 | 1/1 → 1/1 | 49.09 → 51.3 | 1498.90 → 1197.15 | — |
| 1000 / 1024 | no | 6 | 0/6 → 6/6 | — → 103.43 | — → 6798.93 | — |
| 1000 / 1024 | no | 12 | 0/12 → 12/12 | — → 117.83 | — → 22655.02 | — |
| 1000 / 1024 | yes | 1 | 1/1 → 1/1 | 50.05 → 64.28 | 1479.50 → 1178.10 | 441/582 |
| 1000 / 1024 | yes | 6 | 0/6 → 6/6 | — → 97.73 | — → 10521.39 | 206/302 |
| 1000 / 1024 | yes | 12 | 0/12 → 12/12 | — → 124.68 | — → 20704.26 | 1032/1562 |
| 4096 / 1 | no | 1 | 1/1 → 1/1 | — | 5409.30 → 4317.90 | — |
| 4096 / 1 | no | 6 | 6/6 → 6/6 | — | 27699.97 → 21905.07 | — |
| 4096 / 1 | no | 12 | 12/12 → 12/12 | — | 56813.38 → 51037.42 | — |

Main disabled MTP under native batching even when requested. Multi-slot
generation on main logged `metal batched decode failed`. These rows cannot
establish a speed ratio. Some requests stopped before the output limit.
One batch per setting is insufficient for tail latency estimates.

```sh
# Set N to 1, 6 or 12. Add --mtp --mtp-timing for speculative runs.
./ds4-server --host 127.0.0.1 --port 18451 --chdir "$PWD" -m "$MODEL" -c 8192 -t 16 \
  --batched-session "$N" --warm-weights --kv-disk-dir "$(mktemp -d)" --kv-disk-space-mb 2048 --kv-cache-cold-max-tokens 100000
aiperf profile --model mistral-5-nano --tokenizer builtin --url http://127.0.0.1:18451 \
  --endpoint-type chat --streaming --concurrency "$N" --request-count "$N" \
  --isl 1000 --isl-stddev 0 --osl 1024 --osl-stddev 0 --prompt-corpus coding \
  --random-seed 42 --extra-inputs seed:42 --request-timeout-seconds 300
```

## Correctness

**Packed-path failure on real Nano remains open.** The packed prefill check
fails in both standard and quality modes. The first two prompts have 17 and
29 tokens.
Maximum absolute logit differences from scalar sync were 2.36333 and
2.74222 in standard mode (limit 0.002), and 1.31263 and 2.70268 in quality
mode (limit 0.0001). The largest observed errors including continuation were
3.2099 and 2.79939 respectively. Setting both DS4_M5_BATCH_GROUPED_MOE=0 and
DS4_M5_Q8_PADDED_MPP=0 reduced the initial
differences below 0.000003 but continuation still failed. The standard
server does not automatically schedule packed prompt bursts.

Current head `b51923e3` adds `DS4_M5_PREFILL_BATCH_MODE=serial|packed` for
the independent-session prefill API. In real-Nano serial runs, the cold and
ordinary continuation checks at positions 17, 29, 20 and 48 matched exactly.
After cancellation, standard mode stayed within its 0.002 limit (0.000238
at position 22 and 0.000299 at 51). Quality mode passed position 22 at
0.0000937 but exceeded its 0.0001 limit at position 51 with 0.0001335.
Serial mode therefore removes the large mixed-width error and leaves a
smaller cancellation-history issue in quality mode. It is not a bitwise
parity guarantee. `make -j4 test-mistral5` passed on current head with the
synthetic packed and serial cases. No speed benchmark was run for this mode.

```sh
./ds4_test --mistral5-native-prefill "$MODEL"
./ds4_test --mistral5-native-prefill-quality "$MODEL"
```

- The original 46 review commits were built independently. Both historical
  revisions built with `make cpu`. Current head has 48 Mistral commits.
- Both passed `make test-mistral5` (43 main, 52 candidate checks),
  `./ds4_test --server`, `./ds4_test --metal-kernels`, `make test-session-state`,
  `make test-mxfp4-metal`, `make test-glm53-kda` and `./tests/test_sampling`.
  Synthetic Mistral coverage includes MTP, rollback and session state.
- Candidate passed `make test-mistral5-vision-metal`, real embedding
  comparisons (worst relative L2 0.000188), scalar checkpoints, cancellation,
  tool continuation, literal controls and no-think checks.
- Interrupted prefill restored 2,048 tokens on the candidate and zero on
  main. The original cross-revision restart comparison failed because the
  cold responses differed. Using each revision’s own cold reference, both
  reproduced content, finish reason and token counts.
- `make test` failed on both revisions for the same two DeepSeek
  long_story_4096 assertions. Both had top-5 overlap 3/5 and maximum
  top-20 difference 9.45367. The available Flash Vision Exp model differs
  from the July 0731 golden fixture. The remaining executable checks were
  run separately. Hardware-dependent skips remain.

## Scope

The target is Mistral 5 Nano on Apple Metal. The packed prefill entry point
is available to callers. Server scheduling of simultaneous prompt bursts
is outside this change. The Mistral vision path uses a dedicated F32 tile
specialization for BF16 weights. Other models retain their existing kernel
and scratch size. CUDA declarations and
implementations change together. CUDA and ROCm are untested.

## Credits

This integrates and adapts work from the following open PRs.

- [mvid](https://github.com/mvid) — #1438, #1444, #1453, #1454, #1468, #1466, #1447, #1457, #1443, #1470, #1430, #1464, #1477, #1439, #1456, #1429, #1452, #1431
- [MineraleYT](https://github.com/MineraleYT) — #1435, #1426
- [cropduster](https://github.com/cropduster) — #1475
- [GiorgioOppo](https://github.com/GiorgioOppo) — #1465
- [francosax](https://github.com/francosax) — #1463
- [a-ratz](https://github.com/a-ratz) — #1440, #1434, #1446, #1437
- [MarcoPorcellato](https://github.com/MarcoPorcellato) — #1472

The SSD pairing changes use #1457 at `96566febaa4e`. The later workspace
lifetime change is outside this revision. #1465, #1429 and #1431 are
partial adaptations.
