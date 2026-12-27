# PR status inventory

## 15 December 2026 upstream and PR scan

The recipe is pinned to `68112aaa` and the checkout was audited at Edge
`e952c6e4`. GitHub's Releases API returned no repository releases.
[Current upstream main](https://github.com/antirez/ds4/compare/68112aaa...99548747f7f0)
is one commit ahead. `99548747f7f0` switches the default V4.1 Flash Q2 and MXFP4
downloads from 1017 to 1214 and updates artifact checksums, docs and download
tests. It leaves Q4 on the existing checkpoint. This is a model artifact update
with no inference engine changes. The performance results below use the
checkpoints named by their authors.

### Rolling-week PR status

This snapshot covers PR updates from 9 through 15 December UTC, including
closures. Integration labels refer to the pinned recipe. Forward and reverse
patch checks used temporary indexes for the base and Edge. A patch conflict
alone establishes neither equivalence nor absence. Overlapping code is noted
where identified.

26 PRs (18 open, 8 closed without merge). All 26 PR patches are not-applied.
The pinned base carries related behavior for #737 and #738.

| PR | GitHub | Integration | Updated (UTC) | Head | Title | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [#1411](https://github.com/antirez/ds4/pull/1411) | open | **not-applied** | 2026-12-14T18:42 | `b7a5dc5c6a1c` | Replay Qwen4 recurrent layers as CUDA graphs under MTP | CUDA MTP replay needs adaptation. See Qwen ledger. |
| [#1410](https://github.com/antirez/ds4/pull/1410) | open | **not-applied** | 2026-12-14T11:29 | `2aee0245c84c` | server: keep the disk checkpoint when a prefill is cancelled | Applies cleanly to Edge. See Engine-wide ledger. |
| [#1379](https://github.com/antirez/ds4/pull/1379) | open | **not-applied** | 2026-12-14T09:02 | `9c653d5a1b59` | Draft V4.1 speculation from the session's own history | Stacked on #1378. See DeepSeek ledger. |
| [#1378](https://github.com/antirez/ds4/pull/1378) | open | **not-applied** | 2026-12-14T09:02 | `4e5401c3fea5` | Batch V4.1 DSpark speculation across server sessions | Overlaps Edge server scheduling. See DeepSeek ledger. |
| [#1409](https://github.com/antirez/ds4/pull/1409) | open | **not-applied** | 2026-12-13T23:46 | `c9019ab48de5` | Serve Clef-2 decisions and optional span extraction on Qwen4 Metal | Separate Clef-2 checkpoint and Metal worker. |
| [#1408](https://github.com/antirez/ds4/pull/1408) | open | **not-applied** | 2026-12-13T19:24 | `4dbcf0dce218` | Report llama-server compatible timings and reasoning tokens on OpenAI responses | Overlaps Edge request timing. See Engine-wide ledger. |
| [#1377](https://github.com/antirez/ds4/pull/1377) | open | **not-applied** | 2026-12-13T18:49 | `07d370821e2b` | Add Vulkan backend for Qwen3.8 Flash Next Q2 on Linux/Apple Silicon (+35–38% over Metal) | No Edge Vulkan target. Patch download unavailable. See Qwen ledger. |
| [#1403](https://github.com/antirez/ds4/pull/1403) | open | **not-applied** | 2026-12-13T15:51 | `674c477b7b88` | Cache Qwen4-35B decode weights and routed experts on CUDA | Opt-in CUDA residency. See Qwen ledger. |
| [#1404](https://github.com/antirez/ds4/pull/1404) | open | **not-applied** | 2026-12-13T15:51 | `835c39da81e8` | Allow CUDA SSD expert caching on small discrete GPUs | Applies cleanly to Edge. See Engine-wide ledger. |
| [#614](https://github.com/antirez/ds4/pull/614) | closed without merge | **not-applied** | 2026-12-13T14:53 | `b388b8cc3ca6` | Fix Laguna KV ring commits for oversized prefills | Laguna-specific KV ring fix. |
| [#1405](https://github.com/antirez/ds4/pull/1405) | open | **not-applied** | 2026-12-13T07:27 | `dec2289953ea` | README: fix typos | Documentation only. Patch conflicts with Edge README. |
| [#1388](https://github.com/antirez/ds4/pull/1388) | open | **not-applied** | 2026-12-13T04:35 | `e0a02f8b82f9` | Metal: prune DeepSeek V4.1 causal top-512 block sorting on M3 Ultra | Applies cleanly to Edge. See DeepSeek ledger. |
| [#1387](https://github.com/antirez/ds4/pull/1387) | open | **not-applied** | 2026-12-13T04:34 | `c1b4719e1c3c` | Metal: reuse DeepSeek V4.1 indexer keys across 16 queries on M3 Ultra | Metal shader patch conflicts. See DeepSeek ledger. |
| [#1384](https://github.com/antirez/ds4/pull/1384) | open | **not-applied** | 2026-12-13T04:34 | `0e37fd7e78c1` | Metal: share selected KV across 16 heads in DeepSeek V4.1 prefill on M3 Ultra | Applies cleanly to Edge. See DeepSeek ledger. |
| [#1291](https://github.com/antirez/ds4/pull/1291) | open | **not-applied** | 2026-12-13T04:17 | `7da766a68dcc` | Add IQ1_M as a routed-expert tensor type | Routed-expert format addition. Patch conflicts. |
| [#752](https://github.com/antirez/ds4/pull/752) | closed without merge | **not-applied** | 2026-12-12T17:23 | `54c8e2e72fc4` | server: resolve Responses response ids to KV prefixes | Edge rejects persisted response IDs. See Engine-wide ledger. |
| [#1402](https://github.com/antirez/ds4/pull/1402) | open | **not-applied** | 2026-12-12T13:13 | `aabddc13e28c` | Metal: specialize resident Qwen4 Q8 MoE decode on M4 Max | Applies cleanly to Edge. See Qwen ledger. |
| [#1194](https://github.com/antirez/ds4/pull/1194) | closed without merge | **not-applied** | 2026-12-12T03:57 | `9d792dd5d59d` | responses: heal the forked live checkpoint on a token-mismatch miss | Compare stale checkpoint handling against Edge’s deeper text checkpoint selection. |
| [#1401](https://github.com/antirez/ds4/pull/1401) | open | **not-applied** | 2026-12-11T22:20 | `4d3f7a096000` | Allow native-agent benchmarks to omit the live clock | Optional fixed prompt input for agent benchmarks. |
| [#987](https://github.com/antirez/ds4/pull/987) | open | **not-applied** | 2026-12-10T09:06 | `9b24479f4f9a` | Introduce welcome screen with DwarfStar logo | CLI presentation change. |
| [#1400](https://github.com/antirez/ds4/pull/1400) | open | **not-applied** | 2026-12-09T21:11 | `5505d1d7d904` | Report per-round decode duration in agent traces | Native-agent trace timing. Edge server dashboard tracks a separate path. |
| [#741](https://github.com/antirez/ds4/pull/741) | closed without merge | **not-applied** | 2026-12-09T13:57 | `1a7dc0ad4da3` | quantizer: reject non-finite source tensors | Quantizer input check applies cleanly to Edge. |
| [#740](https://github.com/antirez/ds4/pull/740) | closed without merge | **not-applied** | 2026-12-09T13:57 | `3a9a60293355` | cuda: sanitize non-finite router scores | CUDA router numeric guards. Patch conflicts. |
| [#739](https://github.com/antirez/ds4/pull/739) | closed without merge | **not-applied** | 2026-12-09T13:57 | `05632d23ba8c` | cuda: retain routed experts in bounded cache | Pinned CUDA has a selected-expert cache. This persistent arena patch conflicts. See DeepSeek ledger. |
| [#738](https://github.com/antirez/ds4/pull/738) | closed without merge | **not-applied** | 2026-12-09T13:57 | `e74749075f57` | cuda: overlap streamed expert uploads with compute | Pinned CUDA already overlaps selected-expert uploads on a separate stream. Exact patch conflicts. |
| [#737](https://github.com/antirez/ds4/pull/737) | closed without merge | **not-applied** | 2026-12-09T13:57 | `283806d25303` | cuda: refuse unsafe host fallback during SSD streaming | Pinned CUDA already refuses SSD host-pointer fallback in the weight resolver. Exact patch conflicts. |

### Older open optimization PRs

These selected candidates were last updated before 9 December UTC.

3 PRs (3 open). Integration totals are 3 not-applied.

| PR | GitHub | Integration | Updated (UTC) | Head | Title | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [#1397](https://github.com/antirez/ds4/pull/1397) | open | **not-applied** | 2026-12-07T19:11 | `a464c46fa24a` | Reduce expert reads and halve KV cache memory for Ergo SSD streaming | Targets the upstream Ergo branch. See Other families ledger. |
| [#1385](https://github.com/antirez/ds4/pull/1385) | open | **not-applied** | 2026-12-04T04:45 | `5aaf9dc8f612` | Metal: tune DeepSeek V4.1 IQ2 prefill tiles on M3 Ultra | Applies cleanly to Edge. See DeepSeek ledger. |
| [#1383](https://github.com/antirez/ds4/pull/1383) | open | **not-applied** | 2026-12-03T22:53 | `2d1d4df770b4` | Pack DeepSeek V4.1 Metal candidate masks | Conflicts with Edge graph code. See DeepSeek ledger. |

### Recipe head pins

The live heads for [#1328](https://github.com/antirez/ds4/pull/1328),
[#1322](https://github.com/antirez/ds4/pull/1322),
[#1323](https://github.com/antirez/ds4/pull/1323), and
[#1343](https://github.com/antirez/ds4/pull/1343) match their recipe pins.
All four are open and **merge-local**. The live head for
[#1312](https://github.com/antirez/ds4/pull/1312) also matches its pin.
It is closed without merge and **partial-local**. The pinned base contains
the [#1399](https://github.com/antirez/ds4/pull/1399) ROCm BF16 fix through
`807d81ac`. GitHub records its merge on 8 December, outside the rolling week.

### Performance ledger

All figures and correctness results here are PR-reported. This review ran no
builds, model tests or benchmarks.

#### DeepSeek V4 / V4.1

- [#1384](https://github.com/antirez/ds4/pull/1384),
  [#1387](https://github.com/antirez/ds4/pull/1387) and
  [#1388](https://github.com/antirez/ds4/pull/1388) (open) address indexed
  attention, indexer key reuse and causal top-512 selection. On M3 Ultra
  512 GiB Metal, V4.1 Flash 1017 IQ2_XXS/Q2_K, the shared 256 Ki matrix
  reports 743.39 tok/s baseline prefill and 762.76, 754.04 and 753.32 tok/s
  individually. Separately, all matrix builds matched frontier logits
  bitwise. Repeat the combined run on Edge and 1214, including shorter
  contexts. #1387 needs a Metal shader context adjustment on Edge.
- [#1385](https://github.com/antirez/ds4/pull/1385) (open), same M3 Ultra,
  Metal and 1017 quantization, reports prefill 753.14 → 766.54 tok/s at
  128 Ki and bitwise frontier logits at 32, 64 and 128 Ki. Repeat on 1214
  and check resident and SSD dispatch.
- [#1383](https://github.com/antirez/ds4/pull/1383) (open), same M3 Ultra,
  Metal and 1017 quantization, reports dense → packed context allocation
  of 9,248 → 8,752 MiB at 128 Ki and 15,400 → 12,920 MiB at 640 Ki.
  The 640 Ki test used 32 Ki input. Frontier logits matched at the
  reported shorter positions. Validate Edge's mask and carry paths and
  measure a long actual prefill.
- [#1378](https://github.com/antirez/ds4/pull/1378) and stacked
  [#1379](https://github.com/antirez/ds4/pull/1379) (open), DGX Spark CUDA,
  V4.1 Flash 1017 IQ2_XXS/Q2_K SSD plus DSpark. At four sessions the
  copy-with-edit wall time was 375.5 s on the DSpark-off base, 307.5 s
  with batched DSpark, and 273.1 s with history lookup added. On mixed
  prompts, lookup reduced output throughput from 3.16 to 2.96 tok/s.
  The PRs report greedy parity and cancellation checks. Measure mixed
  workloads under Edge's scheduler and separate the prefill quantum
  change from the speculation gains.
- [#739](https://github.com/antirez/ds4/pull/739) (closed without merge),
  RTX 4060 Ti 16 GiB CUDA, V4 Flash 0731 IQ2_XXS SSD, cites integration
  branch decode of about 1.9 tok/s with compact streaming and 4.96–5.81
  tok/s across persistent/direct-cache variants. The author build-checked
  the isolated branch. A comparison against the current pinned CUDA
  cache remains outstanding.

#### Qwen

- [#1402](https://github.com/antirez/ds4/pull/1402) (open), resident
  Qwen4-35B-A3B Q8_0 on M4 Max Metal, reports benchmark decode of
  58.75 → 62.05 tok/s and coding prompts with MTP at 78.31 → 86.85
  tok/s. Incremental prefill was 845.74 → 841.45 tok/s. Completion hashes
  and short target/draft logits matched. Validate on Edge with repeated
  M4 Max runs, including SSD dispatch and ordinary decode.
- [#1403](https://github.com/antirez/ds4/pull/1403) (open), RTX 3060 Ti
  8 GiB CUDA, Qwen4-35B Q4_K routed/BF16, reports prose decode of
  2.34 → 28.20 tok/s and code decode of 2.35 → 22.35 tok/s with the
  opt-in VRAM cache. Rates used 64 teacher-forced tokens at a 2K
  frontier. The PR reports bitwise logit parity and matching greedy
  output with MTP both off and on. Repeat with longer free generation,
  additional VRAM sizes and server-side coverage if extending it there.
- [#1411](https://github.com/antirez/ds4/pull/1411) (open), DGX Spark
  CUDA, Qwen4-35B Q4_K routed/BF16, reports graphs off → on at
  41.12 → 42.09 tok/s for a sampled long-context prompt, and
  44.34 → 43.86 tok/s with depth 3 forced on the copy prompt. Output
  matched between graph settings. Recheck snapshot restoration and
  variant saturation after adapting the patch to Edge.
- [#1377](https://github.com/antirez/ds4/pull/1377) (open), Qwen3.8
  Flash Next Q2 on an M1 Max 64 GiB, reports Metal macOS → Vulkan Linux
  at 8K prefill of 268.6 → 362.6 tok/s and decode of 26.1 → 35.6 tok/s.
  This compares complete OS/backend configurations. Edge exposes no
  Vulkan target, and GitHub denied the patch download. Review source and
  reproduce backend parity before considering the new build target.

#### GLM and other families

- [#1397](https://github.com/antirez/ds4/pull/1397) (open against
  `ergo`), M1 Max 64 GiB Metal, Ergo IQ2_XXS/Q2_K SSD, reports
  0.19 → 0.32 tok/s decode, 209.45 → 164.50 GiB expert reads and
  1.94 → 0.97 GiB GPU KV allocation in one 12-token decode run.
  The PR reports Metal tests for routing, rewind and snapshot restore.
  Revisit with a longer run and CUDA/ROCm validation if adopting Ergo.

#### Engine-wide

- [#1410](https://github.com/antirez/ds4/pull/1410) (open) is the
  highest-priority correctness candidate. Both Edge discard sites still
  delete the loaded disk checkpoint on interrupted sync. The patch
  applies cleanly. On M5 Max with Qwen4-35B Q8, the author reports deletion
  before the fix and retention after it in two runs each, plus successful
  reuse and matching greedy output. Verify cancellation after a disk
  hit in both cold-prefix and final sync, and verify that genuine
  prefill failures still discard their checkpoint.
- [#1408](https://github.com/antirez/ds4/pull/1408) (open) adds
  llama-server-style timings and reasoning-token usage. Edge's Responses
  serialization still emits zero reasoning tokens. The author reports
  full tests on M3 Ultra Metal with V4 Flash 0731 Q2 and live token-count
  checks. Adapt to Edge's existing per-request metrics and verify
  buffered and streaming responses under scheduler contention.
- [#752](https://github.com/antirez/ds4/pull/752) (closed without merge)
  reports host ingress of 4.86 → 0.50 ms in a paired, token-only
  growing-history benchmark with the V4 Flash tokenizer. Real inference
  latency is unmeasured. Edge still rejects non-null
  `previous_response_id`. Adoption would require revisiting checkpoint
  retention and exercising restart and streaming delivery.
- [#1404](https://github.com/antirez/ds4/pull/1404) (open) is a CUDA
  capacity fix. On an RTX 3060 Ti 8 GiB the author's cache fixture fails
  on the base and passes with the change for IQ2_XXS/Q2_K, Q4_K and
  MXFP4. The optional owned-MMQ probe exceeded tolerance. Reproduce
  both outcomes and test a full checkpoint before adopting it.

### Follow-up priority

Review #1410 first for disk-cache correctness. For Apple performance,
#1402 offers the smallest Qwen4 change, and #1384/#1385 are the cleanest
DeepSeek Metal patches to measure on 1214. On small CUDA cards, review
#1404 for SSD cache admission and benchmark #1403 as a separate opt-in
feature. #1408 and the smaller #1400/#1401 agent diagnostics are useful
for measuring Edge runs.

## 9 December 2026 Edge update

`update-807d81ac` integrates upstream `807d81ac` into Edge from `1d024d40`.
Upstream updated Qwen4 n-gram reads, sampled MTP, and Metal, CUDA and ROCm
kernels. It also closes imported Qwen assistant turns once and exposes the
`--perplexity-file` scorer.
[Upstream changes](https://github.com/antirez/ds4/compare/83356ca9...807d81ac)

| Steps | Replay decision |
| --- | --- |
| 0001 | Kept both the upstream prompt-prefix and local tokenizer fixture build dependencies, plus upstream ROCm grouped-attention parity and Edge's Metal attention-path coverage. The MTP prefill reference now passes the Edge MoE helper its non-deferred mode. |
| 0002 | Reapplied the same pinned #1328 range unmodified. Its resulting tree matched the three-way replay. |
| 0003–0019 | Replayed all remaining fixes and features in order, including V4.1 decode, Metal shader repairs, native embeddings, vision and KV reuse, prompt ordering, scheduler and dashboard. |

All five tracked PR head pins match the fetched refs. The table below records
the 8 December GitHub status snapshot. The retained fix mappings remain in
[LOCAL_FIXES.md](LOCAL_FIXES.md).

The rebuilt source matched the reviewed Edge tree. The model-free maintenance,
Qwen n-gram and MTP policy, prompt-prefix, and CLI checks passed. The Qwen
Metal kernel and synthetic SSD expert and reuse tests passed on the M5 Max.
The MTP prefill test built successfully. Full-model parity and throughput, CUDA
and ROCm, and distributed runtime checks remain unverified.

## 8 December 2026 Edge rebase

Edge was rebased from `25af7254` onto upstream `83356ca9`. The base includes
Qwen4-35B-A3B (`279e37a4`), Qwen Metal n-gram overlap (`94d3cb0a`), and V4.1
SSD read-ahead and shared-expert overlap (`a6463583`, `3df94e10`).
[Upstream changes](https://github.com/antirez/ds4/compare/b3f50180...83356ca9)

| PR | GitHub state | Edge integration | Audited head |
| --- | --- | --- | --- |
| [#1328](https://github.com/antirez/ds4/pull/1328) | Open | merge-local. Full range, including returning SSD expert reservations on failure and waiting for command completion before retiring cache marks. | `2d48e3b7e165` |
| [#1322](https://github.com/antirez/ds4/pull/1322) | Open | merge-local. Retained pre-image text checkpoint fallback. | `15b721628e9c` |
| [#1323](https://github.com/antirez/ds4/pull/1323) | Open | merge-local. Retained last-user cold-store anchor. | `78ec082e4b57` |
| [#1312](https://github.com/antirez/ds4/pull/1312) | Closed without merge | partial-local. Kept the local gate with the latest model-free policy and compact-dispatch checks. The PR's Metal runtime checks remain separate. | `c8a953899fea` |
| [#1343](https://github.com/antirez/ds4/pull/1343) | Open | merge-local. Retained image-conditioned disk checkpoints and image identity checks. | `fffc283ef093` |

| Step | Rebase decision |
| --- | --- |
| 0001 | Retained the experimental bundle and local fixes. Kept upstream's token-ID-ranked Qwen4 tokenizer and the existing merge-table tokenizer. Retired redundant Qwen MTP boundary calls and tail copies, plus two kernel tests that were byte-identical to upstream's. |
| 0002 | Advanced #1328 to the current head. |
| 0003–0004 | Kept pre-image text reuse and last-user anchoring. Their fallbacks still apply when a full image checkpoint is unavailable. |
| 0005 | Retained queued V4.1 decode and logits alongside upstream's SSD-specific overlap. |
| 0006 | Kept the existing model-free gate and added tokenizer, KV, and policy coverage. |
| 0007 | Kept the Metal shader repairs and restored the upstream IQ2_XXS projection used by the merged runtime. |
| 0008–0009 | Retained native embeddings and the vision batch client. The client is now tracked on Edge. |
| 0010–0012 | Retained the scheduler, image-conditioned checkpoints, and preference for deeper text checkpoints. |
| 0013–0014 | Kept stable tool sorting and ordered system/developer turns. Updated the Qwen4-35B renderer to preserve literal chat markers and append a live tool tail after the existing end token. |
| 0015–0018 | Kept prefill rotation, caps and defaults, exclusive scheduling and request logging, and the performance dashboard. |
| 0019 | Added the tracked Edge documentation and ignore entries to the recipe and matched the vision client's executable bit. |

The model-free server, tokenizer, session-state, KV, and Qwen policy checks
passed during the rebase. The Metal SSD fixture exposed an IQ2_XXS
shader export that the previous Edge tree also lacked. Step 0007 restores
the upstream shader with Edge's slot mapping. The shader repair has no
runtime result. No new performance figures were collected.

## 2 December 2026 image KV integration

[PR #1343](https://github.com/antirez/ds4/pull/1343) is **open** on GitHub at
`fffc283ef0931743c2b35b0bd268f10a869c2ecb` and **merge-local** in recipe step 0011.
The adaptation checks disk image checkpoints ahead of the local text
snapshot, preserves scheduled model access and validates image identities
before loading. It also handles Qwen vision wrappers and lifts the live
text matcher's 16-image cap to the server's existing image limit.

The PR reports a GLM Metal restart replay with 3,625 of 3,639 tokens
reused. Local model-free tests cover image identity round trips, different
images, marker stability, and partial image boundaries. Swift/Qwen restart
timing remains unmeasured locally.

## 24 November 2026 targeted follow-up

Reviewed the current Qwen/vision leads and the new Qwen decode profiling issue.
The local checkout remains pinned to `origin/main` at
`b3f50180ec2c7324892be1f50bc83555ccb8d5e7`; a network `git ls-remote` check
could not resolve GitHub, so a newer upstream main SHA could not be confirmed.
The GitHub pages still show #1343, #1344 and #1345 open. No recipe code or pins
were changed, and no tests or builds were run.

- [#1343](https://github.com/antirez/ds4/pull/1343) is the strongest new
  ds4-vision candidate. Its M5 Max GLM vision run reports 2,540–3,632 of about
  3,600 prompt tokens reused after restart, with answers matching the right
  images. This is a concrete repeated-prefill reduction, but Qwen, DeepSeek
  vision and TP are explicitly untested. Its image-identity disk format and
  live-cache changes overlap local #1322/#1323 adaptations and the local
  multimodal safeguards; adapt and review those interactions before importing.
- [#1344](https://github.com/antirez/ds4/pull/1344) addresses the Qwen image
  LRU limit, but its 123.3 s → 0.4 s example changes `--ctx` from 32768 to
  393216 and was run in a fork containing #1343 too. The cache budget reaches
  6.2 GiB in that example. That result does not isolate #1344 or justify the
  memory cost as a default; defer pending same-context measurements and a
  bounded policy.
- [Issue #1365](https://github.com/antirez/ds4/issues/1365) adds an M5 Max
  Qwen3.8 per-kernel decode profile, but no implementation patch. The issue
  estimates limited bandwidth headroom, finds dense GEMVs near bandwidth
  saturation, and reports forced MTP depth 3 slower than auto at temperature
  1. The n-gram proposal remains simulation-only; no new code candidate.
- [#1345](https://github.com/antirez/ds4/pull/1345) targets V4.1 resumable
  prefill checkpoints rather than Qwen or vision. Its cache-reuse opportunity
  is plausible but it is not a kernel-performance result; defer from this
  focused pass.

Next candidate to revisit: #1343, after reconciling its checkpoint identity
format with the local image-cache adaptations. #1344 is not ready for import.

## 23 November 2026 targeted follow-up

Checked current GitHub pages for the highest-value Qwen Metal and vision
candidates, then rebuilt the active eight-step recipe offline to inspect the
actual target tree (`797c6029f85b90ce06241571db74082ce92138cd`). This is a
targeted update to the 19 November inventory, not a refresh of every PR head.

The user's `git fetch -a -p` pruned several `origin/pr/*` topic branches, but
`origin/main` stayed at `b3f50180ec2c7324892be1f50bc83555ccb8d5e7`. Topic-branch
deletion is not PR closure: GitHub still lists #1154, #1175, #1278, #1286,
#1322, #1323 and #1328 as open. #1056 and #1147 are merged. No upstream rebase
is indicated by this fetch.

| PR / issue | GitHub now | Local state and decision |
| --- | --- | --- |
| [#1184](https://github.com/antirez/ds4/pull/1184) | **closed 19 November, withdrawn by author; not merged** | Selective M4 Qwen gates are already present in the active recipe tree (including MXFP4 specialization, Q4_K decode dispatch, HC reuse and MoE tile policies), but the current tree has since diverged and also includes newer M6/legacy tuning. The remaining PR hunks do not apply cleanly; do not replay the withdrawn three-commit head over them. Keep #1184 as partially represented and revisit the remaining M4 gates with runtime validation on M4. Independent M5 testing was flat. Performance evidence below. |
| [#1343](https://github.com/antirez/ds4/pull/1343) | **open** | Still absent as a full image-identity disk-cache path. The local #1322 adaptation only enables cache use for image requests; it does not persist/reload image-conditioned checkpoints. PR evidence shows thousands of prompt tokens reused after restart, a request-latency opportunity rather than a kernel-throughput result. Reconcile image identity, nonce normalization and local cache safeguards before importing. |
| [#1344](https://github.com/antirez/ds4/pull/1344) | **open** | Still absent. Addresses Qwen/GLM vision re-encoding after the current small RAM cache evicts conversation images. The PR's very large cache budget is ctx-dependent (576 MiB at default context, 1.6 GiB at 100K in its example); reported latency also changes context between A/B, so size and speed benefit are not isolated. Require same-context A/B plus memory-pressure and multi-session checks. |
| [#1278](https://github.com/antirez/ds4/pull/1278) | **open; its `origin/pr/1278` branch was pruned** | **partial-local:** added an image-only batch client as recipe step 9. It omits #1276 per-image budget fields and #1277 video handling to match the current server parser; its 1024-token/image estimate only sizes request packs. The persistent disk cache remains absent. Performance evidence below. |
| [issue #1365](https://github.com/antirez/ds4/issues/1365) | **open issue, not a PR** | New M5 Max Qwen3.8 decode profiling, not an available patch. Forced MTP depth 3 is −2.5% at temperature 1, while auto is +5% on a small synthetic sample. Concurrent weight prefetch tested negative. Treat n-gram speculation as a +5–10% simulation estimate only; the author has not proposed code. Performance evidence below. |

### Performance follow-up

- [#1184](https://github.com/antirez/ds4/pull/1184) — **closed / M4-only candidate**;
  PR-reported M4 Max mean across 2K–64K: Qwen Q4 decode +9.9% and prefill
  +9.1%; Qwen Q2 decode +7.3% and prefill +10.8%; V4 Flash 0731 decode
  +2.7%. The withdrawn series is not a clean local import; hardware validation
  on M4 is still needed. An independent M5 Qwen run measured −0.09%, within
  noise, so do not generalize the gain beyond M4.
- [#1278](https://github.com/antirez/ds4/pull/1278) — **open / partial-local**;
  PR-reported image workflow: about 40 s/image with one image per request
  versus 2.7 s/image with 24 images per request (about 15× higher per-image
  throughput). Model, hardware and quantization were not specified in this
  result. It measures request batching, not the persistent image-cache code;
  reproduce on the target vision model and compare output quality before
  treating the rate as expected locally.
- [issue #1365](https://github.com/antirez/ds4/issues/1365) — **open issue,
  profiling only**; M5 Max, third-party mixed Q8/Q4 Qwen3.8 quant, 1K context.
  At temp 1, auto MTP reports +5% and forced depth 3 −2.5% over no MTP from
  four synthetic prompts (pooled n=14). The proposed n-gram drafter's +5–10%
  is simulation-only; no patch or real implementation benchmark exists.

The image-only #1278 batch client is now the final recipe step; the disk-cache
engine changes remain unimported. No engine files were changed. The remaining
performance candidate is reconciling #1184 Qwen M4 gates that are not yet represented;
several are already present in the recipe tree, while the remaining hunks conflict
with newer tuning. Revisit with M4 runtime validation. Keep the #1278 batch-client throughput claim separate from the
persistent-cache benefit. #1343 is a correctness-backed repeated-request/restart
latency opportunity; #1344 needs controlled memory and same-context timing
before adoption. The user's fetch confirms the pinned `origin/main`; no tests
or builds were run for this import while the engine is running.

## 19 November 2026 live review

Reviewed GitHub metadata, PR bodies, file diffs and available comments on
19 November 2026 (Australia/Sydney). Upstream `main` remains
`b3f50180ec2c7324892be1f50bc83555ccb8d5e7`, identical to the active recipe base:
**no upstream rebase is needed**. This review changes documentation only; no
candidate was imported, no recipe pin changed and no upstream PR state changed.

Coverage: all 16 distinct PR heads explicitly pinned by the active and
31 October recipes, plus the three additional locally integrated/partially
integrated PRs in the status inventory (#1153, #1185, #1284). The 100 most recently
updated PRs cover the period since the 9 November recipe base audit; relevant
new correctness and optimization candidates were inspected separately. This is
not a claim to have reviewed every historical unintegrated PR or every old PR
comment. Current GitHub state is separate from local code presence. Earlier
sections below remain dated historical snapshots.

### Previously integrated PR head checks

| PR | GitHub now | Local integration now | Head / assessment |
| --- | --- | --- | --- |
| [#1328](https://github.com/antirez/ds4/pull/1328) | open | **partial-local** | Pinned `fcbd38ff2f10`; current `2d48e3b7e165`. One missing commit: return failed-load reservations across ordinary and handshake paths, wait for actual command-buffer completion before retiring in-flight marks, detect lost slots and fall back safely. Recommend updating after resolving the baseline shader-test failure. Performance: ledger below. |
| [#1312](https://github.com/antirez/ds4/pull/1312) | closed, not merged | **partial-local** | Pinned `eb2e95548a13`; current `c8a953899fea`. Closed voluntarily on 15 November, not rejected on a demonstrated defect. Latest gate adds Linux/Qwen memory and MTP/device-policy tests, eight Metal tests and compact-dispatch scanning. Retain the local gate; adapt useful coverage additions. |
| [#1212](https://github.com/antirez/ds4/pull/1212) | open | **merge-local** | Old `a05decc495c8`; current `5cc8f274762a`. Rebased onto current main, same functional fix, standalone fixture replaced by in-server tests. Local generalized recorder already sets `token_text_disk_key = qwen_chat_replays_reasoning && !visible_continuation`. No new production fix to import; optional test refresh. |
| [#1056](https://github.com/antirez/ds4/pull/1056) | merged 3 November | **upstream** | Old tracked `8d543ecc9560`; current `9eb4a12f2534` is an ancestor of current main (GitHub compare: behind 74, ahead 0, no file diff). Do not import its 153-commit old-to-new comparison: that includes upstream history. Local reconciliations remain relevant. Performance: ledger below. |
| [#1147](https://github.com/antirez/ds4/pull/1147) | merged 3 November | **upstream** | Head unchanged `7172b249a8bb`; no PR-head update. |
| [#1059](https://github.com/antirez/ds4/pull/1059) | open | **merge-local** | Unchanged `0e4d448b1fd2`. |
| [#1153](https://github.com/antirez/ds4/pull/1153) | open | **merge-local** | Unchanged `ca9df3af2735`. |
| [#1154](https://github.com/antirez/ds4/pull/1154) | open | **upstream** | Unchanged `a3f3744c3299`; already present in the audited base. |
| [#1156](https://github.com/antirez/ds4/pull/1156) | open | **merge-local** | Unchanged `f63ae1d8b691`; carried by archived recipe provenance. |
| [#1169](https://github.com/antirez/ds4/pull/1169) | open | **merge-local** | Unchanged `83b3e88ab81b`. |
| [#1175](https://github.com/antirez/ds4/pull/1175) | open | **merge-local** | Unchanged `4e113c7a742b`. |
| [#1177](https://github.com/antirez/ds4/pull/1177) | open | **merge-local** | Unchanged `71268a1e988b`. |
| [#1185](https://github.com/antirez/ds4/pull/1185) | open | **partial-local** | Unchanged `777f4e30624e`; prior incomplete integration is not resolved by a new head. |
| [#1200](https://github.com/antirez/ds4/pull/1200) | open | **merge-local** | Unchanged `06d48c0dcff4`. |
| [#1206](https://github.com/antirez/ds4/pull/1206) | open | **merge-local** | Unchanged `c7a0d8aac82a`. |
| [#1284](https://github.com/antirez/ds4/pull/1284) | open | **partial-local** | Unchanged `138cb394cbba`; retain the existing compatibility warning. |
| [#1286](https://github.com/antirez/ds4/pull/1286) | open | **merge-local** | Unchanged `ecfa7a1e060e`. |
| [#1322](https://github.com/antirez/ds4/pull/1322) | open | **merge-local** | Unchanged `15b721628e9c`. |
| [#1323](https://github.com/antirez/ds4/pull/1323) | open | **merge-local** | Unchanged `78ec082e4b57`; related checkpoint fixes below are separate PRs. |

19 PRs: upstream 3, merge-local 12, partial-local 4. Four heads changed;
only #1328 introduces a clearly missing production follow-up among those four.
#1312 has useful missing test coverage; #1212 is a functional equivalent;
#1056 is already upstream.

### Recent candidate validity and need

All PRs in this table are GitHub-open at review time. Integration labels refer
to the complete candidate, not loosely related code. Performance evidence is
kept in the model-grouped ledger below.

| PR / current head | Local integration | Verdict and remaining work |
| --- | --- | --- |
| [#1357](https://github.com/antirez/ds4/pull/1357) `4c7ff6897a8e` | **not-applied** | **High priority, valid.** Undefined Huffman tables, oversubscribed codes and unchecked bit requests remain in the local decoder; local TP timeout statics and volatile Metal stop flag also match the reported races. Applies cleanly. Independent malformed-JPEG regression fails on the local baseline and passes with the patch. IDCT widening bounds corrupt-input arithmetic. This does not fix the separate luma out-of-bounds issue assigned to #1112. |
| [#1355](https://github.com/antirez/ds4/pull/1355) `5f38c1d9737a` | **not-applied** | **High priority, valid.** Final parser can identify quoted markers as plain text after live streaming has withheld the tail. Existing local parser-recovery fixes do not close this wire-projection gap. Tests reproduce 81 failures locally; all server tests pass with the candidate. Small context adaptation needed at the test insertion. |
| [#1358](https://github.com/antirez/ds4/pull/1358) `dcf77c4c934e` | **not-applied** | **Recommended for disk-cache deployments.** Local store does fflush/close/rename without fsync. Pre-rename file barriers and failure cleanup are sound by inspection and apply cleanly. Protects kernel/power-loss durability, not a normal process-crash regression. No payload checksum, directory durability or trailer-update atomicity is added. Measure synchronous store latency; fault-injection and Linux validation remain outstanding. |
| [#1346](https://github.com/antirez/ds4/pull/1346) `8461f5bdeeaf` | **not-applied** | **Recommended for DeepSeek, with cache migration.** Current splitter treats non-ASCII punctuation as letters and misses staged HF split boundaries. Adapted isolated build passes all 241 supplied vectors. Preserve local length-bounded `bpe_tokenize_span` from the tokenizer work; do not overwrite it with the PR's strlen-only entry point. New Unicode tables can still differ from HF on newer/unassigned codepoints. Validate real-model fixtures and invalidate/rebuild affected old DeepSeek disk checkpoints when deploying. |
| [#1020](https://github.com/antirez/ds4/pull/1020) `9cbf7e590c31` | **not-applied** | **Useful companion, incomplete migration protection.** Hashes vocab/merges and behavioral probes before accepting stamped checkpoints. Existing unstamped files remain trusted, and finite probes cannot detect every tokenizer change; current probes do not explicitly cover all #1346 seams. Add those probes and an explicit legacy-cache policy before relying on it for tokenizer migration. |
| [#1125](https://github.com/antirez/ds4/pull/1125) `6c41f9bbf9c9` | **not-applied** | **High-priority cache correctness follow-up.** Local global prune can repeatedly select an in-flight entry that clear_entry refuses to remove; error paths also lose reservations. Addresses more paths than #1328. Reconcile both patches together rather than stacking overlapping cleanup helpers. PR-reported normal-load parity is not fault-injection proof. |
| [#1345](https://github.com/antirez/ds4/pull/1345) `dce4fb116245` | **not-applied** | **Recommended for V4.1 continued checkpoints.** Current session sync clears checkpoint_valid before chunk callbacks, so intermediate stores cannot stage valid payloads. Computing boundary logits makes nondeferred layer-major chunks saveable. Costs extra output-head evaluations for listeners; benchmark long prefill and store cadence, and check error handling. |
| [#1342](https://github.com/antirez/ds4/pull/1342) `88ac7a15fd91` | **partial-local** | **Do not import wholesale.** Local `ds4_kvstore_continued_store_target` already uses the same step-bucket comparison. Review the separate disk-hit frontier seeding and add targeted coverage if missing. It does not replace #1345. |
| [#1340](https://github.com/antirez/ds4/pull/1340) `702d273fdba8` | **not-applied** | **Low need here.** Its fixed default-interval alignment addresses the modulo predicate already replaced locally by bucket crossing. Prefer the general rule over changing a default merely to fit today's chunk sizes. |
| [#1347](https://github.com/antirez/ds4/pull/1347) `2f0a0aaed55d` | **not-applied** | **Optional measured tuning.** Changes keepalive default from 1000 to 250 ms; same effect is already available through DS4_METAL_QUEUE_KEEPALIVE_MS. Pair with #1357's atomic stop fix; measure idle latency/power on the deployment machine. |
| [#1343](https://github.com/antirez/ds4/pull/1343) `fffc283ef093` | **not-applied** | **Useful if vision sessions must survive restart/eviction.** Current tree only persists text before the first image (#1322), not full image KV identities. Candidate extends format and keying; carefully reconcile local visible keys, nonce normalization and multimodal safeguards. Needs real-model restart/changed-image tests. |
| [#1344](https://github.com/antirez/ds4/pull/1344) `481e07c4c7e2` | **not-applied** | **Useful for image-heavy sessions.** Local cache remains 32 entries/128 MiB. Context/session-sized budget prevents repeated re-encoding but may grow to GiB; validate admission memory and multiple sessions. The reported A/B changes ctx and includes #1343, so it is not an isolated benchmark. |

### Performance ledger additions and reassessment

All speed numbers below are **PR-reported, not independently reproduced here**.
Independent correctness checks are recorded separately afterward. Gains against
different bases, models and hardware must not be added together.

#### DeepSeek / V4

- [#1261](https://github.com/antirez/ds4/pull/1261), open / **partial-local**:
  M5 Ultra 256 GiB, V4.1 1017 IQ2_XXS-Q2_K, resident Metal: reported
  27.4 -> 38.0 t/s at 4K, versus per-layer drains; later Engram refinements
  add roughly 1-2% in specific workloads. **The large headline is not a new
  available gain for this tree**: queued decode and per-layer flush already
  exist locally, including a second Engram buffer for whole-token scheduling
  and batched row buffers. The generic scalar path still drains at layer 13.
  Assess only the missing Engram scheduling delta with local A/B and parity.
- [#1262](https://github.com/antirez/ds4/pull/1262), open / **partial-local**:
  M5 Ultra 256 GiB, V4.1 1017 IQ2, resident Metal: 1M-context decode
  19.09 -> 27.14 t/s on a #1261 baseline; 4K unchanged. Local top-512 prefix
  merging already exists, as do other candidate-scoring optimizations, but
  the PR's compact candidate-row list is absent. Candidate for long-context
  work; establish the missing delta and test ties, restored sessions,
  copied-row paths and SSD/TP exclusions. No claim of the full reported gain.
- [#1345](https://github.com/antirez/ds4/pull/1345) and
  [#1342](https://github.com/antirez/ds4/pull/1342): checkpoint reuse can avoid
  repeated prefill; this is request-latency improvement, not faster kernels.
  #1342 reports a V4 Flash stateless 32.9K history reducing the repeated suffix
  from 12.4K tokens to 135 tokens / 0.6 s; hardware/quantization are unspecified
  in that PR body. The bucket predicate already exists here; saveable V4.1
  boundaries still need #1345 and local measurement.
- [#1339](https://github.com/antirez/ds4/pull/1339), open / **not-applied**:
  Strix Halo gfx1151 128 GB, ROCm 7.14, V4 Flash 0731 mixed Q2/IQ2:
  reported +58-73% prefill at 2K-16K, decode unchanged, against main plus
  a required ROCm build fix. Relevant only for that backend; parity/quality
  evidence is PR-reported. Local ROCm compilation and hardware tests pending.

#### Qwen

- [#1328](https://github.com/antirez/ds4/pull/1328), open / **partial-local**:
  M4 Pro 48 GB, Qwen3.8 Q2 SSD, main `b3f5018` baseline: 4K decode
  17.4-18.2 -> 19.5-19.7 t/s, steady 18.7-19.5 -> 20.6-20.9;
  2K-16K sweep mean 15.8 -> 16.0, MTP roughly neutral. These describe the
  overall PR already mostly integrated here, **not an incremental speed
  claim for the missing cleanup/completion commit**. Need local updated
  synthetic parity, failure recovery and model/hardware timings.
- [#1056](https://github.com/antirez/ds4/pull/1056), merged / **upstream**:
  comments report M4 Max 64 GB, Qwen Q2 resident, `8d543ec` versus old main
  `fc80bd6`: median +8.1% generation / +1.4% prefill. Already part of the
  upstream/local lineage, not a new gain. `DS4_QWEN4_MTP_PREFILL=auto`
  improved combined wall time 4.7% versus `on` across three requests on that
  machine, but one high-acceptance request was 2.4% slower. Current upstream
  already includes later MTP work; remeasure rather than importing old tuning.
- [#1238](https://github.com/antirez/ds4/pull/1238), open / **not-applied**
  (no complete integration claimed): M5 Max, Qwen Q2 Metal, reported
  decode 48 -> 54-56 t/s versus that PR's main baseline; prefill regresses
  4-7% above about 14K. Some local prefetch/tuning overlaps exist. Hold a
  wholesale import; isolate missing kernels and evaluate long-prompt cost.
- [#1184](https://github.com/antirez/ds4/pull/1184), closed / **partial-local**:
  M4 Max, Qwen Q4/Q2, reported prefill +9.1/+10.8%, decode +9.9/+7.3%
  over main; V4 Flash 0731 decode +2.7%. Hardware-specific gate tuning,
  not demonstrated on this M5 Max. No urgent M5 import; test on M4 if targeted.

#### GLM and other families

- [#1343](https://github.com/antirez/ds4/pull/1343), open / **not-applied**:
  M5 Max 128 GiB, GLM 5.3 Flash IQ2 variant + vision: after restart,
  2540/3605 and 3625/3639 prompt tokens reused versus zero on main in the
  first failing step. Correctness/reuse evidence, not a kernel speed claim.
- [#1344](https://github.com/antirez/ds4/pull/1344), open / **not-applied**:
  same model family/hardware, fork with #1343: image follow-up 123.3 -> 0.4 s,
  but ctx changed 32768 -> 393216, so causal contribution is not isolated.
  Need same-context A/B, memory-pressure and multi-session tests.
- [#1337](https://github.com/antirez/ds4/pull/1337), open / **not-applied**:
  CUDA GLM staged decode fails above 12,032 selected rows; global score scratch
  fixes that limit. PR reports A40/H100/H200 kernel and model validation.
  Relevant correctness fix for long CUDA GLM MTP; no Metal benefit established.
- [#1338](https://github.com/antirez/ds4/pull/1338), open / **not-applied**:
  H200, GLM 5.3 Flash Q2, main baseline 3.2 -> 36 t/s by copying fitting
  weights into discrete VRAM instead of PCIe mapped reads. Integrated GPUs
  keep their path. Strong platform-specific candidate; CUDA validation pending.
- [#1353](https://github.com/antirez/ds4/pull/1353), open / **not-applied**:
  M1 Max 32 GiB, Kimi K3 Q2 SSD, 44-token prompt: prefill 180.819 -> 102.796 s
  against `bb4ae3e9`, decode 41.488 -> 28.379 s/step against `8ba3fac3`.
  Different incremental bases, two prefill runs/one decode pair, optional
  ~59 GiB sidecar. Useful Kimi work; long-context/sustained checks missing.
- [#1360](https://github.com/antirez/ds4/pull/1360), open / **not-applied**:
  distributed Kimi K3.1, M3 Ultra + M5 Ultra 512 GB each, reported prefill
  3.88 -> 69.93 t/s and decode 0.09 -> 5 by queue warming. Short-context
  idle-stall fix, not a general DeepSeek/Qwen gain; quantization is indicated
  only by the linked IQ2_XXS-Q2_K model. Two-node validation pending.
- [#1349](https://github.com/antirez/ds4/pull/1349), open / **not-applied**:
  Recursive Flint new-family support, M4 Pro 48 GB, 22.6 GB INT4 checkpoint;
  reported decode near rec and faster prefill. Real 16-32 GB streaming field
  measurements are explicitly sought. Treat as a separate feature project.

#### Engine-wide

- [#1347](https://github.com/antirez/ds4/pull/1347), open / **not-applied**:
  M5 Ultra 256 GB, V4.1 mixed Q4/IQ2/Q2, ctx196608: 1 s keepalive sometimes
  yields 3-11 s latency spikes; 250/500 ms did not in short idle trials.
  Decode 56.8 versus 56.6 t/s, effectively unchanged. Idle power unmeasured.
- [#1358](https://github.com/antirez/ds4/pull/1358), open / **not-applied**:
  M5 Max 128 GiB, macOS, Qwen3.8 SSD: internal-NVMe 167-218 MiB checkpoint
  barriers reportedly add 16.7-51.6 ms; external-APFS fork stores about 4 ms.
  Inference-only benchmark changes are noise and do not exercise the store.
  This is a durability/latency tradeoff, not a throughput optimization.
- [#711](https://github.com/antirez/ds4/pull/711), open / **not-applied**:
  removes shared fixed SWA payload cost from eviction-density scoring.
  Plausible under disk-budget pressure; no reproducible end-to-end speed
  figure or full hardware/quantization details supplied in the current body.
  Needs workload replay and checks against local prefix-protection behavior.
- [#752](https://github.com/antirez/ds4/pull/752), open / **not-applied**:
  response-ID continuation reports host-ingress median about 4.86 -> 0.50 ms
  using a V4 tokenizer/token-only engine stand-in; hardware unspecified in
  the body. Text-only, bounded state, no model-backed end-to-end timing.
  Separate API feature project, not required to refresh the existing recipe.

### Independent review checks

Temporary copies under `/tmp/ds4-review-20261119` used committed HEAD code plus
this workspace's current `ds4_server.c`; user edits were not overwritten.

- #1357: patch applies cleanly; `make tests/test_image_decode` and the test pass.
  Same new tests against the old decoder fail: oversubscribed Huffman accepted.
  PR's full corpus, sanitizer and race claims were not rerun.
- #1355: context-adjusted patch builds; `./ds4_test --server` passes. The same
  added tests without the implementation changes yield exactly 81 failures.
  Tests cover all three streaming protocols, quoted markers, reasoning, real
  tool calls and error finishes; live-model behavior was not rerun.
- #1346: temporary adaptation keeps the local span tokenizer and dispatches
  JoyAI pieces through its length-bounded interface; 241/241 supplied vectors
  pass. Official vectors were not regenerated; model logprob fixtures pending.
- #1328: clean patch application and SSD regression binary build pass.
  Runtime on Apple M5 Max 128 GiB reaches a missing shader function
  `kernel_qwen4_moe_mid_iq2xxs`; the unpatched baseline fails with the same missing function. This is a
  pre-existing shader integration defect, not introduced by the follow-up. No fresh parity/performance claim is made.
- #1358: clean application and store/control-flow inspection only; no power-loss
  fault injection. PR metadata/diffs and old/current head comparisons are
  saved in that temporary review directory for this session.

Recommended order: resolve baseline Qwen shader coverage; reconcile #1328 and
#1125 cache fixes; integrate #1357 and #1355; decide #1358's store-latency policy;
then DeepSeek tokenizer/cache migration (#1346/#1020), V4.1 checkpoint boundary
support (#1345), and selective #1312 test coverage. Vision, long-context kernels
and backend-specific optimizations should each have separate model validation.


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

## Historical rolling-week PR status (October 2026)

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
| [#1184](https://github.com/antirez/ds4/pull/1184) | closed | **partial-local** | 2026-10-29T03:32 | `2c0d1efc96ff` | Several Qwen M4 gates are present; remaining upstream hunks conflict with newer tuning. | Enable measured M4 Metal choices: Qwen decode +7% to +10%, prefill +9% to +11%, V4 Flash decode +2.7% |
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

## Historical older open PR status (October 2026)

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
- [#1184](https://github.com/antirez/ds4/pull/1184) — **closed / partial-local**;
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
- [#1184](https://github.com/antirez/ds4/pull/1184) — **closed / partial-local**;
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
