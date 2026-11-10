# PR status inventory

## 10 November 2026 recipe integration update

These four PRs were added to the active recipe after the 31 October inventory below.
Their source heads were fetched from GitHub, pinned in `series.json`, and applied to
the 9 November audited base. GitHub state and local integration are distinct.

| PR | GitHub | Local integration | Pinned head | Method |
| --- | --- | --- | --- | --- |
| [#1328](https://github.com/antirez/ds4/pull/1328) | open | **merge-local** | `fcbd38ff2f10` | Exact five-commit base-to-head diff, step 2 |
| [#1322](https://github.com/antirez/ds4/pull/1322) | open | **merge-local** | `15b721628e9c` | Adapted image disk KV reuse, step 3 |
| [#1323](https://github.com/antirez/ds4/pull/1323) | open | **merge-local** | `78ec082e4b57` | Adapted last-user cold KV anchor, step 4 |
| [#1312](https://github.com/antirez/ds4/pull/1312) | open | **merge-local** | `eb2e95548a13` | Adapted model-free CI gate, step 6 |

The Metal shader merge repair is step 7. The native embedding patch is step 8 and
therefore remains the final code step.
Model-free builds and tests passed in the integration checkout; model and hardware
performance were not measured here. The older snapshot below retains its original
counts and status date.

GitHub PR listing fetched 31 October 2026. Window: updated since 24 October 2026 00:00 UTC. GitHub state and local integration status are separate: an open PR may already have its code in `main`. Older still-open PR statuses are tracked in a separate addendum; performance results are grouped by model after the status inventory.

- `upstream`: latest PR code is in the audited `main` tree.
- `merge-local`: latest relevant PR code is in this experimental branch, directly or through a documented adaptation.
- `partial-local`: related code is here, but the latest PR head is not fully integrated.
- `not-applied`: this PR is outside the current patch recipe; no integration is claimed.

## Rolling-week PR status

| PR | GitHub | Integration | Updated (UTC) | Head | Notes | Title |
| --- | --- | --- | --- | --- | --- | --- |
| [#1299](https://github.com/antirez/ds4/pull/1299) | open | **not-applied** | 2026-10-30T17:00 | `c1c12a251777` | Outside current recipe | Accept new-format V4.1 DSpark drafters without dspark.target_architecture |
| [#1034](https://github.com/antirez/ds4/pull/1034) | open | **not-applied** | 2026-10-30T15:49 | `3459d5546b6a` | Provenance conflict: the PR is open; an Oct 30 comment says “Merged upstream `ee7e840`,” but this head is not pinned in the audited base. | metal: reduce decode synchronization for DeepSeek V4.1 Flash SSD streaming |
| [#1033](https://github.com/antirez/ds4/pull/1033) | open | **not-applied** | 2026-10-30T15:49 | `f3c8f8f12c1b` | Provenance conflict: the PR is open; an Oct 30 comment says “Merged upstream `ee7e840`,” but this head is not pinned in the audited base. | metal: add opt-in slab residency for DeepSeek V4.1 Flash （M2 192GB 0.25tk/s -> 13tk/s) |
| [#1238](https://github.com/antirez/ds4/pull/1238) | open | **not-applied** | 2026-10-30T15:15 | `694620956b81` | Outside current recipe; see Qwen performance ledger below. | Qwen3.8 Flash Next: faster Metal decode (bit-exact) |
| [#1198](https://github.com/antirez/ds4/pull/1198) | open | **upstream** | 2026-10-30T08:28 | `1fbcf8b3a40f` | Exact PR patch is in the audited base; see Qwen performance ledger below. | Metal: reuse Q4_K raw loads in Qwen NAX prefill |
| [#1175](https://github.com/antirez/ds4/pull/1175) | open | **merge-local** | 2026-10-30T08:28 | `4e113c7a742b` | Latest server code sourced; tests reconciled locally | server: honor rewritten history in live tool continuations |
| [#1200](https://github.com/antirez/ds4/pull/1200) | open | **merge-local** | 2026-10-30T08:28 | `06d48c0dcff4` | Current single-commit code adapted locally | Metal: retain bounded Qwen Responses prompt checkpoints |
| [#1169](https://github.com/antirez/ds4/pull/1169) | open | **merge-local** | 2026-10-30T08:28 | `83b3e88ab81b` | Latest test commit sourced; prior code adapted | Preserve exact tool-call replay across KV checkpoint restores |
| [#1206](https://github.com/antirez/ds4/pull/1206) | open | **merge-local** | 2026-10-30T08:28 | `c7a0d8aac82a` | Current single-commit code adapted locally | server: preserve Qwen Responses final-answer cache reuse |
| [#1154](https://github.com/antirez/ds4/pull/1154) | open | **upstream** | 2026-10-30T08:28 | `a3f3744c3299` | Both PR commits are in the audited base; see Qwen performance ledger below. | Metal: overlap Qwen3.8 PLE reads with prefill |
| [#1035](https://github.com/antirez/ds4/pull/1035) | closed | **not-applied** | 2026-10-30T07:44 | `ce0c5373bdab` | Closed without merge | engram: parallelize DeepSeek V4.1 Flash decode reads on macOS |
| [#1304](https://github.com/antirez/ds4/pull/1304) | open | **not-applied** | 2026-10-30T02:38 | `5fb2ce1d5a09` | Outside current recipe | server: accept OpenAI token-ID prompt arrays in /v1/completions |
| [#121](https://github.com/antirez/ds4/pull/121) | open | **not-applied** | 2026-10-30T02:05 | `aa47b2c1405b` | Outside current recipe | cuda: skip ordered f16 matmul on Blackwell |
| [#1303](https://github.com/antirez/ds4/pull/1303) | open | **upstream** | 2026-10-30T00:00 | `48a9f8005bf3` | Exact PR patch in main | fix(jpeg): validate SOS spectral parameters in progressive scans |
| [#1191](https://github.com/antirez/ds4/pull/1191) | open | **not-applied** | 2026-10-29T19:02 | `b58cbc0294a3` | Outside current recipe | Add qwen35moe CPU support for Qwen3.6 and Ornith |
| [#1285](https://github.com/antirez/ds4/pull/1285) | open | **not-applied** | 2026-10-29T16:52 | `ff7f29d99216` | Outside current recipe | metal: bf16 V4.1 index cache with tensor score path |
| [#1298](https://github.com/antirez/ds4/pull/1298) | open | **not-applied** | 2026-10-29T16:51 | `b097ea846eea` | Outside current recipe | Add opt-in V4.1 decode timing breakdown (DS4_V41_STEP_TIMING, DS4_V41_LAYER_TIMING) |
| [#1273](https://github.com/antirez/ds4/pull/1273) | open | **not-applied** | 2026-10-29T16:29 | `c46467b689c9` | Outside current recipe | v4.1 vision: require the sidecar to match the language checkpoint's revision |
| [#1184](https://github.com/antirez/ds4/pull/1184) | open | **not-applied** | 2026-10-29T03:32 | `2c0d1efc96ff` | Outside current recipe; see Qwen performance ledger below. | Enable measured M4 Metal choices: Qwen decode +7% to +10%, prefill +9% to +11%, V4 Flash decode +2.7% |
| [#1300](https://github.com/antirez/ds4/pull/1300) | open | **not-applied** | 2026-10-29T03:15 | `d625411c8398` | Outside current recipe | docs: add Jetson AGX Thor platform guide |
| [#1275](https://github.com/antirez/ds4/pull/1275) | open | **not-applied** | 2026-10-28T17:25 | `3537409478ff` | Outside current recipe | server: advertise the image modality in /v1/models |
| [#1278](https://github.com/antirez/ds4/pull/1278) | open | **not-applied** | 2026-10-28T17:25 | `deb67646769e` | Outside current recipe | server: persistent vision embedding cache; tools: batch vision client |
| [#1276](https://github.com/antirez/ds4/pull/1276) | open | **not-applied** | 2026-10-28T17:25 | `2a38b7afa262` | Outside current recipe | vision: dynamic image token budgets for DeepSeek V4.1 |
| [#1277](https://github.com/antirez/ds4/pull/1277) | open | **not-applied** | 2026-10-28T17:24 | `284cfb44d3ee` | Outside current recipe | server: opt-in video input, file:// media, and WebP/GIF images via ffmpeg |
| [#1274](https://github.com/antirez/ds4/pull/1274) | open | **not-applied** | 2026-10-28T17:24 | `dbc251a712a7` | Outside current recipe | vision: tiled flash attention for the DeepSeek ViT encoder |
| [#1282](https://github.com/antirez/ds4/pull/1282) | open | **not-applied** | 2026-10-28T17:24 | `1e2e5630e0e4` | Outside current recipe | V4.1: pack compressed KV rows to 4 bits (bit-exact, a quarter of fp16) |
| [#1279](https://github.com/antirez/ds4/pull/1279) | open | **not-applied** | 2026-10-28T17:24 | `7be4ead9c36f` | Outside current recipe | V4.1: store compressed KV rows as fp16 (bit-identical, half the memory) |
| [#1296](https://github.com/antirez/ds4/pull/1296) | open | **upstream** | 2026-10-28T17:00 | `a087703e3020` | Exact PR patch in main | server: render blank reasoning as absent (fixes full re-prefill after reasoning-free turns) |
| [#1283](https://github.com/antirez/ds4/pull/1283) | open | **not-applied** | 2026-10-28T17:00 | `2439edea56a3` | Outside current recipe | v4.1: rewind sessions with images in the kept prefix |
| [#1295](https://github.com/antirez/ds4/pull/1295) | open | **not-applied** | 2026-10-28T10:06 | `8b2814840fd6` | Outside current recipe | Agent: save exact token ids with KV sessions |
| [#1293](https://github.com/antirez/ds4/pull/1293) | open | **not-applied** | 2026-10-27T17:03 | `5ade82f76699` | Outside current recipe | Add experimental native V4.1 weights for Metal SSD inference |
| [#1288](https://github.com/antirez/ds4/pull/1288) | open | **not-applied** | 2026-10-27T11:16 | `02523717f040` | Outside current recipe | Server: mask GLM and Qwen chat renderers |
| [#1291](https://github.com/antirez/ds4/pull/1291) | open | **not-applied** | 2026-10-27T08:18 | `7da766a68dcc` | Outside current recipe | Add IQ1_M as a routed-expert tensor type |
| [#1289](https://github.com/antirez/ds4/pull/1289) | open | **not-applied** | 2026-10-27T08:01 | `db17bd3a8923` | Outside current recipe | CUDA: 10x speedup for DeepSeek-V4 on RTX 3090 (via Antigravity AI agent) & statistical metrology (LMM/TOST) |
| [#1232](https://github.com/antirez/ds4/pull/1232) | closed | **not-applied** | 2026-10-27T05:56 | `676297ca61c7` | Closed without merge | download_model: accept the 1017 ds41f-q2 file |
| [#1059](https://github.com/antirez/ds4/pull/1059) | open | **merge-local** | 2026-10-27T05:51 | `0e4d448b1fd2` | Latest follow-up reconciled locally | server: find token-text disk stores by the request's rendered tokens |
| [#197](https://github.com/antirez/ds4/pull/197) | open | **not-applied** | 2026-10-27T05:36 | `f682659e8a2c` | Outside current recipe | fix: sanitize user content against special-token injection in chat prompt rendering |
| [#196](https://github.com/antirez/ds4/pull/196) | open | **not-applied** | 2026-10-27T05:32 | `06e84e50512d` | Outside current recipe | docs: explain why README recommends openai-completions for Pi agent client |
| [#1212](https://github.com/antirez/ds4/pull/1212) | open | **merge-local** | 2026-10-26T23:17 | `a05decc495c8` | Current single-commit code adapted locally | Fix Qwen Chat tool-turn disk keys for reasoning-echo histories |
| [#1290](https://github.com/antirez/ds4/pull/1290) | open | **not-applied** | 2026-10-26T23:03 | `14de426156dd` | Outside current recipe | Metal: reuse f16 weight rows for 2-8 decode rows |
| [#1093](https://github.com/antirez/ds4/pull/1093) | open | **not-applied** | 2026-10-26T16:34 | `458fbcace04d` | Outside current recipe | server: keep the GLM live checkpoint across tool turns |
| [#1287](https://github.com/antirez/ds4/pull/1287) | open | **not-applied** | 2026-10-26T15:13 | `700166779cf2` | Outside current recipe | MiniMax M3.1 Flash: experimental Metal support with SSD streaming |
| [#1261](https://github.com/antirez/ds4/pull/1261) | open | **not-applied** | 2026-10-26T14:17 | `1e6a0e960219` | Outside current recipe | Pipeline V4.1 single-host decode command buffers |
| [#1284](https://github.com/antirez/ds4/pull/1284) | open | **partial-local** | 2026-10-26T13:08 | `138cb394cbba` | Earlier marker protection is local; latest tracked-mask follow-up is incompatible and absent | Server: do not let chat content inject control tokens |
| [#1286](https://github.com/antirez/ds4/pull/1286) | open | **merge-local** | 2026-10-26T11:46 | `ecfa7a1e060e` | Current single-commit code adapted locally | metal: reuse q8_0 weight loads for 2-8 decode rows |
| [#1036](https://github.com/antirez/ds4/pull/1036) | open | **not-applied** | 2026-10-26T08:56 | `815e8fb6194f` | Outside current recipe | ROCm: add DeepSeek V4.1 Flash support for Strix Halo (gfx1151) |
| [#583](https://github.com/antirez/ds4/pull/583) | closed | **not-applied** | 2026-10-26T03:44 | `d5c285c91d49` | Closed without merge | README: add dark-mode logo variant |
| [#1089](https://github.com/antirez/ds4/pull/1089) | open | **not-applied** | 2026-10-25T23:26 | `bfd9928fe5b0` | Outside current recipe | v4.1: rewind live sessions instead of rebuilding them |
| [#1281](https://github.com/antirez/ds4/pull/1281) | open | **not-applied** | 2026-10-25T23:26 | `296a5123d45b` | Outside current recipe | server: a short live prefix no longer hides a longer disk-cache hit |
| [#1280](https://github.com/antirez/ds4/pull/1280) | open | **not-applied** | 2026-10-25T22:15 | `caad877de078` | Outside current recipe | server: continued KV checkpoints that actually land during a long read |
| [#1272](https://github.com/antirez/ds4/pull/1272) | open | **not-applied** | 2026-10-25T16:15 | `93b92977ba42` | Outside current recipe | Prefill: make the V4.1 decoder suffix bit-identical to full prefill |
| [#1254](https://github.com/antirez/ds4/pull/1254) | open | **not-applied** | 2026-10-25T09:22 | `9796a4b9ca02` | Outside current recipe | Link the ROCm MXFP4 and GLM tests against ROCm compat and stub |
| [#1222](https://github.com/antirez/ds4/pull/1222) | open | **not-applied** | 2026-10-25T09:22 | `f7b89ccd5768` | Outside current recipe | ROCm: cheaper IQ2_XXS sign expansion (decode gate/up and MMQ prefill) |
| [#1220](https://github.com/antirez/ds4/pull/1220) | open | **not-applied** | 2026-10-25T09:22 | `389d59ca53ee` | Outside current recipe | ROCm: make paired Q8_0 decode bit-exact; release test model maps |
| [#1218](https://github.com/antirez/ds4/pull/1218) | open | **not-applied** | 2026-10-25T09:22 | `23d85e5ae0c5` | Outside current recipe | ROCm: tile the Q8_0 -> F16 transpose cache kernel |
| [#1210](https://github.com/antirez/ds4/pull/1210) | open | **not-applied** | 2026-10-25T09:22 | `b0a50ab73286` | Outside current recipe | ROCm 10.1: fix build, Q8_K rounding, prefill and DSpark BLAS selections |
| [#1270](https://github.com/antirez/ds4/pull/1270) | open | **not-applied** | 2026-10-25T07:51 | `d9f2d15b4019` | Outside current recipe | glm: bridge MTP verification across the indexed attention boundary |
| [#1125](https://github.com/antirez/ds4/pull/1125) | open | **not-applied** | 2026-10-25T07:41 | `6c41f9bbf9c9` | Outside current recipe | Metal: fix SSD-streaming expert cache slot leaks, in-flight recycling and prune hang |
| [#1147](https://github.com/antirez/ds4/pull/1147) | open | **merge-local** | 2026-10-25T07:36 | `7172b249a8bb` | Remote commit sourced and carried locally; see GLM performance ledger below. | Recover GLM Metal prefill speed with validated selection prefixes |
| [#1205](https://github.com/antirez/ds4/pull/1205) | open | **not-applied** | 2026-10-25T07:27 | `636bba7d4ffa` | Outside current recipe | Rewind the live GLM-5.3 KV to a snapshot instead of rebuilding the prompt |
| [#1244](https://github.com/antirez/ds4/pull/1244) | open | **upstream** | 2026-10-25T06:05 | `542b1ca3abbc` | Exact PR patch in main | metal: fix session memory leak on /ctx |
| [#1234](https://github.com/antirez/ds4/pull/1234) | open | **upstream** | 2026-10-25T07:31 | `7a698dedba4b` | Exact PR patch in main | metal: use exact divisions in the V4.1 FP4 activation quantizer |
| [#1128](https://github.com/antirez/ds4/pull/1128) | open | **not-applied** | 2026-10-25T06:05 | `fa7bc8aa421d` | Outside current recipe | Metal: reject unsupported shapes in five kernels (BF16 partial blocks, head groups, visual mask, Qwen4 n_rot, tile maxima) |
| [#822](https://github.com/antirez/ds4/pull/822) | closed | **not-applied** | 2026-10-25T05:32 | `b26a33cef323` | Closed without merge | perf: optimize resumed streaming prefill boundaries |
| [#811](https://github.com/antirez/ds4/pull/811) | closed | **not-applied** | 2026-10-25T05:32 | `2b7c1591ab33` | Closed without merge | fix: preserve OpenAI Chatbox KV continuation across tool replay |
| [#1269](https://github.com/antirez/ds4/pull/1269) | open | **not-applied** | 2026-10-25T05:31 | `6387759fea2a` | Outside current recipe | metal: preserve image embeddings during short streaming prefill |
| [#1073](https://github.com/antirez/ds4/pull/1073) | open | **not-applied** | 2026-10-24T23:21 | `72ccf363174c` | Outside current recipe | Speed up DeepSeek V4.1 Flash on Metal |
| [#1265](https://github.com/antirez/ds4/pull/1265) | open | **not-applied** | 2026-10-24T17:13 | `44ac8ae9934b` | Outside current recipe | Nvidia discrete gpu fixes |
| [#1262](https://github.com/antirez/ds4/pull/1262) | open | **not-applied** | 2026-10-25T14:09 | `5fd33a4e53e2` | Outside current recipe | Optimize V4.1 long-context decode |
| [#1267](https://github.com/antirez/ds4/pull/1267) | open | **upstream** | 2026-10-25T14:09 | `01ba4edb480e` | Same source changes in main; patch context differs | Score four indexer rows per SIMD group |
| [#1179](https://github.com/antirez/ds4/pull/1179) | draft (open) | **not-applied** | 2026-10-24T01:47 | `79c914cd434c` | WIP 18-commit series; still draft | Speed up Qwen3.8 Flash Next on Metal |

## Older open PR status

These were not updated in the rolling week, but remain relevant to the model optimization review. Integration status is relative to this experimental patch recipe, not GitHub's open/closed state.

| PR | GitHub | Integration | Head | Notes | Title |
| --- | --- | --- | --- | --- | --- |
| [#1153](https://github.com/antirez/ds4/pull/1153) | open | **merge-local** | `ca9df3af` | Opt-in image-prefix snapshot is carried in the local recipe; model-level quality differences were reported for some prompts because split-prefill schedules can differ. | server: --image-prefix-snapshot reuses the text before a request's image |
| [#1056](https://github.com/antirez/ds4/pull/1056) | open | **merge-local** | `8d543ecc9560` | Tracked and locally adapted in `docs/QWEN1056-LOCAL.md`; local real-model performance comparison remains pending. | Metal: add Qwen3.8 SSD expert streaming and optimize inference |
| [#1177](https://github.com/antirez/ds4/pull/1177) | open | **merge-local** | `71268a1e988b` | Exact router optimization is carried through the local-equivalent recipe step; see GLM performance ledger below. | metal: run the GLM-5.3-Flash prefill router on the tuned BF16 tensor-unit matmul |
| [#1185](https://github.com/antirez/ds4/pull/1185) | open | **partial-local** | `777f4e30624e` | Partial integration; reconcile with the current batched Qwen path. | Qwen3.8 Flash Next exact MTP: draft from the sampled token, defer the residual, allow depth 3 |

## Counts and attention

Rolling-week inventory: 71 PRs — upstream 7, merge-local 8, partial-local 1, not-applied 55. The older status addendum adds four distinct PRs — three merge-local and one partial-local.

- #1284 latest follow-up assumes a tracked-mask implementation; this branch escapes chat markers in content. Its direct cherry-pick conflicts and refers to mask functions absent here.
- #1184 has one-host M4 Max measurements; independent M4 validation and two-machine TP coverage remain open. #1238 is a new Qwen decode series outside this baseline.
- #1033/#1034 remain GitHub-open and not applied in the pinned recipe despite the PR descriptions' “Merged upstream `ee7e840`” wording. In this checkout, verify the pinned base and source history before changing that integration label.

## Performance tracking by model

PP means prompt prefill throughput; TG means token generation/decode
throughput. Rates and percentages below are reported in the linked PR or its
discussion, not independently reproduced in this checkout. Percentages are
kept tied to their own hardware, quantization, context, and baseline; don't add
them together unless the source measured them cumulatively.

### DeepSeek V4 / V4.1

- [#1033](https://github.com/antirez/ds4/pull/1033) — **open / not-applied**;
  V4.1 Flash SSD streaming, M2 Ultra. In a short 8-token TG comparison, the
  option-off runs were 0.29/0.26 t/s and option-on runs 10.66/10.67 t/s; the
  reported steady on-arm rate was about 13.96 t/s. This shows a short-run
  residency cliff, not a sustained-rate estimate. Its upstream provenance
  conflict remains unresolved above.
- [#1034](https://github.com/antirez/ds4/pull/1034) — **open / not-applied**;
  V4.1 Flash SSD streaming, M2 Ultra. A separate 512-token TG comparison with
  slabs disabled in both arms reports +15.7% and byte-identical outputs. Do not
  attribute the combined #1033/#1034/#1234 run to this patch alone; its
  provenance conflict is also unresolved.
- [#1285](https://github.com/antirez/ds4/pull/1285) — **open / not-applied**;
  V4.1 Flash on M5 Ultra. At 1M context, TG rises 14.60→22.10 t/s (+51%) and
  first-token latency falls 105.2→71.4 ms; PP is reported flat. At 4K/32K TG
  was effectively unchanged.
- [#1262](https://github.com/antirez/ds4/pull/1262) — **open / not-applied**;
  V4.1 long-context Metal on M5 Ultra. At 1M, the PR-alone result is 22.27 TG
  t/s; with #1261 pipelining the comparison is 19.09→27.14 t/s (+42%). PP is
  unchanged. The compact candidate path is disabled for SSD streaming, TP,
  CUDA and ROCm; keep the #1261 baseline separate.
- [#1290](https://github.com/antirez/ds4/pull/1290) — **open / not-applied**;
  V4.1 DSpark batches on M5 Ultra. The PR reports +2.7–3.4% total TG across
  four 4K/40K prose/code cases; proposal time falls about 20%, while verify
  time changes by under 1.3%.
- [#1073](https://github.com/antirez/ds4/pull/1073) — **open / not-applied**;
  broad V4.1 Metal series. The PR reports about 2.2× plain TG on one M3 Ultra
  and a further 14% across two Macs over Thunderbolt RDMA. Treat these as
  series-level results until individual commits are isolated and reproduced.
- [#1289](https://github.com/antirez/ds4/pull/1289) — **open / not-applied**;
  DeepSeek V4 CUDA on RTX 3090. The PR reports 1.02→10.35–11.74 TG t/s and
  byte-exact output; its 15-commit bundle needs component-level reproduction.
- [#1184](https://github.com/antirez/ds4/pull/1184) — **open / not-applied**;
  its separate V4 Flash 0731 Q2 result on one M4 Max is +2.7% TG over the
  2K–64K sweep. This same PR's Qwen results are listed below.
- [#1279](https://github.com/antirez/ds4/pull/1279) and
  [#1282](https://github.com/antirez/ds4/pull/1282) — **open / not-applied**;
  V4.1 compressed-KV storage falls from 5.0 GiB/session to 2.5 GiB with F16 and
  0.8 GiB with packed 4-bit rows at 1M context. These are capacity results;
  no end-to-end PP/TG gain is reported.
- [#1293](https://github.com/antirez/ds4/pull/1293) — **open / not-applied**;
  native V4.1 Metal SSD weights are an enablement path; the PR reports no
  speed comparison.
- [Issue #1240](https://github.com/antirez/ds4/issues/1240) — patch lead, not a
  PR. It attributes roughly a quarter of decode time to serial Engram reads
  and reports 28 TG t/s after batching. Keep it out of PR status counts until
  reviewed and compared with current Engram read-ahead.

### Qwen3.8 Flash Next

- [#1238](https://github.com/antirez/ds4/pull/1238) — **open / not-applied**;
  M5 Max Q2 PR measurement: TG 48→54–56 t/s (+10–17%) at 2K–32K; PP +4–23%
  through 8K, then −4–7% from 14K up. Absolute PP rates are not reported and
  the long-context regression remains under investigation. A separate Q4 fork
  integration reports cold-start 400-token TG 64.8→69.4 t/s (+7.1%); PP was
  +1.1% at 6.6K, +0.9% at 13K and −2.8% at 25.8K, described as within drift.
  Keep the Q2 PR and Q4 fork results separate.
- [#1056](https://github.com/antirez/ds4/pull/1056) — **open / merge-local**;
  its broad Metal/SSD series has selected, non-comparable reports: M1 Max Q4
  SSD, 8.6K prompt/MTP off, PP 154.31→161.49 t/s (+4.65%) and TG −0.21%
  within variation; a separate M6 Q2 SSD report gives PP +16–25%, with TG not
  stated. These do not define one expected gain for the locally adapted head;
  local real-model performance comparisons remain pending.
- [#1184](https://github.com/antirez/ds4/pull/1184) — **open / not-applied**;
  one M4 Max, mean over a 2K–64K context sweep: Q4 PP/TG +9.1%/+9.9% and Q2
  PP/TG +10.8%/+7.3%. With embedded MTP, reported TG gains are Q4 +9.2–9.4%
  and Q2 +4.7–5.0%. These are relative-only, one-host results; absolute t/s
  and two-machine TP were not reported or tested.
- [#1185](https://github.com/antirez/ds4/pull/1185) — **open / partial-local**;
  M5 Max exact-sampling MTP leaves PP unchanged. Default adaptive depth reports
  +1.3–3.4% TG on short prompts. Forced depth 3 reports +11% code and +15%
  near-deterministic list, with prose roughly flat to −1.3%. An independent
  retest measured TG 70.61→78.04 t/s (+10.5%) on code, 61.47→60.03 (−2.3%) on
  a free-text list, and 56.95→55.37 (−2.8%) on prose. Thinking-on results were
  about +6%/+2%/−1%, respectively, over two runs per arm. Keep depth 3
  workload-specific and opt-in; reconcile the partial patch with batched Qwen.
- [#1154](https://github.com/antirez/ds4/pull/1154) — **open / upstream**;
  M5 Max Q4, fresh 16K PP: 1,376.94→1,431.25 t/s (+3.94%, primary 8-run A/B);
  separate transplant smoke 1,366.63→1,452.29 (+6.27%). A 1K append after an
  8K prefix was +0.31%. TG guard was 53.08→53.49 t/s in four runs, consistent
  with flat/no decode regression. Exact logits.
- [#1198](https://github.com/antirez/ds4/pull/1198) — **open / upstream**;
  M5 Max Q4, fresh 16K PP gains +2.376% on warmed text and +2.274% on C source;
  TG changed −0.061%/−0.622%, effectively flat, with exact full-frontier
  logits. Both arms include #1154, so this is an incremental result, not an
  independent percentage to add to #1154.
- [#1153](https://github.com/antirez/ds4/pull/1153) — **open / merge-local**;
  repeated Qwen3.8 Q2 image requests with a shared 1,734-token prefix fell
  from 9.21 to 4.86 seconds/photo across 50 M3 Max requests. This is request
  latency/cache reuse, not PP or TG throughput; split/full prefill had some
  near-tie output differences.
- [#1179](https://github.com/antirez/ds4/pull/1179) — **draft / not-applied**;
  the 18-commit WIP combines verify, MTP, batching, decode and prefill. No
  single comparable PP/TG estimate is assigned until it is split into focused
  changes.

### GLM-5.3 Flash

- [#1177](https://github.com/antirez/ds4/pull/1177) — **open / merge-local**;
  M5 Max PP at 41K: author 364.1→382.8 t/s (+5.2%); independent Q2 retest
  408.2→426.1 t/s (+4.4%). An 8-run retest measured TG +0.3%, within noise;
  no absolute TG rate was reported. A separate fork with extra GLM changes
  reports +7.3% PP and uses a different baseline. BF16 router math is not
  bit-exact; the independent short greedy output matched byte for byte.
- [#1147](https://github.com/antirez/ds4/pull/1147) — **open / merge-local**;
  M5 Max resident GLM-5.3-Flash-Q2 continued PP: independent runs report
  389.4→415.6 t/s (+6.7%) at 8K→16K and 379.7→408.8 (+7.7%) at 16K→24K.
  TG was not measured; the dispatch is prefill-only. These are not cold-PP
  rates; the reported logits were bit-exact.
- [#1093](https://github.com/antirez/ds4/pull/1093) and
  [#1205](https://github.com/antirez/ds4/pull/1205) — **open / not-applied**;
  live-KV checkpoint preservation across GLM tool turns may avoid repeated
  prompt processing, but no comparable PP/TG t/s result is reported.

### Other model families

No additional model-family PR in this pass has a comparably isolated PP/TG
benchmark to track. Model support and quantization changes without measured
performance remain in the status inventory, not this speed ledger.

### Engine-wide

- [#1286](https://github.com/antirez/ds4/pull/1286) — **open / merge-local**;
  Metal Q8_0 batched decode reports +10–49% for larger 2–8-row outputs, with
  bit-identical rows and no change to ordinary one-row TG.
- [#1280](https://github.com/antirez/ds4/pull/1280) and
  [#1281](https://github.com/antirez/ds4/pull/1281) — **open / not-applied**;
  KV checkpoint and disk-cache selection changes can avoid repeated prompt
  work across models, but no comparable end-to-end PP/TG rates are available.
- [#1278](https://github.com/antirez/ds4/pull/1278) — **open / not-applied**;
  persistent vision embeddings may save repeated image encoding; no timing
  result is reported.
- ROCm candidates [#1222](https://github.com/antirez/ds4/pull/1222),
  [#1218](https://github.com/antirez/ds4/pull/1218) and
  [#1220](https://github.com/antirez/ds4/pull/1220) target shared backend
  kernels, but this audit has no comparable end-to-end model PP/TG result for
  them yet.

## Suggested follow-up order

1. DeepSeek V4.1: compare #1285 and #1262 together for 1M-context scoring,
   then review #1290's DSpark row batching. Reproduce on the same M5 hardware
   and include short-context controls.
2. Reconcile the “Merged upstream `ee7e840`” comments on #1033/#1034 against
   their open GitHub state and the pinned base before changing either status.
3. Qwen: reproduce #1238's 14K+ Q2 PP regression and the separate Q4 fork
   result as distinct runs. Use the current base with #1154/#1198 already in
   it; then finish real-model performance checks for local #1056.
4. Test #1185 with exact-sampling distribution, thinking-on prompts and
   concurrency before choosing any adaptive/depth-3 policy.
5. Independently validate #1184's M4 Max gates if M4 coverage is a target;
   keep the two-machine TP gap visible.
6. Split #1073 and #1289 into focused changes before reviewing their broad
   Metal/CUDA series. Keep draft #1179 on hold until it is split.
