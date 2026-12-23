# Mistral 5 performance on Edge

For the full launch command, see [Serving Nano](MISTRAL5.md#serving-nano-with-the-edge-performance-profile).
The measurements below use an Apple M5 Max with 128 GiB and resident Nano
Q8_0/MXFP4 on Metal unless a row states otherwise.

**Read the columns separately.** PP measures prompt processing. Active TG
measures aggregate generation while at least one request is decoding.
Output t/s counts client tokens over the whole batch, including prefill and
waiting. E2E/user averages each request's output rate over its own lifetime.
TTFT measures time to first token, which may include reasoning. Successful
requests can hit the output cap before they deliver a final answer.

## Current Edge measurements

On 23 December 2026 we rebuilt `ds4-server` at `6939364f`. AIPerf 0.13.0
sent 12 concurrent streaming coding requests to 12 resident sessions with
fresh disk caches. Each run requested 1,000 input and up to 1,024 output
tokens per request. The server counted 12,443 rendered prompt tokens in
each batch. We used seed 42 for both client and server, 262,144 configured
context, MTP without timing, PP4/TG12, a 4,096-row cap and native initial
bursts. AIPerf left the sampler at Nano's defaults (`temperature=1`,
`top_p=1`, `top_k=0`, `min_p=0.05`). The history draft shortcut requires
greedy sampling. Setting its flag alone does not engage it here.

### First four runs with the launcher settings

| Run | Active PP | Active TG | Output t/s | E2E/user | Mean TTFT (s) | Server completion tokens | EOS / limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1086.26 | 196.13 | 164.55 | 14.90 | 10.59 | 10,881 | 5 / 7 |
| 2 | 1001.24 | 179.27 | 153.34 | 13.33 | 11.01 | 11,728 | 3 / 9 |
| 3 | 788.93 | 169.90 | 139.48 | 12.38 | 14.42 | 11,297 | 3 / 9 |
| 4 | 884.79 | 177.05 | 146.69 | 13.06 | 12.98 | 11,213 | 3 / 9 |
| Mean | 940.31 | 180.59 | 151.02 | 13.42 | 12.25 | 11,280 | |

All 48 requests completed without server errors. Fourteen ended at EOS,
11 of which exceeded AIPerf's length mismatch threshold. Of the 34 that
hit the cap, 28 were still reasoning. AIPerf's tokenizer counted 924.52
output tokens per request on average. Server counts include the model's
own tokenization. Neither count measures answer quality.

The earlier two Edge runs averaged 205.57 active TG, 173.67 output t/s
and 10.06 s TTFT. This sample was 12.2% slower in active TG and 13.0%
slower in total output rate. The drop also appears during prompt processing,
before any request can stop early. Earlier runs used progressive KV,
disabled sparse-up and lookup, and enabled timing instrumentation. We
excluded two pre-rebuild screens and kept the instrumented run separate.

### Matched runs on the same binary

We repeated the earlier settings (A) and current launcher settings (B)
in A–B–B–A order, then crossed KV allocation and sparse-up in C–D–D–C
order. All eight runs used the same model file, server executable, sampler,
disk cache policy and prefill cap. We fixed MTP timing off. The numbers
below are AIPerf aggregate rates. The rightmost column gives seconds.

| Run | `DS4_M5_PROGRESSIVE_KV` | `DS4_M5_SPARSE_UP` | `DS4_M5_MTP_LOOKUP` | Active PP | Active TG | Output t/s | TTFT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A1 | 1 | 0 | 0 | 1265.81 | 206.25 | 177.26 | 9.18 |
| B1 | 0 | 1 | 1 | 826.91 | 169.49 | 139.40 | 13.47 |
| B2 | 0 | 1 | 1 | 921.29 | 173.77 | 145.15 | 12.49 |
| A2 | 1 | 0 | 0 | 987.31 | 177.49 | 148.64 | 11.83 |
| C1 | 1 | 1 | 1 | 1034.08 | 182.74 | 153.52 | 11.29 |
| D1 | 0 | 0 | 1 | 943.92 | 176.28 | 147.38 | 12.33 |
| D2 | 0 | 0 | 1 | 981.15 | 194.90 | 161.96 | 11.91 |
| C2 | 1 | 1 | 1 | 1146.49 | 190.15 | 161.52 | 10.16 |

The current executable reached the earlier speed on A1. B trailed A by
17.8% in the first pair and 2.1% in reverse. A itself fell 13.9% between
runs. That spread limits how much of the historical gap we can attribute
to settings. The sparse-up map is only used for one or two rows in this
engine. It cannot accelerate a full 12-row grouped expert pass.

With sparse-up enabled, progressive KV averaged 186.45 active TG (C)
versus 171.63 with full allocation (B). These were separate blocks.
In the second block the lead changed hands between C and D, and D rose
10.6% with identical settings. No single switch consistently restores
205.57 t/s. The data support choosing KV allocation based on memory and
boundary latency. All 96 requests completed without errors.
The [run data](../tp-patches/validation-20261223/edge-profile.csv) include
per-user rates, actual completion counts and the separate instrumented run.

**Memory tradeoff.** In B2 and A2, 11 samples each during generation
showed median system-wide GPU memory in use of 95.5 and 68.1 GiB respectively
(Apple AGX `In use system memory`, sampled every four seconds between
250 and 1,000 generated tokens). These include other apps. The progressive
setting starts with 8,192 rows per session and never had to grow during this
short workload. Long conversations can incur a copy when they cross a boundary.

### Historical Edge backup versus current Edge

On 23 December 2026, separate clean builds of the historical backup
`0393095a` and current Edge `1adc4fed` were compared with the same resident
Nano model and matched 12-request settings. Packed prefill, progressive KV
and MTP timing were enabled; sparse-up and lookup were disabled; sampling
used the defaults. In backup/current/current/backup order, the results were:

| Order | Build | Active PP | Active TG | Output t/s | Mean TTFT (s) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Backup | 782.25 | 149.71 | 123.83 | 14.99 |
| 2 | Current | 859.99 | 174.86 | 142.87 | 13.62 |
| 3 | Current | 1040.68 | 170.20 | 144.90 | 11.20 |
| 4 | Backup | 922.01 | 166.19 | 139.24 | 12.69 |

All 48 requests completed without errors. Current Edge averaged 172.53 active
TG t/s versus 157.95 for the backup (+9.23%); the lead was 16.8% in the first
order and 2.4% in reverse. Mean TTFT was 12.41 s versus 13.84 s. Neither
build reproduced the earlier 205.57 active TG record. Two runs per build and
variable completion lengths limit precision, so this is a matched observation,
not a general performance promise. A separate 12-worker greedy check produced
276 completion tokens per build and matched all 12 answers, reasoning, finish
reasons and token counts; it does not establish general text or logit parity.
See the [direct comparison](../tp-patches/validation-20261223/README.md#backup-versus-current-edge)
and [raw CSV](../tp-patches/validation-20261223/edge-backup.csv) for settings,
acceptance and per-run records.

### Greedy code edits by setting

These short tests ran through the local `init.d/mistral5-nano.sh` launcher,
using a fresh server and cache per row. The workload asked 12 workers to
repair a Go addition function with 228 or 260 rendered prompt tokens.
Each used `mistral-5-nano-chat`, temperature 0, seed 42 plus worker ID
and a 96-token limit. The metric is **server completion tokens divided by
batch wall time**, including prompt work. Compare rates within this table.

The controls use the full [launch settings](MISTRAL5.md#serving-nano-with-the-edge-performance-profile).
Every other row changes only the listed settings. Short names have the
`DS4_M5_` prefix except the launcher switch `MISTRAL_MTP`. A match requires
the same answer, reasoning, finish reason and prompt and completion counts
as the first control for that worker.

| Change from launcher defaults, in run order | Output t/s | Mean TTFT (s) | Matches / 12 |
| --- | ---: | ---: | ---: |
| Control 1 | 65.57 | 3.146 | 12 |
| `PROGRESSIVE_KV=1` + `SPARSE_UP=0` + `MTP_LOOKUP=0` | 64.23 | 3.236 | 12 |
| `PREFILL_BATCH_MODE=serial` | 49.32 | 4.599 | 12 |
| `PROGRESSIVE_KV=1` | 73.26 | 2.844 | 12 |
| `MISTRAL_MTP=0` | 64.62 | 3.086 | 12 |
| `NATIVE_PREFILL=0` | 46.72 | 4.922 | 12 |
| Control 2 | 67.93 | 3.161 | 12 |
| `SPARSE_UP=0` | 64.56 | 3.331 | 12 |
| `MTP_LOOKUP=0` | 65.34 | 3.245 | 12 |
| `BATCH_QKV_OVERLAP=0` | 68.57 | 3.004 | 12 |
| `BATCH_DSA_PROJECTIONS=0` | 64.91 | 3.304 | 12 |
| `BATCH_GROUPED_MOE=0` | 31.11 | 7.701 | 12 |
| `Q8_PADDED_MPP=0` | 65.02 | 3.217 | 12 |
| `MTP_BATCH_ADVANCE=0` | 63.54 | 3.252 | 12 |
| `MTP_BATCH_FULL=0` | 62.82 | 3.366 | 12 |
| `MTP_ADAPTIVE=0` | 69.8 | 3.054 | 12 |
| `SESSION_BATCH=0` | 44.41 | 3.512 | 12 |
| `PP_EXPERT_MXFP4_DIRECT=0` | 61.92 | 3.493 | 12 |
| `PP_EXPERT_ROUTE_WIDTHS=0` | 62.53 | 3.417 | 12 |
| `NATIVE_PREFILL_INITIAL_BURST=0` | 55.79 | 3.933 | 12 |
| Control 3 | 65.71 | 3.183 | 12 |

All 252 requests returned the same 23-token repair. Controls averaged
66.40 output t/s. Disabling grouped experts cost the most on this task
(31.11 t/s), followed by disabling session batching (44.41 t/s). Serial
prefill reached 49.32 t/s, about 26% below the controls. These prompts
spend much of their time in prefill, so a decode optimization has less
opportunity to help than on the 1,024-token workload.

The [greedy records](../tp-patches/validation-20261223/edge-greedy.csv)
include hashes and group counts. The references here are Edge responses.
A short greedy match cannot establish parity with main on longer conversations.
The controls illustrate the variation between runs. Small differences in
single rows cannot establish an individual speedup.

To replay a row, start the server with its overrides, a fresh cache and
`DS4_M5_MTP_LOOKUP_LOG=1`, then run the following client against it.

```sh
python3 tp-patches/bench-mistral-history.py --url http://127.0.0.1:8000 \
    --mode staggered --stagger-ms 0 --short-lines 10 --long-lines 12 \
    --short-output 96 --long-output 96 --concurrency 12 --turns 1 \
    --seed 42 --results control.json
```

Save subsequent runs under different names and add `--compare control.json`.

## Historical test basis

The bare-branch comparison used an Apple M5 Max with 128 GiB, Metal, and the
resident Nano `Q8_0/MXFP4` GGUF with MTP. It compared upstream `main`
`dd23541a` with the combined Mistral candidate `66eef824`. The single-session
rows are medians of six complete AB/BA pairs. The server comparison used
AIPerf 0.13.0, coding prompts, seed 42, and one request per slot. The later
bare-branch commits `b668c6f7` and `b51923e3` have no performance comparison
against `main`; their correctness and policy results are listed separately.

The integrated Edge comparison used the same M5 Max and Nano model. The
starting Edge source was `548eb532` (106-step history); the final source tree
was `b984cbc3` at `430329d1` (126 source commits). Both used a 256K context, MTP, and the same
12-request AIPerf workload. The final profile also used PP4, a 4096-row
prefill cap, and bounded native initial-burst packing; the starting profile
used PP1 and a 2048-row cap. These are cumulative source-and-profile
comparisons, not single-switch tests.

## Bare Mistral branch versus upstream main

These rows measure the combined Mistral candidate. PP times only the last
2,048 input tokens at each context length. TG times the next 128 tokens
after prefix replay. Changes compare the two medians. The
[paired CSV](../tp-patches/validation-20261223/paired.csv) also lists the
median of individual percentage changes. For example, 765.13 versus
520.52 t/s was one 65,536-context prefill pair. The six-pair medians at
that depth were 797.55 versus 580.83.

| Context | PP main → Mistral (t/s) | PP change | TG main → Mistral (t/s) | TG change | First decode main → Mistral (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2,048 | 766.00 → 1006.19 | +31.4% | 50.53 → 55.31 | +9.5% | 24.31 → 21.69 |
| 4,096 | 674.41 → 850.91 | +26.2% | 51.36 → 53.05 | +3.3% | 21.04 → 19.86 |
| 8,192 | 641.42 → 854.48 | +33.2% | 50.97 → 50.74 | −0.5% | 20.89 → 31.45 |
| 16,384 | 622.71 → 837.82 | +34.5% | 49.89 → 53.24 | +6.7% | 21.52 → 43.13 |
| 32,768 | 593.62 → 809.76 | +36.4% | 47.51 → 51.45 | +8.3% | 23.01 → 55.58 |
| 65,536 | 580.83 → 797.55 | +37.3% | 43.76 → 51.95 | +18.7% | 27.02 → 89.05 |

At 65,536 tokens, the candidate's first decode was slower in all six pairs.
Boundary probes traced this to progressive KV growth when decode crossed an
allocation boundary. The later `b668c6f7` change made full-context allocation
the default and kept progressive allocation behind
`DS4_M5_PROGRESSIVE_KV=1`. The table above predates that change, and that later
policy was not paired against main. Do not use its 65K first-decode value as
the result for the current default. In a separate
[boundary probe](../tp-patches/validation-20261223/boundary.csv) at 65,536,
preallocating the cache reduced the first decode from 78.52 to 22.30 ms.
That measurement excludes prompt work. Server TTFT includes it.

The bare-branch server tests used an 8,192-token context and counted server
completion tokens over wall time. Main failed multi-session generation.
Its prefill-only tests completed. See [the original server data](../tp-patches/validation-20261223/server.csv)
for counts and client metrics.

| Server workload | Main | Mistral candidate | What can be concluded |
| --- | --- | --- | --- |
| 1 session, 1K input / 1K output, no MTP | 49.09 t/s, 1/1 completed | 51.30 t/s, 1/1 completed | Small one-run increase. |
| 1 session, 1K / 1K, MTP | 50.05 t/s, 1/1 completed | 64.28 t/s, 1/1 completed | Small one-run comparison; MTP ran on both. |
| 6 sessions, 1K / 1K, no MTP | 0/6 completed | 103.43 t/s, 6/6 completed | Main failed; no ratio. |
| 12 sessions, 1K / 1K, no MTP | 0/12 completed | 117.83 t/s, 12/12 completed | Main failed; no ratio. |
| 6 sessions, 1K / 1K, MTP | 0/6 completed | 97.73 t/s, 6/6 completed | Main failed during generation. |
| 12 sessions, 1K / 1K, MTP | 0/12 completed | 124.68 t/s, 12/12 completed | Main failed; no ratio. |
| 1 session, 4096 / 1, no MTP | 5.41 s TTFT | 4.32 s TTFT | One prefill trial per side. |
| 6 sessions, 4096 / 1, no MTP | 27.70 s TTFT | 21.91 s TTFT | All six requests finished on both builds. |
| 12 sessions, 4096 / 1, no MTP | 56.81 s TTFT | 51.04 s TTFT | All twelve requests finished on both builds. |

## Performance truth table: individual features

The comparisons below use the nearest available same-source or controlled
workload reference. A blank or qualified result means the audit did not
establish an isolated speedup.

| Feature / setting | Tested workload and comparison | Performance result | Output and correctness result | Meaning |
| --- | --- | --- | --- | --- |
| Direct MXFP4 prefill fragments, step 0052 | Resident Nano; staged-weight kernel vs direct fragments | 4K PP: 1176.58 → 1282.33 t/s (+9.0%). Seeded 1K/1024: PP 930.82 → 1038.45 (+11.6%), active TG 204.13 → 206.63 (+1.2%), aggregate output 166.65 → 170.95 (+2.6%). | GPU up/down parity passed; server had 0 request errors. Completion lengths varied with adaptive MTP. | Keep enabled for Nano prefill. Largest measured broad PP gain among the isolated retained local kernels. |
| MXFP4 route-width specialization, folded into 0052 | Same kernels with 24/48-route specializations | Synthetic 1K/2K rows improved 21.136 → 18.201 ms and 36.295 → 30.764 ms. Model 4K PP 1138.66 → 1147.33 t/s; 1K PP +0.9% forward and +2.1% reverse. | Synthetic output was bit-identical. Server requests succeeded. | Small additional model gain; retain with direct fragments. |
| Bounded native initial-burst prefill, step 0058 | 12 sessions; native packing before any active generation has decoded | PP 1K/1: 1201.10 → 1319.18 t/s. Mixed 1K/512: PP 1165.50 → 1232.31, active TG 222.98 → 228.12, aggregate output 162.85 → 168.69. At 4K/1: 1316.20 → 1299.49 t/s (−1.3%, within run spread). Staggered 24-request wall time: 70.47 → 67.90 s. | Normal and quality synthetic packed logits stayed below 1e−5. Cancellation tests passed; some greedy second-turn outputs differed after alternate chunking. | Useful for short initial bursts. It is bounded and does not keep packing after a request has taken a decode turn. |
| Q8 QKV overlap, `DS4_M5_BATCH_QKV_OVERLAP=1`, step 0064 | M5, 12–31 Q8 rows; same-binary 12-session A/B | Active TG 183.11 → 191.70 t/s (+4.7%); reverse order 206.21 → 212.87 (+3.2%). aggregate output was neutral in the first order and 149.35 → 154.47 (+3.4%) in reverse. Full-width target time fell from about 92–93 to 87–89 ms. | Exact GPU fixture; 0 request errors. Independent outputs and session state are retained. | Keep enabled for supported M5 batch widths. |
| Sparse expert-up map, `DS4_M5_SPARSE_UP=1`, PR #1454 | Two upstream short tasks; local Nano 12-request screen | Upstream reported about +1–1.4% TG. Local Nano qualified one 4 MiB map and reached 213.47 active TG t/s. | GPU signed-zero fixture passed; local server had 0 errors. | The local 12-session screen had no matched control, so it does not prove a 12-session gain. The launcher enables the upstream-tested path. |
| Full MTP predictor and batched cache advance | Mistral server batch with `--mtp`; batched target, predictor and advance | Bare candidate at 12 sessions emitted 124.68 t/s with MTP vs 117.83 without in separate one-batch runs. Not a controlled MTP ratio. | Per-session sampler/RNG, recurrent state, KV and rollback are independent. Main failed the equivalent multi-slot tests. | Enable MTP and batching for the serving profile; interpret the rate as an observed run, not an isolated uplift. |
| Adaptive MTP policy, `DS4_M5_MTP_ADAPTIVE=1` | 12-row target comparison against forced speculation | Plain target windows were 70.32–78.65 ms and emitted 152.2–169.3 t/s; adaptive policy chose plain decode when it measured that as faster. | Sampling and draft acceptance stay per session. Response lengths and acceptance vary, so the windows are not a fixed-output rate ratio. | Keep adaptive selection enabled with MTP; judge it by mixed workload rather than a single target window. |
| Packed DSA projections, grouped MoE and padded Q8 (`DS4_M5_BATCH_DSA_PROJECTIONS`, `DS4_M5_BATCH_GROUPED_MOE`, `DS4_M5_Q8_PADDED_MPP`) | 24-row MTP windows and independent-session packed-prefill probes | DSA projection packing showed no clear isolated gain; paired-expert rates were similar with it on/off. The MXFP4/Q8 combination reached 223.3–225.1 emitted t/s in variable-width windows, but that does not isolate these switches. | On real Nano independent-session prefill, DSA off alone did not fix drift. Turning grouped MoE and padded Q8 both off made cold prompts close, but continuation still failed. | These are active fast paths in the launcher, with no standalone speed claim. Edge uses that API for eligible native prompt groups. |
| History-draft lookup, `DS4_M5_MTP_LOOKUP=1`, step 0067 | Greedy repeated edits, same 8 turns | 1 session: 57.45 → 62.80 t/s (+9.3%). 4 sessions: 84.19 → 84.96 (+0.9%). | Repeated-edit text, reasoning and token counts matched exactly. In a generic 16K long-context comparison, all six responses matched but cached decode was 2.7–3.5% slower. | Workload-specific. The boot script enables it so the measured repeated-edit path is available; turn it off for general long-context traffic where the measured slowdown applies. |
| Snapshot conversion and direct payload write, steps 0055–0056 | Real Nano 32K snapshot and restore | Save 46 → 12 ms; restore 77 → 41 ms. Separate #1471 stack measurements: save 235 → 105 ms at 32K and 321 → 125 ms at 42K. | Exact snapshot round trips and M5S1 on-disk compatibility passed. | Improves checkpoint latency, not token throughput. Enabled by default on supported Mistral Metal snapshots. |
| Vision projector and grouped attention, steps 0059–0062 | Five real embedded Nano image fixtures | Full-file medians fell from 9.81–20.26 s to about 0.59–6.10 s, approximately 67–69% lower across the final five-image set. | CPU/Metal reference max relative L2 was 0.000187914; no nonfinite values. Corrected preprocessing changes embedding hashes relative to the old path; repeat hashes match within each revision. | Large image-encoding latency gain with a recorded numeric difference from the older preprocessing path. |
| Retained EOS for visible tool continuation, step 0065 | Real 47K-token prompt, same conversation before and after stop handling | Continuation fell 5.436 → 0.732 s; prompt work fell 3309 → 9 tokens. A later final 35K-token turn reused 35221/35230 tokens and prefetched 9 in 40 ms. | Both paths completed tool turns. Response lengths differed in the 47K comparison. | This avoids replaying a long prefix after a verified stop token; it is not a raw decode-rate comparison. |
| No-think closure, step 0071 | Seven actual Nano requests, tools and non-tools | Total request time 9.033 → 2.507 s; completion tokens 533 → 105. | Candidate emitted no reasoning markers and returned the requested tool calls. This fixes unwanted reasoning output. | A semantic/correctness repair. The time reduction partly comes from doing the requested amount of work, not faster token math. |
| SSD paired prefill, `DS4_M5_SSD_PAIR=1`, PR #1457 | Synthetic streamed-expert fixtures | Expert reads fell 23–32% across tested chunk/cache sizes. | Generated output was identical in the synthetic cases. | Real streamed Nano PP was not measured. The resident Nano launcher does not use SSD streaming, so this does not affect its default run. |

## Combinations

| Combined settings or changes | Result | Caveat |
| --- | --- | --- |
| Paired MXFP4 routes plus padded Q8 MTP verify | In 12-session windows, target time was 76.33–76.90 ms and emitted TG was 223.3–225.1 t/s; nearby 11-session plain windows were about 200–202 t/s. | Acceptance and active width varied, so these windows are not a clean causal ratio. The later route extension reached 227.1–233.4 emitted t/s in its user profile. |
| PRs #1454/#1468/#1466/#1426/#1447/#1457, steps 0043–0048 | 12-request active TG 201.38 t/s, aggregate output 167.14 t/s, 0% errors. Controls were 205.10 and 205.98 active t/s. | One batch per configuration; the stack did not show a separate resident throughput gain. |
| Above stack plus #1443/#1475/#1465, steps 0043–0051 | 12-request active TG 218.50 t/s, aggregate output 180.51 t/s, TTFT 11.21 s, 0% errors. | One batch and a changing set of patches; not an isolated attribution or a repeated estimate. |
| Complete Edge source and final serving profile | 12-session first order: active TG 185.95 → 198.96 (+7.0%). Reverse order: 196.47 → 187.56 (−4.5%). Two runs per side in the final comparison averaged 202.19 → 205.57 (+1.7%), with zero request errors. | Wider run-order spread means the cumulative raw TG gain is small and not consistent enough for a broad claim. The 205.57 figure comes from 206.35 and 204.79 on the earlier profile. |
| Complete Edge PP matrix | 1K/12: +29.9% first order and +8.5% reverse. 32K/1: +21.4% and +25.1%. | These two PP gains reproduced in reverse. 4K/12, 16K/1, 16K/12 and 32K/12 varied substantially by run order; see the exact table below. |

Full integrated PP values (starting Edge → final Edge):

| Workload | First order (t/s) | Reverse order (t/s) | Change |
| --- | ---: | ---: | ---: |
| 1K / 12 sessions | 948.79 → 1232.56 | 1050.01 → 1139.08 | +29.9% / +8.5% |
| 4K / 12 | 1056.18 → 1259.11 | 1156.24 → 1157.42 | +19.2% / +0.1% |
| 16K / 1 | 1079.01 → 1292.15 | 1367.68 → 1388.13 | +19.8% / +1.5% |
| 16K / 12 | 1088.05 → 1252.74 | 1190.92 → 1192.29 | +15.1% / +0.1% |
| 32K / 1 | 1045.68 → 1269.67 | 1035.79 → 1295.50 | +21.4% / +25.1% |
| 32K / 12 | 1032.71 → 1243.19 | 1065.69 → 1035.28 | +20.4% / −2.9% |

## Output and correctness truth table

Fast paths can change floating-point grouping. A tiny logit change can switch
the next token and then produce a different continuation. “Exact kernel
fixture” therefore does not mean every generated response is byte-identical
to a different batching policy.

| Path / comparison | What was observed | Status and practical meaning |
| --- | --- | --- |
| Bare main vs Mistral, interrupted prefill | The cold responses differed across revisions. Main restored zero prompt tokens and the candidate restored 2,048. Both matched their own cold response, finish reason and counts on replay. | The [recorded restart comparison](../tp-patches/MISTRAL_PR.md) establishes a real output difference. It does not isolate the responsible switch. |
| Independent-session packed prefill vs scalar sync, standard mode | Real Nano drift reached max absolute logit error 3.2099; first continuation error 0.6737. `DS4_M5_BATCH_DSA_PROJECTIONS=0` alone did not remove it. | Fails the 0.002 tolerance. Do not claim packed/scalar parity. |
| Packed prefill with grouped MoE and padded Q8 both disabled | Cold prompt errors fell below 0.000003, but the first continuation still differed by 0.6737. Post-cancellation errors were 0.961042 and 0.00006104. | Not a fix; the continuation failure remains. |
| Independent-session serial prefill vs scalar sync | Exact at positions 17, 29, 20 and 48. After cancellation, standard errors were 0.000238 and 0.000299. | Standard mode is within 0.002 for recorded cases. |
| Serial prefill in quality mode after cancellation | Error was 0.0000937 at position 22 and 0.0001335 at position 51. | The last value exceeds the 0.0001 quality tolerance. Serial mode reduces the measured discrepancy. It cannot guarantee parity across cancellation histories. |
| Native initial-burst server path | Synthetic normal/quality tests passed. Real multi-session cancellation completed all requests and follow-ups; some response hashes differed after packed scheduling. Uninterrupted controls also showed coherent cross-slot alternatives. | Lifecycle and usage checks pass. Do not promise identical text across scalar and packed scheduling histories. |
| QKV overlap | Exact T24/E3072 GPU fixture; server A/B had no request errors. | This isolates the projection outputs, but it does not prove whole-conversation text identity in every workload. |
| MTP history lookup | Repeated-edit responses and generic long-context responses matched text, reasoning and usage. | Numerically verified draft candidates are checked before acceptance; measured speed depends on repetition and context. |
| Vision fast path | CPU/Metal reference max relative L2 0.000187914 and finite outputs. New preprocessing differs from old embedding hashes. | Corrected against the selected reference and repeatable within the new path; not byte-identical to the older preprocessing path. |

The bare server and Edge differ here. The Edge
[server scheduler](../ds4_server.c) calls `ds4_sessions_prefill_mistral_batch`
for groups of at least two eligible fresh text prompts. In
[the engine](../ds4.c), `DS4_M5_PREFILL_BATCH_MODE=serial` runs those
members one by one. A native batch log line confirms grouping in either
mode. The logit failures above were measured at specific prompt positions.
They do not prove a changed token at those positions or a particular
divergence rate in production. Main failed the matching 12-slot generation
test, so a complete main response set is unavailable for this comparison.

## Tested alternatives that were not retained as general speedups

| Candidate | Measured result | Decision |
| --- | --- | --- |
| Double-buffered MXFP4 TensorOps | Actual 4K PP regressed 13–15% in both orders despite passing kernel checks. | Reject. |
| Bulk expert encoding | Actual 4K PP regressed 9.1%; resident-only follow-up was neutral/slightly slower. | Reject. |
| Three-route MXFP4 experiment | 12-request active TG 205.10 → 191.78 t/s; target time worsened about 77.8 → 85.9 ms. | Reject. |
| Route8 MXFP4 | Exact output; mixed TG changed 202.69 → 202.96 forward and 196.47 → 198.42 reverse. | Neutral within spread; reject. |
| Tiled/query-first DSA alternatives | Exact or bounded fixture results; real near-240K PP/TG comparisons were neutral or slower. | Reject the experimental alternatives. Retained upstream DSA changes remain in the base candidate. |
| GDP scan variants | Exact state/output/snapshot fixtures and faster microbenchmarks, but real PP regressed in both orders. | Reject. |
| Generic batched argmax / pair normalization | No integrated mixed-workload gain; pair normalization was effectively neutral. | Reject. |
| Context-aware MTP speculation policy | Cached 16K requests varied in speed and one response hash changed despite exact usage. | Reject as a general default. |

See the [Mistral performance audit](../tp-patches/ACTIVE_PR_AUDIT.md) for the
per-iteration evidence, and the [validation report](../tp-patches/validation-20261223/README.md)
for the packed-prefill investigation. The current Edge source and patch replay
evidence are summarized in the [patch recipe](../tp-patches/README.md).

## Current verification

The 23 December validation record reports that `bash -n
init.d/mistral5-nano.sh` and `git diff --check` passed at that checkpoint.
`make -j4 test-mistral5` passed on Mistral head `b51923e3`, including its
synthetic Metal, SSD, MTP, snapshots, vision, packed and serial independent
prefill, cancellation, and two-rank TCP TP cases. Its optional calibration-
fitting case skipped because NumPy is unavailable in the current Python
environment.

The matched backup/current performance build was `1adc4fed`; the later
`80b4dc31` commit added only audit and validation evidence, not a new benchmark
build. The `0026.03` documentation update has not been built or tested, and
the synthetic suite does not resolve the real-Nano packed-prefill continuation
failure.

## Reproducing the measurements

Start with a free benchmark port and a clean shell. The helper uses its own
cache and shuts down the server after each run. It defaults to PP1, a
65,000-token context and MTP timing. Set PP4 and the context explicitly,
and pass `--prefill-chunk 4096` to raise the server's resident cap.
`BENCH_MTP=0` suppresses the helper's automatic timing flag. The explicit
`--mtp` enables speculation. The other batch optimizations are on by
default in this build.

```sh
make -j4 ds4-server
DS4_CONCURRENT_PP=4 DS4_M5_NATIVE_PREFILL=1 \
DS4_M5_NATIVE_PREFILL_INITIAL_BURST=1 DS4_M5_NATIVE_PREFILL_BATCH_BUDGET=4096 \
DS4_M5_PROGRESSIVE_KV=0 DS4_M5_SPARSE_UP=1 DS4_M5_MTP_LOOKUP=1 \
DS4_M5_PREFILL_BATCH_MODE=packed \
CONCURRENT=12 BENCH_CONTEXT=262144 BENCH_REQUESTS=12 BENCH_ISL=1000 \
BENCH_OSL=1024 BENCH_TIMEOUT=300 BENCH_MTP=0 \
BENCH_MODEL="$PWD/gguf/NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4.gguf" \
./tp-patches/bench-mistral.sh "$PWD" edge-nano --mtp --prefill-chunk 4096
```

Check `launch.log` for `resident_sessions=12 concurrent_tg=12 concurrent_pp=4`,
`prefill_chunk=4096` and MTP enabled in batched mode. The sparse-up map
should occupy 4 MiB on this file. A `progressive KV` message indicates that
the server is using the smaller initial allocation. The command line in
`config.log` records the actual model and arguments. Rebuild after switching
branches because the checkout hash alone cannot identify a stale executable.
