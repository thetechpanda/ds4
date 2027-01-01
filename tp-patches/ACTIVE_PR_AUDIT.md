# PR status inventory

## 1 January 2027 — KV cache import candidate

Upstream `main` remains `18495dccf94a1f15c5e3442437dcfc01f1649859`.
The first cache batch starts from Edge `57b0aa5447834747cdde6f6532e0e76d8ad97431`.
The GitHub API confirmed all nine PRs below remain open; the three first-batch
head pins agree with the live upstream refs. The first candidate retained the
existing 105 steps and added two individually labeled PR steps. The source tree
is `00aab2eb829d9e0ff0aa7f7e98f57f55be6cb278`.

| PR | GitHub | Candidate integration | Observed head | Scope |
| --- | --- | --- | --- | --- |
| [#1281](https://github.com/antirez/ds4/pull/1281) | open | merge-local | `296a5123d45b` | Prefer a materially deeper disk checkpoint to a short resident prefix; persist a large discarded rewind frontier. |
| [#1059](https://github.com/antirez/ds4/pull/1059) | open | merge-local | `0e4d448b1fd2` | Existing PR retained; fallback correction shares the #1281 step because both depend on the same candidate selection. |
| [#1410](https://github.com/antirez/ds4/pull/1410) | open | merge-local | `2aee0245c84c` | Preserve disk checkpoints on interruption of staged or final prompt sync. |
| [#986](https://github.com/antirez/ds4/pull/986) | open | not-applied | `ba4b40eeac9a` | Next batch, unused checkpoint aging. |
| [#711](https://github.com/antirez/ds4/pull/711) | open | not-applied | `a2def2637af0` | Next batch, fixed-overhead eviction density; model-specific payload accounting needed. |
| [#186](https://github.com/antirez/ds4/pull/186) | open | not-applied | `1709dd5fda5d` | Measure checkpoint compression and retain direct write path before import. |
| [#814](https://github.com/antirez/ds4/pull/814) | open | not-applied | `a80811efd64a` | Later cold-anchor priority. |
| [#1373](https://github.com/antirez/ds4/pull/1373) | open | not-applied | `a6afd26d689f` | Later stale-entry pruning. |
| [#1499](https://github.com/antirez/ds4/pull/1499) | open | merge-local | `ea88d9408d3e` | Opt-in single-session Mistral live checkpoints, step 0026.30. |

The model-free server suite and supplementary KV fixture passed in the isolated
macOS checkout; the fixture verifies that a rejected longer rendered candidate
leaves its file and hit counter intact, can fall back to a raw key or a shorter
exact rendered key, and respects the existing minimum useful depth. The server
fixture verifies cancellation retains the checkpoint while genuine failure
still discards it. These are correctness checks with mock payloads, not
Mistral throughput measurements. The next acceptance check is a matched Nano
cache reuse and cancellation run with the 12-slot, 262K context, 32K continued
checkpoint settings. No live model benchmark has been run for this candidate. Trial build and full 107-step maintained replay completed, matching all 75 tracked head pins and the source history. The replay-built server tests, Qwen memory fixture, supplementary KV fixture and default full build all passed.



### Continued import while the server is active

The isolated recipe now has 111 steps. PR #986 (`ba4b40eeac9a`), PR #711
(`a2def2637af0`) and PR #814 (`a80811efd64a`) and PR #1373 (`a6afd26d689f`) each have an individual step.
#711 uses the zero-row Mistral payload to account for fixed logits and GDP
state. The 111-step patch application completed against pinned main. The candidate compiled and the model-free server suite passed after the server closed. An isolated Mistral Nano server at 32K context loaded the model, processed a 3,587-token prompt in 2.77 s, then reused 2,048 disk tokens on a 3,595-token follow-up in 1.42 s. This is a cache smoke check, not a matched 12-session performance comparison. PR #186 compression is skipped at the user's request. PR #711 is partial-local because this candidate integrates Mistral payload accounting only. The running server remains on the earlier
Edge binary.

## 1 January 2027 — recent PR review and import

Upstream main remains `18495dccf94a1f15c5e3442437dcfc01f1649859`.
Current open heads [#1534](https://github.com/antirez/ds4/pull/1534)
`bb1b99fd615a` and [#1522](https://github.com/antirez/ds4/pull/1522)
`9dc323490fc1` each apply cleanly as separate final recipe steps.
#1534 preserves repeated values in separate page table cells and list items.
#1522 avoids allocations when skipping JSON strings. The 113-step recipe tree
is `f1e905f27a5b3e0bdd5e84642e9d4e2a32c10350`.

[#1531](https://github.com/antirez/ds4/pull/1531) is open at
`01b7cb085024` and remains not-applied. Its final Mistral vocabulary projection
batch is stacked on #1505, but Edge dispatches Mistral sessions directly to
`ds4_sessions_eval_mistral_batch`, whose `m5_graph_batch` already batches the
output projection. Cherry-picking #1531's generic batch branch would add
unreachable code. [#1530](https://github.com/antirez/ds4/pull/1530)
is a broader lazy model lifecycle change and is outside the resident-server
performance/cache import.

## 1 January 2027 — Mistral live checkpoint PR #1499

Main `18495dccf94a`, #1499 `ea88d9408d3e`, and #1531 `01b7cb085024`
were rechecked against remote refs. The #1499 net patch is step 0026.30,
adapted to Edge's absolute prefill chunk boundaries, SSD paired prefill, and
fixed Q8 width handling. The feature remains opt-in and requires a single
resident Metal Mistral session without disk KV, batching or distributed mode.
The model-backed `--mistral5-live-checkpoints` test passed on Apple M5 Max,
Nano 95B Q8_0/MXFP4: first and latest saved prefixes and edited prompt logits
matched cold prefill exactly. The root Edge binary repeated that pass after
promotion. The pinned 114-step replay matched source tree
`e7e67cfc142c`, the clean macOS CI gate passed, a full default build passed,
and `maintain.py --offline` matched Edge history and passed its server and
Qwen memory checks. This is correctness evidence, not a speed result.

The [Mistral launcher ledger](#mistral-5-nano-2-january-2027-local-launcher-pp-tuning) records the PP1/PP4 serving comparison and the new single-session checkpoint mode.

## 1 January 2027 — upstream refresh

Fetched `antirez/ds4` main at `18495dccf94a1f15c5e3442437dcfc01f1649859` and all 73 tracked pull-request heads.
Previous recipe base `3386db4074203644fe089be721aa20a4c8069b7a` and Edge `8051e8f8db79a352535b20b4121e5e4caf536b63`. Rebased source commit
`6316d3326e9bb1fb25a8a326727c4dad67f684ea`, source tree `ba7a04cde8fd1f2d240db32d6468bd9a86d535ed`. The isolated history retains all 197
old commit subjects in order, including 149 source-changing commits. Recipe
replay now has 102 steps and 48 individual Mistral review components. The
previous recipe omitted the final tracked `.gitignore` change, which is now
step 0026.18. The superseded recipe material is archived in `archive/20270101/`.

### Tracked PR status and changed heads

The refreshed inventory contains 64 open, 7 closed, and
2 merged PRs. The GitHub pull list sorted by last update covered all
changes since 27 December (100 entries, oldest update 19 December); all 73 head
refs were fetched and checked independently. Fourteen heads changed. PR #1465
was merged through `f2593ef8`; PR #1452 closed unmerged, with implementation
subsequently provided by upstream `18495dcc`. PR #1056 was already merged at
the previous audit. See `series.json` for all 73 per-PR state and integration
entries, including historical sources and the latest observed heads. Changes
and retained overlapping adaptations are listed here.

| PR | GitHub state change | Local integration | Previous head | Observed head | Review |
| --- | --- | --- | --- | --- | --- |
| [#1426](https://github.com/antirez/ds4/pull/1426) | open → open | merge-local | `a5a14917f363` | `895bb60b29ac` | Force-updated branch carries the existing router overlap/concurrent decode and MTP sections; upstream owns the snapshot sizing fix. |
| [#1429](https://github.com/antirez/ds4/pull/1429) | open → open | partial-local | `4221456af38c` | `6c13dd46a89b` | Retained partial scalar checkpoint/restart adaptations with upstream logits and predictor reset, plus the server prerequisite. Image payload support follows the local migration path. |
| [#1430](https://github.com/antirez/ds4/pull/1430) | open → open | merge-local | `8c9ce845e2cf` | `d9daaa6b997c` | Updated head adds BF16 F32 vision activation staging, already retained by #1440 and the shared BF16 patch; projection remains local. |
| [#1431](https://github.com/antirez/ds4/pull/1431) | open → open | partial-local | `d0ac9dae59a1` | `396d8fb2b9d8` | Retained local sampled-offset parser, folded in marked nested-header rejection and regression. Upstream-style compaction/deferred-image literal-span changes need separate review under the Edge renderer; they are not imported. |
| [#1434](https://github.com/antirez/ds4/pull/1434) | open → open | partial-local | `e3103b296b46` | `e3103b296b46` | Upstream greedy score materialization absorbed; retained local reader failure invalidation, fast paths and tests. |
| [#1438](https://github.com/antirez/ds4/pull/1438) | open → open | merge-local | `45e10d63c4f5` | `6a0588b1eec0` | Head includes a test-order correction and upstream merges; convolution/residual regression tests retained. |
| [#1443](https://github.com/antirez/ds4/pull/1443) | open → open | merge-local | `573c36fcd795` | `e6e7bca75dd0` | Retained F16 cache layout, ported tuned Nano/Flash DSA score kernels to the actual cache type and preserved upstream snapshot reset. |
| [#1444](https://github.com/antirez/ds4/pull/1444) | open → open | merge-local | `e43a903f5e86` | `e4926bb810c1` | Replaced old DSA integration with e4926bb8 net changes on the tuned upstream M5 selector; F16 read paths adapted in #1443. |
| [#1447](https://github.com/antirez/ds4/pull/1447) | open → open | merge-local | `d50eae0dc689` | `35f302514330` | Retained concurrency with the updated single-row Q2 serial guard so upstream tuned kernels remain eligible. |
| [#1452](https://github.com/antirez/ds4/pull/1452) | open → closed | partial-local | `688d7c17fd0c` | `688d7c17fd0c` | GitHub closed unmerged; upstream 18495dcc independently implements grid and area resize. Retained and revised the local fingerprint domain to v2 so earlier area-resize image checkpoints miss; tests use the upstream preprocessing API. |
| [#1456](https://github.com/antirez/ds4/pull/1456) | open → open | merge-local | `50a1764680dc` | `65e5594f46bd` | Retained the CPU-testable history search and verified GPU draft path, preserving upstream accepted-pair rewind helper. |
| [#1457](https://github.com/antirez/ds4/pull/1457) | open → open | partial-local | `64154f09c85f` | `b506c211854b` | Updated exact-prompt greedy retention is present through the upstream checkpoint guard; local SSD paired-prefill scope retained. |
| [#1463](https://github.com/antirez/ds4/pull/1463) | open → open | merge-local | `7cd76fb8ff1c` | `640a04b27361` | Extended the tail regression fixture for single, full and partial groups including the M5 Max 2048/2049 boundary. |
| [#1464](https://github.com/antirez/ds4/pull/1464) | open → open | merge-local | `b92663016f57` | `ee69bb427e3a` | Added updated 16-query grouping for 16-head M5 Max vision attention at 2048 or more patches. |
| [#1465](https://github.com/antirez/ds4/pull/1465) | open → merged | partial-local | `8d096bde1870` | `4caa8c4c450f` | GitHub merged at f2593ef8; all new upstream tuning is inherited. Upstream restored up-front KV reservation; local opt-in progressive allocation and its tests remain as a residual. |
| [#1477](https://github.com/antirez/ds4/pull/1477) | open → open | merge-local | `661e6c7c1313` | `ba1632862b11` | Updated probe holds the entire visible tool turn and the worker alone restores EOS; the Edge integration already materializes the suffix through the worker helper. |

## 22 December 2026 — Mistral submission branch

All 29 source PRs were open at review. The standalone candidate retains 28.
Direct KV writing from #1471 is now an Edge-only step. The [commit map](MISTRAL_REVIEW.md)
links the authors and records the revisions used. The recipe groups the Mistral
sources in `0000-mistral.patch`. Historical patch names below identify components.
[#1457](https://github.com/antirez/ds4/pull/1457) is now **partial-local**.
The branch retains `96566febaa4e`. Head `64154f09c85f` changes workspace
lifetime and allocation fallback. The standalone measurements appear in the 23 December ledger. All earlier performance figures refer to their original trees.

## 21 December 2026 — historical Edge recipe

The upstream `main` pin is `dd23541a`. Each PR with a retained Edge-specific
adaptation has a separate recipe step and commit. The original integration
bundle was reconstructed from historical source commits and projected onto the
net diff against upstream: temporary removal and re-addition of upstream code
is excluded. Every intermediate tree is pinned and the complete source tree
matches the current Edge source tree exactly. Shared hunks have source
provenance recorded in `series.json`.

The inventory tracks **73 PRs** (66 open, six closed, one merged), including
**67 separate PR-derived patches**. The six remaining tracked PRs either have
no distinct current local implementation or are already upstream. The current
head column records the observed upstream revision that maintenance will
check for future movement; a partial-local label does not claim full PR parity.

### Current embedded PRs and historical sources

| PR | GitHub state | Edge integration | Recipe step | Historical source | Current head | Assessment |
| --- | --- | --- | --- | --- | --- | --- |
| [#489](https://github.com/antirez/ds4/pull/489) | closed | not-applied | — | `8477b8ca9fa0` | `b72593f1ddc6` | Historical source merge is superseded. Current session transaction architecture is absent; closed PR needs scheduler/cache review if reconsidered. |
| [#601](https://github.com/antirez/ds4/pull/601) | open | partial-local | `0001.05-pr601-batched-prefill-scheduling.patch` | `8a12a63e1585` | `8a12a63e1585` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#765](https://github.com/antirez/ds4/pull/765) | closed | partial-local | `0001.44-pr765-eviction-regression.patch` | `6ee3fb53b77d` | `6ee3fb53b77d` | Retained eviction-victim regression test; no claim of full PR integration. |
| [#827](https://github.com/antirez/ds4/pull/827) | open | merge-local | `0001.42-pr827-idle-prefill-quantum.patch` | `82569b1002ee` | `82569b1002ee` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#830](https://github.com/antirez/ds4/pull/830) | open | partial-local | `0001.39-pr830-wide-tile-indexer.patch` | `55b7103746d5` | `55b7103746d5` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#864](https://github.com/antirez/ds4/pull/864) | open | partial-local | `0001.40-pr864-iq2-moe-prefill.patch` | `482e246a4479` | `482e246a4479` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#944](https://github.com/antirez/ds4/pull/944) | open | merge-local | `0001.48-pr944-tool-role-images.patch` | `3d301c7115df` | `20a2c50c074f` | Identical PR tree; tool/function image parser retained. |
| [#971](https://github.com/antirez/ds4/pull/971) | closed | merge-local | `0001.43-pr971-image-history-reduction.patch` | `787364e9e04a` | `787364e9e04a` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#976](https://github.com/antirez/ds4/pull/976) | open | merge-local | `0001.16-pr976-webp-imageio.patch` | `f40aedb29cb5` | `f40aedb29cb5` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1000](https://github.com/antirez/ds4/pull/1000) | open | merge-local | `0001.03-pr1000-stop-boundary-rewind.patch` | `1696b15091e9` | `933e3246a041` | Upstream supersedes old stop-rewind commit; Edge uses modern rewind helper and retains zero-image continuation fix. |
| [#1003](https://github.com/antirez/ds4/pull/1003) | open | merge-local | `0001.41-pr1003-dspark-rewind.patch` | `4e9574b49db0` | `4e9574b49db0` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1008](https://github.com/antirez/ds4/pull/1008) | open | merge-local | `0001.47-pr1008-vision-resize-taps.patch` | `7d14832f4d97` | `7d14832f4d97` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1036](https://github.com/antirez/ds4/pull/1036) | open | not-applied | — | `8164e2841a82` | `815e8fb6194f` | Historical ROCm work overlaps upstream. Current rebased gfx1151 resident expert-prefill path is absent and needs compatibility review. |
| [#1041](https://github.com/antirez/ds4/pull/1041) | open | partial-local | `0001.38-pr1041-queued-v41-decode.patch` | `fdbf7f27ec07` | `fdbf7f27ec07` | Retained whole-token Engram and logits extension; upstream queued-head implementation also present. Local correction restores separate Engram buffers and streaming command cadence and reports failed stages. |
| [#1043](https://github.com/antirez/ds4/pull/1043) | open | not-applied | — | `0e48ed8992e8` | `0e48ed8992e8` | The PR default activation is absent. Upstream and Edge retain the same opt-in Q4_K group-6 table. |
| [#1056](https://github.com/antirez/ds4/pull/1056) | merged | upstream | `0001.24-pr1056-qwen-metal-tuning.patch` | `8d543ecc9560` | `9eb4a12f2534` | PR merged into upstream; separate Edge-only reconciliation extracted from historical local commits. |
| [#1058](https://github.com/antirez/ds4/pull/1058) | open | merge-local | `0001.26-pr1058-visible-tool-kv-keys.patch` | `e249a613d436` | `889b2c0210c7` | Equivalent rebase; five matched commits. Local whitespace and DSML handling already present. |
| [#1059](https://github.com/antirez/ds4/pull/1059) | open | merge-local | `0001.10-pr1059-rendered-token-disk-lookup.patch` | `0e4d448b1fd2` | `0e4d448b1fd2` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1060](https://github.com/antirez/ds4/pull/1060) | open | partial-local | `0001.04-pr1060-radix-topk.patch` | `be6a8ce4c07b` | `be6a8ce4c07b` | Retains the PR regression test and host-compatible upstream radix and staged/fused merge kernels, with the noncausal prefix export restored. Full PR parity is not established. |
| [#1061](https://github.com/antirez/ds4/pull/1061) | open | partial-local | `0001.06-pr1061-decode-indexer.patch` | `6856a23af3df` | `6856a23af3df` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#1065](https://github.com/antirez/ds4/pull/1065) | closed | upstream | — | `d186421d96fb` | `d186421d96fb` | GLM inline tool rendering and regression test are already in main. |
| [#1150](https://github.com/antirez/ds4/pull/1150) | open | partial-local | `0001.20-pr1150-deferred-hc-write.patch` | `04dbebe768ac` | `04dbebe768ac` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#1153](https://github.com/antirez/ds4/pull/1153) | open | merge-local | `0001.15-pr1153-image-prefix-snapshot.patch` | `ca9df3af2735` | `ca9df3af2735` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1156](https://github.com/antirez/ds4/pull/1156) | open | merge-local | `0001.52-pr1156-gguf-block-sizes.patch` | `f63ae1d8b691` | `f63ae1d8b691` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1163](https://github.com/antirez/ds4/pull/1163) | open | merge-local | `0001.45-pr1163-tool-parse-recovery.patch` | `115ec4310894` | `115ec4310894` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1169](https://github.com/antirez/ds4/pull/1169) | open | merge-local | `0001.29-pr1169-exact-tool-replay.patch` | `83b3e88ab81b` | `83b3e88ab81b` | Retained production and test integration of exact tool replay, including checkpoint log fix. |
| [#1170](https://github.com/antirez/ds4/pull/1170) | open | merge-local | `0001.19-pr1170-protect-disk-checkpoint.patch` | `80db39cb9583` | `80db39cb9583` | Retained net checkpoint protection range including grace removal and tests. |
| [#1175](https://github.com/antirez/ds4/pull/1175) | open | merge-local | `0001.13-pr1175-rewritten-history.patch` | `4e113c7a742b` | `4e113c7a742b` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1177](https://github.com/antirez/ds4/pull/1177) | open | merge-local | `0001.49-pr1177-glm-bf16-router.patch` | `71268a1e988b` | `71268a1e988b` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1184](https://github.com/antirez/ds4/pull/1184) | closed | not-applied | — | `2c0d1efc96ff` | `62ba62c30675` | Current M4-specific defaults and helper are absent from both trees; common pre-M5 tuning is upstream. Closed historical branch. |
| [#1185](https://github.com/antirez/ds4/pull/1185) | open | not-applied | — | `777f4e30624e` | `777f4e30624e` | Held sampled token and exact depth-three MTP are absent. Common precursor is upstream; exact sampling still forces depth two. |
| [#1200](https://github.com/antirez/ds4/pull/1200) | open | merge-local | `0001.27-pr1200-bounded-prompt-checkpoints.patch` | `06d48c0dcff4` | `06d48c0dcff4` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1206](https://github.com/antirez/ds4/pull/1206) | open | merge-local | `0001.14-pr1206-responses-final-cache.patch` | `c7a0d8aac82a` | `c7a0d8aac82a` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1212](https://github.com/antirez/ds4/pull/1212) | open | merge-local | `0001.50-pr1212-qwen-tool-turn-keys.patch` | `a05decc495c8` | `5cc8f274762a` | Historical source head differs from equivalent reviewed current head; local recorder and regression coverage retained. |
| [#1219](https://github.com/antirez/ds4/pull/1219) | open | merge-local | `0001.01-pr1219-linear-tokenizer.patch` | `b3f552f7c41e` | `b3f552f7c41e` | Edge-only BPE merge heap, detokenizer, span API and tests extracted as one coupled adaptation. |
| [#1221](https://github.com/antirez/ds4/pull/1221) | open | merge-local | `0001.46-pr1221-image-memory-text-tier.patch` | `2b720e8f996b` | `4b34fc0df8ac` | Identical stable patch ID; only commit metadata changed. |
| [#1278](https://github.com/antirez/ds4/pull/1278) | open | partial-local | `0009-add-vision-batch-client.patch` | `deb67646769e` | `deb67646769e` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#1284](https://github.com/antirez/ds4/pull/1284) | open | partial-local | `0001.02-pr1284-literal-chat-markers.patch` | `138cb394cbba` | `138cb394cbba` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#1286](https://github.com/antirez/ds4/pull/1286) | open | merge-local | `0001.51-pr1286-q8-decode-rows.patch` | `ecfa7a1e060e` | `ecfa7a1e060e` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1312](https://github.com/antirez/ds4/pull/1312) | closed | partial-local | `0006-integrate-pr1312-ci-gate.patch` | `c8a953899fea` | `c8a953899fea` | PR-derived Edge-only net changes recovered; overlapping local adaptations are recorded in the step. Full PR parity is not established. |
| [#1322](https://github.com/antirez/ds4/pull/1322) | open | merge-local | `0003-integrate-pr1322-image-disk-kv.patch` | `15b721628e9c` | `15b721628e9c` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1323](https://github.com/antirez/ds4/pull/1323) | open | merge-local | `0004-integrate-pr1323-cold-anchor.patch` | `78ec082e4b57` | `78ec082e4b57` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1328](https://github.com/antirez/ds4/pull/1328) | open | merge-local | `0002-integrate-pr1328-streaming-overlap.patch` | `2d48e3b7e165` | `2d48e3b7e165` | Historical source adaptation recovered in the named step; observed head unchanged. |
| [#1343](https://github.com/antirez/ds4/pull/1343) | open | merge-local | `0011-integrate-pr1343-image-disk-kv.patch` | `fffc283ef093` | `fffc283ef093` | Retained adaptation previously audited as merge-local; reconstructed net changes preserve the verified Edge tree. |
| [#1438](https://github.com/antirez/ds4/pull/1438) | open | merge-local | `0030-pr1438-mistral-metal-decode.patch` | `45e10d63c4f5` | `45e10d63c4f5` | Full pinned PR diff integrated. Native session integration adapted where needed. Included in resident Nano stack validation. |
| [#1444](https://github.com/antirez/ds4/pull/1444) | open | merge-local | `0031-pr1444-mistral-dsa-long-context.patch` | `e43a903f5e86` | `e43a903f5e86` | Updated selector limit: M5 Ultra through 64 rows, M5 Max remains 16. M5 Max exact 63/64/65-row selector/cutoff fixture passed; Ultra performance unmeasured. |
| [#1453](https://github.com/antirez/ds4/pull/1453) | open | merge-local | `0032-pr1453-mistral-paired-attention.patch` | `78b9adf02340` | `78b9adf02340` | Full pinned PR diff integrated. Native session integration adapted where needed. Included in resident Nano stack validation. |
| [#1435](https://github.com/antirez/ds4/pull/1435) | open | merge-local | `0033-pr1435-mistral-prefill-kernels.patch` | `ad22d167b29c` | `ad22d167b29c` | Full pinned PR diff integrated. Native session integration adapted where needed. Included in resident Nano stack validation. |
| [#1454](https://github.com/antirez/ds4/pull/1454) | open | merge-local | `0043-pr1454-mistral-sparse-expert-up.patch` | `3cbfcf0b81cf` | `3cbfcf0b81cf` | Optional sparse expert map, including native two-row target dispatch. See Mistral performance ledger. |
| [#1468](https://github.com/antirez/ds4/pull/1468) | open | merge-local | `0044-pr1468-mistral-value-index-key-projection.patch` | `143256846b4b` | `143256846b4b` | Current head pairing integrated; earlier dense-prefix overlap owned by #1438. See Mistral performance ledger. |
| [#1466](https://github.com/antirez/ds4/pull/1466) | open | merge-local | `0045-pr1466-mistral-dsa-scratch-tiles.patch` | `d45a66a04731` | `d45a66a04731` | Shared mixer/indexer FFN scratch with CPU layout/estimator fixture; Nano DSA logits byte-identical and GPU state passed. 12cc A/B PP −2.48% within variation, reverse mixed active TG +4.9%, E2E +4.5%, zero errors. |
| [#1426](https://github.com/antirez/ds4/pull/1426) | open | merge-local | `0046-pr1426-mistral-concurrent-decode-and-ssd-router.patch` | `a5a14917f363` | `a5a14917f363` | Concurrent small-row sections, SSD router overlap and snapshot sizing. See Mistral performance ledger. |
| [#1447](https://github.com/antirez/ds4/pull/1447) | open | merge-local | `0047-pr1447-mistral-concurrent-shared-routed-experts.patch` | `d50eae0dc689` | `d50eae0dc689` | Incremental shared/routed concurrency stacked on #1426. See Mistral performance ledger. |
| [#1457](https://github.com/antirez/ds4/pull/1457) | open | merge-local | `0048-pr1457-mistral-ssd-paired-prefill.patch` | `96566febaa4e` | `96566febaa4e` | Opt-in SSD paired-prefill expert retention and read-ahead. See Mistral performance ledger. |
| [#1443](https://github.com/antirez/ds4/pull/1443) | open | merge-local | `0049-pr1443-mistral-f16-kv-cache.patch` | `573c36fcd795` | `573c36fcd795` | Typed Metal target/predictor cache and F32 snapshot compatibility; paired with #1475. See Mistral performance ledger. |
| [#1470](https://github.com/antirez/ds4/pull/1470) | open | merge-local | `0054-pr1470-mistral-quality-split-attention.patch` | `c09f8d26d27e` | `c09f8d26d27e` | Adapted to typed paired-head attention and synchronized scratch reuse; exact quality fixture passed. |
| [#1471](https://github.com/antirez/ds4/pull/1471) | open | merge-local | `0056-pr1471-direct-kv-checkpoint.patch` | `2ead80184370` | `2ead80184370` | Single-write checkpoint with local eviction and trailer handling. Actual 64K checkpoint latency improved. |
| [#1430](https://github.com/antirez/ds4/pull/1430) | open | merge-local | `0059-pr1430-mistral-vision-metal-projector.patch` | `8c9ce845e2cf` | `8c9ce845e2cf` | Metal vision projector and layer batching; actual image speed measured. |
| [#1464](https://github.com/antirez/ds4/pull/1464) | open | merge-local | `0060-pr1464-mistral-vision-grouped-attention.patch` | `b92663016f57` | `b92663016f57` | Four-query attention tile sharing; exact reference test. |
| [#1463](https://github.com/antirez/ds4/pull/1463) | open | merge-local | `0061-pr1463-mistral-vision-attention-test.patch` | `7cd76fb8ff1c` | `7cd76fb8ff1c` | Direct CPU-reference attention regression including group boundary and tails. |
| [#1440](https://github.com/antirez/ds4/pull/1440) | open | merge-local | `0062-pr1440-bf16-f32-activation-tiles.patch` | `fa09c824eb73` | `fa09c824eb73` | F32 BF16 activation staging corrects pre-existing encoder precision/overflow; actual Nano CPU parity. |
| [#1434](https://github.com/antirez/ds4/pull/1434) | open | merge-local | `0063-pr1434-mistral-mtp-logit-coherency.patch` | `e3103b296b46` | `e3103b296b46` | Committed MTP logit materialization; GPU state and ignore-EOS parity pass. |
| [#1477](https://github.com/antirez/ds4/pull/1477) | open | merge-local | `0065-pr1477-mistral-visible-tool-continuation.patch` | `661e6c7c1313` | `661e6c7c1313` | Visible-only tool-turn KV key, adapted to retained EOS in 0053; actual 47K continuation validated. |
| [#1439](https://github.com/antirez/ds4/pull/1439) | open | merge-local | `0066-pr1439-mistral-finite-router-activation.patch` | `751737e51eab` | `751737e51eab` | Finite expert activation and stable router with one-pass adaptation; extreme/nonfinite GPU parity and model throughput pass. |
| [#1456](https://github.com/antirez/ds4/pull/1456) | open | merge-local | `0067-pr1456-mistral-verified-history-drafts.patch` | `50a1764680dc` | `50a1764680dc` | Opt-in greedy Metal lookup with verified native batch integration and exact repeated-edit results. |
| [#1429](https://github.com/antirez/ds4/pull/1429) | open | partial-local | `0068-pr1429-mistral-scalar-checkpoint-frontiers.patch` | `4221456af38c` | `4221456af38c` | Scalar checkpoint frontier adaptation, native/SSD/vision retained; see actual interruption ledger. |
| [#1446](https://github.com/antirez/ds4/pull/1446) | open | merge-local | `0069-pr1446-mistral-image-tool-retry.patch` | `f98b224c98e9` | `f98b224c98e9` | Direct multimodal buffered invalid-tool retry; real Nano A/B passed. |
| [#1452](https://github.com/antirez/ds4/pull/1452) | open | merge-local | `0070-pr1452-mistral-vision-area-preprocessing.patch` | `688d7c17fd0c` | `688d7c17fd0c` | Reference area/grid preprocessing, Mistral-only cache identity version, actual Nano validation. |
| [#1472](https://github.com/antirez/ds4/pull/1472) | open | merge-local | `0071-pr1472-mistral-no-think-closure.patch` | `8ca3aaa70d0a` | `8ca3aaa70d0a` | Closed no-think prompt/history/retry blocks, exact retained-EOS fixture and actual Nano no-think A/B. |
| [#1437](https://github.com/antirez/ds4/pull/1437) | open | merge-local | `0072-pr1437-mistral-streamed-tool-retry.patch` | `0b674f4d81de` | `0b674f4d81de` | Recover withheld invalid Mistral SSE tool calls; actual multimodal retry passed. |
| [#1431](https://github.com/antirez/ds4/pull/1431) | open | partial-local | `0073-pr1431-mistral-sampled-control-offsets.patch` | `d0ac9dae59a1` | `d0ac9dae59a1` | Scoped sampled atomic server parser and quoted argument boundaries; deferred unrelated renderer/agent changes. |
| [#1475](https://github.com/antirez/ds4/pull/1475) | open | merge-local | `0050-pr1475-mistral-f16-quad-attention.patch` | `2beadec21d69` | `2beadec21d69` | Incremental typed quad compatibility for #1443 and #1435. See Mistral performance ledger. |
| [#1465](https://github.com/antirez/ds4/pull/1465) | open | partial-local | `0051-pr1465-mistral-progressive-kv-allocation.patch` | `8d096bde1870` | `8d096bde1870` | Requested progressive allocation and growth boundary coverage retained; unrelated competing kernels deferred. See Mistral performance ledger. |

### Head changes needing review

- #1036 is open and its rebased ROCm path is absent from Edge and main.
  Evaluate the gfx1151 prefill delta separately.
- #489 is closed and its newer session transaction architecture is absent.
  Reconsider only with a scheduler and cache compatibility review.
- #1184 is closed; remaining M4-specific defaults are absent. The old source
  object is unavailable, so the new revision cannot be compared directly.
- #1058, #1000, #944, #1221 and #1212 have equivalent reviewed head changes;
  their retained adaptations are represented by their own commits.
- #1043 and #1185 remain open but their distinguishing defaults and held-token
  exact-MTP changes are absent from the current source. They are candidates,
  not pending updates to embedded patches.

### 21 December 2026 rolling-week Mistral performance review

This review covers 20 open PRs, including the subsequently added SSD prefill PR #1457. GitHub's
open-PR API and fetched heads were checked on 21 December. The API reported
#1465 as non-draft; the author subsequently marked it ready. Main remains `dd23541a`.
The original 19 PRs' complete base-to-head diffs were checked independently against Edge
`6bf27de5` using `git apply --check` and reverse-check; none of the full diffs
was already present. Forward application alone does not establish compatibility
with the locally implemented Mistral native batch evaluator or other PRs.
See the Mistral performance ledger for measurements and dependencies.

| PR | GitHub | Integration | Observed head | Applies independently | Scope |
| --- | --- | --- | --- | --- | --- |
| [#1426](https://github.com/antirez/ds4/pull/1426) | open | merge-local | `a5a14917f363` | yes | Concurrent decode dispatches, SSD overlap and snapshot sizing |
| [#1429](https://github.com/antirez/ds4/pull/1429) | open | partial-local | `4221456af38c` | adapted | Continued scalar disk checkpoint restore and cancellation (0068) |
| [#1432](https://github.com/antirez/ds4/pull/1432) | open | not-applied | `42466df41cb9` | no | Avoid speculative stop-token rewind; existing 0053/0065 covered, forced CPU/Metal tests passed |
| [#1433](https://github.com/antirez/ds4/pull/1433) | open | not-applied | `d3b21a595c8f` | no | Visible-prefix continuation separator |
| [#1434](https://github.com/antirez/ds4/pull/1434) | open | merge-local | `e3103b296b46` | adapted | Materialize logits after greedy GPU inference |
| [#1435](https://github.com/antirez/ds4/pull/1435) | open | merge-local | `ad22d167b29c` | yes | Prefill expert, attention and router kernels |
| [#1438](https://github.com/antirez/ds4/pull/1438) | open | merge-local | `45e10d63c4f5` | yes | Residual and GDP dispatch optimization |
| [#1443](https://github.com/antirez/ds4/pull/1443) | open | merge-local | `573c36fcd795` | yes | F16 Metal attention and indexer caches |
| [#1444](https://github.com/antirez/ds4/pull/1444) | open | merge-local | `e43a903f5e86` | adapted | Long-context DSA scoring; Ultra split selector through 64 rows, Max cutoff remains 16 |
| [#1447](https://github.com/antirez/ds4/pull/1447) | open | merge-local | `d50eae0dc689` | yes | Concurrent shared/routed FFN; stacked on #1426 |
| [#1453](https://github.com/antirez/ds4/pull/1453) | open | merge-local | `78b9adf02340` | yes | Paired-head split attention |
| [#1454](https://github.com/antirez/ds4/pull/1454) | open | merge-local | `3cbfcf0b81cf` | yes | Optional zero-weight expert row pruning |
| [#1456](https://github.com/antirez/ds4/pull/1456) | open | merge-local | `50a1764680dc` | adapted | Verified history-based greedy draft |
| [#1457](https://github.com/antirez/ds4/pull/1457) | open | merge-local | `96566febaa4e` | adapted | SSD expert reuse across paired prefill chunks |
| [#1465](https://github.com/antirez/ds4/pull/1465) | open | partial-local | `8d096bde1870` | yes | Expert kernels, DSA and on-demand KV growth |
| [#1466](https://github.com/antirez/ds4/pull/1466) | open | merge-local | `d45a66a04731` | adapted | Larger DSA tiles and shared mixer/indexer FFN scratch |
| [#1468](https://github.com/antirez/ds4/pull/1468) | open | merge-local | `143256846b4b` | adapted | Pair value/index-key projections; earlier dense-prefix change overlaps #1438 |
| [#1470](https://github.com/antirez/ds4/pull/1470) | open | merge-local | `c09f8d26d27e` | adapted | Quality-mode verification parity |
| [#1471](https://github.com/antirez/ds4/pull/1471) | open | merge-local | `2ead80184370` | adapted | Single-write cache checkpoints |
| [#1430](https://github.com/antirez/ds4/pull/1430) | open | merge-local | `8c9ce845e2cf` | adapted | Metal vision projector and layer batching; actual image speed measured. |
| [#1464](https://github.com/antirez/ds4/pull/1464) | open | merge-local | `b92663016f57` | adapted | Four-query attention tile sharing; exact reference test. |
| [#1463](https://github.com/antirez/ds4/pull/1463) | open | merge-local | `7cd76fb8ff1c` | adapted | Direct CPU-reference attention regression including group boundary and tails. |
| [#1440](https://github.com/antirez/ds4/pull/1440) | open | merge-local | `fa09c824eb73` | adapted | F32 BF16 activation staging corrects pre-existing encoder precision/overflow; actual Nano CPU parity. |
| [#1475](https://github.com/antirez/ds4/pull/1475) | open | merge-local | `2beadec21d69` | yes | F16-aware quad prefill; stacked on #1435 and #1443 |
| [#1477](https://github.com/antirez/ds4/pull/1477) | open | merge-local | `661e6c7c1313` | adapted | Visible-only tool-turn KV reuse; stacked on #1433 |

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

### Mistral 5 Nano (23 December 2026)

Local Metal measurements for the [combined candidate](MISTRAL_REVIEW.md)
at 66eef824 versus upstream dd23541a on M5 Max 128 GiB, resident
Q8_0-MXFP4. No individual PR attribution. Across six pairs at 65,536
tokens, median incremental prefill rose from 580.83 to 797.55 tokens/s
and generation from 43.76 to 51.95 tokens/s. First decode increased
from 27.02 to 89.05 ms. See [paired measurements](validation-20261223/paired.csv)
and the [draft](MISTRAL_PR.md) for boundary probes, vision and streaming.
One server batch per configuration limits confidence. Main failed multi-slot
generation. [Correctness and missing coverage](validation-20261223/README.md)
remain separate. The [#1457](https://github.com/antirez/ds4/pull/1457)
partial-local revision remains pinned at 96566febaa4e.

### Mistral 5 Nano (23 December 2026)

Local Metal measurements for the [combined candidate](MISTRAL_REVIEW.md)
at 66eef824 versus upstream dd23541a on M5 Max 128 GiB, resident
Q8_0-MXFP4. No individual PR attribution. Across six pairs at 65,536
tokens, median incremental prefill rose from 580.83 to 797.55 tokens/s
and generation from 43.76 to 51.95 tokens/s. First decode increased
from 27.02 to 89.05 ms. See [paired measurements](validation-20261223/paired.csv)
and the [draft](MISTRAL_PR.md) for boundary probes, vision and streaming.
One server batch per configuration limits confidence. Main failed multi-slot
generation. [Correctness and missing coverage](validation-20261223/README.md)
remain separate. The [#1457](https://github.com/antirez/ds4/pull/1457)
partial-local revision remains pinned at 96566febaa4e.

### Mistral 5 Nano (2 January 2027 local launcher PP tuning)

The ignored local `init.d/mistral5-nano.sh` now defaults to four admitted
prefills in its 12-session, 262K-context, disk-cache profile. The old PP1
default serialized complete prompts and prevented multi-prompt native initial
burst packing. On Edge `346df8a9`, Apple M5 Max, Nano 95B Q8_0/MXFP4,
12 concurrent 1K-input/512-output coding requests with MTP, four isolated
PP1/PP4/PP4/PP1 runs used the launcher's exported tuning and fresh benchmark
caches. Mean active PP was 993.00 → 1050.91 tokens/s (+5.8%) and mean TTFT
11.522 → 10.864 s (−5.7%). Mean emitted output throughput was 166.25 →
170.58 tokens/s; the run-to-run spread does not establish a TG gain. All
48 requests succeeded. Logs and AIPerf output are under
`/private/tmp/ds4-launch-pp-20270101/`.

The same ignored launcher now accepts `MISTRAL_LIVE_CHECKPOINTS=1` with
`CONCURRENT=1 BATCHED_SESSION=0`, omitting disk KV and passing
`--mistral5-live-checkpoints`. An incompatible 12-session invocation exits
with status 2. The single-session mode loaded the Nano model and answered
`/v1/models` on an isolated port. A second edited chat request then rewound
the resident prefix from 156 to 128 tokens, reported 128 cached prompt tokens
and completed successfully (`/private/tmp/ds4-launch-live-request.log`). The
smoke test used a 32-token prefill chunk to expose the checkpoint quickly;
cache-reuse speed has not been measured. The regular 12-session profile retains disk KV and
does not enable this mutually exclusive #1499 option.

### Mistral 5 Nano (1 January 2027 cache import)

Matched 12-session check on Apple M5 Max, 128 GiB, Metal, resident
NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4. Control was archived Edge
`57b0aa54` (105 steps); candidate was the 113-step source tree
`f1e905f27a5b3e0bdd5e84642e9d4e2a32c10350`. Each binary ran alone with
262144 context, MTP, PP admission 1, 4096 prefill chunks, 32768 continued
checkpoint interval, and its own empty 4096 MiB disk cache. Twelve distinct
~2650-token prompts ran concurrently, followed by the same twelve histories
with an appended instruction. Each request generated 24 tokens. The visible
control used `think:false` and temperature 0.

| Wave | Control wall seconds | Candidate wall seconds | Cached tokens each | Errors |
| --- | ---: | ---: | ---: | ---: |
| Thinking cold | 27.454 | 27.644 | 0 | 0 |
| Thinking follow-up | 12.379 | 11.938 | 24576 | 0 |
| Visible cold | 33.248 | 29.974 | 0 | 0 |
| Visible follow-up | 11.630 | 11.738 | 24576 | 0 |

All 24 visible responses and usage records matched exactly between control
and candidate. The two run orders were fixed control then candidate. They
confirm correctness and disk reuse; the timing differences are single-run
observations, not a reproducible throughput gain. Model-free server tests,
Qwen memory, and the clean macOS CI gate passed in the isolated 113-step replay.
The first sandbox CI attempt lacked TCP bind permission; its full rerun with
socket access passed. Benchmark logs and result JSON are under
`/private/tmp/ds4-benchmark-edge-before-cache-20270101/`,
`/private/tmp/ds4-benchmark-edge-113-step-20270101/` and their `-visible-`
variants. [#1281](https://github.com/antirez/ds4/pull/1281),
[#1410](https://github.com/antirez/ds4/pull/1410),
[#986](https://github.com/antirez/ds4/pull/986),
[#711](https://github.com/antirez/ds4/pull/711),
[#814](https://github.com/antirez/ds4/pull/814), and
[#1373](https://github.com/antirez/ds4/pull/1373) are the cache PRs in this
candidate. The rendered-key fallback corrects the earlier
[#1059](https://github.com/antirez/ds4/pull/1059) integration.

### Mistral 5 Nano (1 January 2027)

Measured on Apple M5 Max, 128 GiB, Metal, resident
NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4 (58,510,837,120 bytes). Rebased Edge
`55ae2af8c031` versus upstream `18495dccf94a`. The previous 27 December
Edge results below are the historical comparison. Matched protocol uses ctx
4096, port 8100, 8 CPU threads, four resident batched sessions, warm weights,
MTP off, requested 1024 prompt and 256 output tokens, greedy `--no-think`
with `--ignore-eos`, isolated 4096 MiB disk caches, sequential A/B+B/A.
Driver SHA-256 `9adf26a093ade64fc7822ea9040e09357715a3a7ca5daaa26f11c32fe1d0dd1f`.
Corpus first 10000 bytes SHA-256 `62feef8fc918d028ecdefa2777dec9b370d73a3a370efadc890595c3ee425fb3`.
Ablated early-EOS run was interrupted and excluded. All fixed-output cells use
256 generated tokens for each successful request; request text varies by trial.

| Cell | Done/Fail | TTFT p50/p90 ms | ITL p50/p90 ms | TPOT p50/p90 ms | E2E p50/p90 ms | Output tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| edge-c1-ab | 4/0 | 769.9 / 800.8 | 15.7 / 16.1 | 15.8 / 15.9 | 4790.0 / 4849.9 | 53.61 |
| upstream-c1-ab | 4/0 | 878.0 / 943.9 | 15.4 / 15.5 | 15.4 / 15.4 | 4805.0 / 4880.4 | 53.47 |
| upstream-c1-ba | 4/0 | 845.4 / 863.7 | 15.3 / 15.7 | 15.5 / 15.5 | 4799.6 / 4810.5 | 53.61 |
| edge-c1-ba | 4/0 | 767.8 / 770.2 | 15.6 / 16.1 | 15.8 / 15.9 | 4746.6 / 4789.1 | 53.85 |
| edge-c4-ab | 16/0 | 2439.6 / 4241.7 | 24.4 / 25.6 | 35.6 / 39.2 | 11838.6 / 12910.3 | 88.94 |
| upstream-c4-ab | 0/16 | — | — | — | — | 0.00 |
| upstream-c4-ba | 1/15 | 3707.0 / 3707.0 | 15.3 / 15.5 | 15.3 / 15.3 | 7618.3 / 7618.3 | 13.81 |
| edge-c4-ba | 16/0 | 3392.7 / 3776.1 | 24.3 / 25.3 | 30.0 / 31.7 | 10899.6 / 11419.0 | 94.74 |

Mean of the two measured cells for each tree and concurrency. Edge c1 output
throughput is 53.73 tok/s compared with current upstream 53.54 tok/s
(+0.4%) and previous Edge 51.42 tok/s (+4.5%).
Mean c1 TTFT p50 768.9 ms versus upstream 861.7 ms (-10.8%).
Edge c4 finished 32/32 requests at 91.84 tok/s versus previous Edge
76.47 tok/s (+20.1%). Current upstream completed 1/32 requests;
its server logged `metal batched decode failed`. The failed-cell throughput is
recorded for completeness and cannot support a comparative speed ratio.

The final source differs from the measured commit only in the Mistral image-cache identity domain and its regression fixture. The text-only serving path is identical.
Raw benchmark JSON is retained in [validation-20270101](validation-20270101/). Server/driver logs remain at `/private/tmp/ds4-tp-refresh.rhhPOM/bench-fixed/`.
The comparison measures end-to-end serving. Quality and numerical parity gates
are recorded separately in the refresh verification below.

### Mistral 5 Nano (27 December 2026)

Independent edge-vs-upstream concurrency benchmark on M5 Max 128 GiB, resident
NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4 (58.5 GB). Edge `8051e8f8` vs upstream
`3386db40`. Protocol: port 8100, ctx 4096 (c4 fallback 2048 not triggered),
1024 prompt tokens / 256 max tokens, MTP off, 8 threads, batched-session 4,
warm-weights, A/B+B/A order. Driver: serve_concurrency_bench.py
(SHA-256 9adf26a093ade64f...). Corpus: 10000-byte prefix of
speed-bench/promessi_sposi.txt (SHA-256 62feef8fc918d028...). c1=4 requests,
c4=16 requests.

| Cell | Tree | Ctx | Done/Fail | TTFT p50/p90 (ms) | ITL p50/p90 (ms) | TPOT p50/p90 (ms) | E2E p50/p90 (ms) | Out tok/s | Loadavg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| edge-c1-ab | edge 8051e8f8 | 4096 | 4/0 | 795.1 / 798.6 | 15.7 / 16.1 | 15.8 / 15.9 | 4823.9 / 4840.2 | 53.38 | 1.49 |
| upstream-c1-ab | upstream 3386db40 | 4096 | 4/0 | 1063.0 / 1078.8 | 16.7 / 17.2 | 16.7 / 17.1 | 5335.4 / 5374.6 | 48.02 | 1.16 |
| upstream-c1-ba | upstream 3386db40 | 4096 | 4/0 | 1114.4 / 1146.6 | 16.9 / 17.8 | 17.3 / 17.6 | 5518.5 / 5633.0 | 47.05 | 3.94 |
| edge-c1-ba | edge 8051e8f8 | 4096 | 4/0 | 916.7 / 967.4 | 16.7 / 17.4 | 16.9 / 16.9 | 5200.4 / 5272.8 | 49.45 | 3.59 |
| edge-c4-ab | edge 8051e8f8 | 4096 | 16/0 | 3070.6 / 5054.0 | 27.7 / 30.5 | 40.9 / 45.7 | 13840.8 / 15030.1 | 76.84 | 1.95 |
| upstream-c4-ab | upstream 3386db40 | 4096 | 1/15 | 2481.3 / 2481.3 | 17.4 / 17.9 | 17.4 / 17.4 | 6907.9 / 6907.9 | 10.15 | 2.32 |
| upstream-c4-ba | upstream 3386db40 | 4096 | 1/15 | 4730.8 / 4730.8 | 17.7 / 17.9 | 17.7 / 17.7 | 9231.8 / 9231.8 | 10.33 | 1.90 |
| edge-c4-ba | edge 8051e8f8 | 4096 | 16/0 | 2676.4 / 4749.9 | 28.1 / 30.1 | 41.3 / 46.0 | 13933.0 / 14780.1 | 76.11 | 3.07 |

Notes:
- edge-c1-ab data is from the infrastructure rerun (first attempt failed on a
  harness calibration bug: 5465-token sample exceeded ctx 4096).
- upstream-c4-ab and upstream-c4-ba: documented-failed (1/16 completed). The
  upstream tree's c4 batched-session path fails 15/16 requests for this model.
  Metrics shown are from the single completed request only.
- Edge c1 advantage: ~25% lower TTFT, ~10% higher output throughput.
- Edge c4: all 16 requests complete at 76 tok/s aggregate; upstream c4 fails
  15/16 requests.

### Mistral 5 (21 December 2026)

PR figures below are author-reported unless identified as local. The local Nano measurements are
recorded separately; model-backed parity remains unverified. Most upstream
end-to-end measurements use a single session.

| PR / candidate | Reported hardware and quantization | Reported result and basis | Integration / validation |
| --- | --- | --- | --- |
| [#1438](https://github.com/antirez/ds4/pull/1438) | M5 Ultra, resident Flash Q8_0/MXFP4 | Short greedy code TG 32.39 → 35.15 t/s and MTP 43.96 → 46.90 on first revision; later wide-residual kernel 35.64 → 37.07 and 47.50 → 49.12. | Open / merge-local. Last head has pipeline fallback. Native session GDP convolution and dense-prefix DSA skip adapted; retest on Nano. Dense-prefix index skip overlaps #1468. |
| [#1426](https://github.com/antirez/ds4/pull/1426) | M4 Pro, streamed Nano Q8_0/MXFP4, context 2,048 | TG 29.13 → 35.26 with overlap and concurrent dispatches; reported PP roughly unchanged. | Open / merge-local in 0046. Snapshot and SSD/MTP parity passed. Native large batches and attention barriers preserved; no isolated local TG gain claimed. |
| [#1447](https://github.com/antirez/ds4/pull/1447) | M5 Ultra, resident Flash Q8_0/MXFP4 | TG 35.18 → 36.18; MTP 48.69 → 50.30 on top of #1426. | Open / merge-local in 0047, incremental commit `d50eae0` on #1426. MTP and SSD parity passed. The concurrent section is limited to one/two rows; native larger batches retain their kernels. |
| [#1435](https://github.com/antirez/ds4/pull/1435) | M4 Pro, streamed Nano Q4K/MXFP4 | 12,978-token PP 369.0 → 390.6 and 353.6 → 385.0 t/s; 14,336 context sweep 365.98 → 412.98. | Open / merge-local. Nano's router shape qualifies for the F32 tiled path. Test resident Q8/MXFP4; combine F16-cache work only with #1475 fix. |
| [#1444](https://github.com/antirez/ds4/pull/1444) | M5 Ultra resident Flash Q8/MXFP4; separate M5 Max microbench | TG at 65,536 live context 27.87 → 30.48, at 262,144 20.58 → 29.24; M5 Max at 65,536 keys scores 184 → 41.4 µs and selection 217.2 → 33.2 µs. | Open / merge-local in 0031, updated to e43a903f5e86. M5 Max split cutoff remains 16 and exact 63/64/65-row fixture passed; Ultra cutoff is 64 but Ultra runtime speed is unmeasured. |
| [#1443](https://github.com/antirez/ds4/pull/1443) | M5 Ultra Flash Q8/MXFP4, 1M context | KV allocation 32.56 → 16.31 GiB; at 65,536 PP 379.75 → 392.16 and TG 27.87 → 27.98. | Open / merge-local in 0049. Native typed cache, MTP and snapshot parity passed. Nano 65,000-context planned KV 1.42→0.73 GiB; quality mode stays FP32, disk M5S1 retained. |
| [#1453](https://github.com/antirez/ds4/pull/1453) | M5 Ultra Flash Q8/MXFP4; M5 Max attention microbench | Short greedy TG about +0.55%, MTP +0.84%; 65,536-key F32 split kernel 57.44 → 32.83 µs for one row. | Open / merge-local. May improve per-session attention within our native batch; measured full-model gain small. |
| [#1454](https://github.com/antirez/ds4/pull/1454) | M5 Ultra Flash Q8/MXFP4 | Optional sparse-up map gives ~1–1.4% TG on two short tasks. Combined stack #1426/#1438/#1443/#1444/#1447/#1453/#1454 reported code MTP 48.33 → 58.42 t/s for eight raw code prefixes. | Open / merge-local in 0043. GPU unit test passed; local Nano retains one sparse bank (4 MiB) and completed 12 requests with zero errors, 213.47 active TG t/s. The flag is opt-in; native one/two-row target uses it and wider grouped routes retain their measured implementation. |
| [#1456](https://github.com/antirez/ds4/pull/1456) | M5 Ultra resident Flash Q8/MXFP4 | Greedy MTP on 20 code-prefix tasks 46.60 → 48.54; repetitive records +7.36%, new functions flat. | Open / not-applied. Greedy-only, repetition-dependent; extend to native batch only with verified per-session acceptance. |
| [#1457](https://github.com/antirez/ds4/pull/1457) | M5 Max local synthetic Metal SSD-streaming fixtures | Identical generated output and expert reads 213→144, 96→74, 126→94, 123→88 across chunk 64/97 and 16–32-slot caches (23–32% reductions). | Open / merge-local in 0048. Opt-in `DS4_M5_SSD_PAIR=1`; real streamed Nano PP not measured. |
| [#1465](https://github.com/antirez/ds4/pull/1465) | M1 Max Nano Q8_0/MXFP4/Q2_K, resident | PP +16.4% on 2,318-token code prompt; TG +11.59% at 65,536 and +55.28% at 196,608 live tokens. Earlier revision on M5 Ultra resident Flash PP 574.23 → 618.28. | Open / partial-local in 0051. Requested progressive allocation imported, preserving local measured kernels. F16 and FP32 growth at 8,193 tokens and mixed-capacity native batch passed. Nano initial KV 0.12 GiB/session at 8,192 rows, bounded by 65,000. Competing M1/M5 Ultra kernel experiments deferred. |
| [#1466](https://github.com/antirez/ds4/pull/1466) | M5 Ultra resident Flash Q8/MXFP4, long indexer | 1M-key, 256-query indexer with cap 4096: 100.25 → 38.84 ms; with #1444 36.02 → 26.04. At ~20K real PP unchanged. | Open / merge-local in 0045, updated to d45a66a04731. Nano 4,096 × 262,144 score logits (4 GiB) byte-identical; GPU state passed. 12cc A/B at 256K context/cap4096: 4K/1 PP −2.48% within control variation; reverse mixed active TG +4.9%, E2E +4.5%, all zero errors. |
| [#1468](https://github.com/antirez/ds4/pull/1468) | M5 Ultra resident Flash Q8/MXFP4 | Short-prefix MTP +~1.5–1.8%, little change after dense cutoff. | Open / merge-local in 0044, current head `143256846b4b`. Earlier dense-prefix skip overlaps #1438; pair value/index key on single-session Metal outside the dense prefix. Mistral parity passed. |
| [#1477](https://github.com/antirez/ds4/pull/1477) / [#1432](https://github.com/antirez/ds4/pull/1432) | M5 Ultra resident Flash, Chat tools/vision | Visible-only image tool result 3.398 → 0.367 s with cache reuse; separate 16-request stop test eliminated six rewinds (~23.7 s total). | Open / not-applied. #1477 includes #1433; adapt stop logic to native Mistral batch. Agent latency, not raw PP/TG rates. |

Quality and compatibility prerequisites: [#1434](https://github.com/antirez/ds4/pull/1434)
addresses greedy-to-sampled logits, [#1429](https://github.com/antirez/ds4/pull/1429)
addresses checkpoint restore, and [#1470](https://github.com/antirez/ds4/pull/1470)
reports exact quality-mode single/two-row logits and GDP state with ~1.5% TG
cost. [#1475](https://github.com/antirez/ds4/pull/1475) fixes the typed-cache
interaction between #1435 and #1443. Integrated as 0050; typed pair and quad Metal kernel tests and Nano native batching passed.

#### Local Nano measurements (21 December 2026)

User-reported AIPerf and server timing on M5 Max, resident Nano
Q8_0/MXFP4, 12 resident sessions, approximately 1,000 input tokens. The
following are observed timing windows, not controlled speedup ratios.
Acceptance, active session count, prompt content and output length vary.

| Local optimization | Observed result | Decision |
| --- | --- | --- |
| 0034–0037, batched MTP predictor and cache advance | About 120–132 aggregate TG t/s; 12-session profile 24 target rows, draft 7.65 ms, target 116.10 ms, sample 12.31 ms, advance 1.21 ms, 62.5% acceptance, 142.0 emitted t/s | Retain independent cache state and stage profiling. |
| 0038, packed DSA projection | Target 118.19 ms in a 24-row window; no clear gain | Available via DS4_M5_BATCH_DSA_PROJECTIONS; user later obtained similar paired-expert rates with both settings. |
| 0039, ARM sampling | Sample 12.47 → 1.73 ms; one window 160.6 emitted t/s | Retain. |
| Concurrent GDP experiment | Target 118.89–134.89 ms with 24 rows, emitted 135.3–141.1 t/s | Omit from Edge. |
| 0040, adaptive MTP | Plain 12-row target 70.32–78.65 ms, 152.2–169.3 emitted t/s in forced-plain comparison. Adaptive selected plain when it was faster. | Retain. |
| 0041, paired MXFP4 routes | Mostly plain, 9–11 active sessions, target 52.52–55.73 ms, 179.5–205.7 emitted t/s. DSA enabled and disabled both reached roughly 200 t/s. | Retain; model-backed numerical parity remains unverified. |
| Padded Q8 TensorOps experiment | Mostly speculative, 12 active sessions, target 95.67–109.40 ms, 152.3–174.1 emitted t/s. | Combined with 0041: at 12 active sessions target 76.33–76.90 ms, emitted 223.3–225.1 t/s, policy preferred speculation at about 60–62% acceptance; 11-session plain windows around 200–202 t/s. Retain the combination. |
| 0041, four-route MXFP4 extension | Synthetic alternating kernel launches with four/eight routes showed 16–17% lower up-projection time and 25% lower down-projection time, with bit-identical outputs. User Nano profile at 12 sessions reached 227.1–233.4 emitted t/s, target 74.81–75.25 ms, versus prior 76.33–76.90 ms. | Folded into 0041; small full-model gain, acceptance varied. |
| Three-route MXFP4 experiment | Local 12-request A/B with 1,000 input and 1,024 output tokens: 205.10 → 191.78 active TG t/s; target ~77.8 → 85.9 ms at full verify width. Subsequent control 205.98 t/s. | Exclude from Edge. |
| Paired padded Q8 experiment | Bit-identical synthetic Q/K at 12/24 rows, 0.1780/0.1740 → 0.1313/0.1318 ms. Full 12-request A/B: 205.98 → 200.00 active TG t/s; full-width target ~76.6 → 75.2 ms. | Mixed result; keep isolated. |
| [#1454](https://github.com/antirez/ds4/pull/1454), 0043 | Exact signed-zero sparse GPU test passed. One actual Nano bank qualified, 4 MiB order map; 12-request AIPerf with opt-in 213.47 active TG t/s and 0% errors. | Retain as optional; no controlled evidence of speedup at 12 sessions. |
| PRs #1454, #1468, #1466, #1426, #1447, #1457 (0043–0048) | Local Nano 12-request AIPerf: 201.38 active aggregate TG, 167.14 E2E TG, 0% request errors, full-width timing windows 214.9–229.4 emitted t/s. Control runs 205.10 and 205.98 active TG. GPU session state, Metal kernels, synthetic Mistral parity including SSD, MTP, TP, vision and snapshots passed (optional NumPy calibration fitting skipped). | Retain upstream features; observed throughput variability, no separate resident speedup established. |
| PRs #1443, #1475, #1465 (0049–0051), integrated nine-PR stack | Nano 12-request AIPerf, 1,000 input / 1,024 output max: active TG 218.50, E2E TG 180.51, TTFT 11.21 s, 0% errors. Full-width 12-session windows 229.9–235.1 t/s, target 74.90–75.97 ms; controls 205.10 and 205.98 active TG. Planned KV per session 1.42→0.73 GiB, initial 0.12 GiB, shared 12-session context workspace estimate 17.94→9.45 GiB. | Retain: full Mistral parity, typed Metal kernels, session state, cross-F16/F32 snapshots and 8,193-token growth passed; optional NumPy calibration fitting skipped. |

#### Local prefill optimization (21 December 2026)

| Candidate | Result and decision |
| --- | --- |
| Prefill chunk sweep, resident Nano, 12 requests, 4096 input / 1 output | Active PP 1176.58 / 1108.64 / 1100.15 t/s at requested 2048 / 4096 / 8192 (actual cap 6553). TTFT 41.76 / 44.32 / 44.66 s, identical 50,143 prompt tokens, 0% errors. Retain 2048. |
| 0052 direct MXFP4 SIMD fragment prefill | Synthetic Nano expert dimensions 2048 rows/512 experts, staged→direct 13.55→12.66 ms up and 16.90→15.17 ms down at four tiles, bit-identical. Model-backed 4K PP 1176.58→1282.33 t/s (+9.0%), TTFT 41.76→38.31 s. Seed-controlled 1K/1024 A/B PP 930.82→1038.45 (+11.6%), active TG 204.13→206.63, E2E TG 166.65→170.95, 0% errors. Full-width target timing comparable; completion lengths varied under adaptive MTP. Permanent GPU up/down parity test passed. Retain. |
| 0052 route-width specialization (folded) | Exact Nano synthetic 1024 rows 21.136→18.201 ms, 2048 rows 36.295→30.764 ms, bit-identical. Model 4K PP 1138.66→1147.33; 1K forward 1021.93→1031.57 and reverse 1073.66→1096.26, zero errors. Retain. |
| Compact indirect expert dispatch (local trial) | Microbenchmark 1024 rows 18.753→18.887 ms and 2048 rows 32.937→33.489 ms. Model 4K PP 1140.35 comparable to 1138.66 control. Reject. |
| Native multi-session PP (local trial) | GPU parity passed including continuation and cancellation. Complete short suffix packing PP-only 1047.30→1164.57 (+11.2%), but mixed workload active TG 174.44 versus prior 206.63 and 4K PP 1039.19 versus 1138.66. Leave isolated. |
| GDP prepared scan (local trial) | GPU bit-exact output, recurrent state and snapshot at 64/257/2048 rows; synthetic 2048-row scan 13.438→9.824 ms. Real 4K PP forward 1153.02→1096.64 and reverse 1001.07→851.07, zero errors. Reject. Host load drifted during these experiments; reverse order confirms regression. |
| 0053 Mistral speculative EOS boundary | Live Nano tool turns at 51,162 and 57,991 tokens stalled for approximately 42 and 49 seconds after decoded EOS; process sampling confirmed a full prefix re-prefill from server_generation_rewind. Retain exactly the already committed closing EOS when checkpoint and block match. Focused server tests cover valid and invalid boundaries. |
| 0053 live long-context validation (21 Dec 2026, 256K launcher) | Actual user model log `/tmp/ds4-bench-logs/mistral5-nano-20261221-222213-18573.log`: 28 decoded EOS tool turns over 50K tokens, all complete within the same logged second; 27 next same-slot requests start at the exact EOS-inclusive prefix, one later request has a different prefix. Example req 76 closes at 133213, req 77 starts at 133213. Previously 42–49 s replay. |
| Plan phase 0 mixed fresh control | 12 requests, seeded 1000/1024, 65000 context, MTP, 2048 PP chunk: active TG 203.10, E2E TG 172.80, active PP 1173.73 t/s, TTFT 9.929 s, 0% errors. Logs `/tmp/ds4-bench-logs/plan-phase0-mixed-12.IE0eZW`. |
| Plan phase 0 4K PP fresh control | 12 requests, seeded 4096/1, active PP 915.95 t/s, input throughput 915.91 t/s, TTFT 53.642 s, zero errors. Host load and absolute throughput varied; use contemporaneous control pairs. Logs `/tmp/ds4-bench-logs/plan-phase0-pp4k-12.OX9VCE`. |
| Plan GDP four-column recurrence (isolated `9d5b96b1`) | Actual Nano 24x128x64: 1/24/64/257/2048 rows exact output/state/snapshot where requested. 2048 micro 9.981→5.738 ms. Model 4K PP forward 1316.82→1243.47 and reverse 1254.89→1230.43, all zero errors. Reject: lower real PP despite micro gain. Results `/tmp/ds4-bench-logs/plan-gdp-cols-ab.console`. Next try shared threadgroup normalization without reducing occupancy. |
| Plan GDP shared threadgroup normalization (isolated `3d7c4496`) | Reuses normalized Q/K and gates locally across four SIMD groups while keeping original two value columns, exact 1/24/64/257/2048 outputs/state/snapshots. 2048 micro 11.330→6.582 ms. Real model 4K PP 1294.70→1265.99 and reverse 1277.65→1230.86, zero errors. Reject. Dense affine parallel composition requires 128x128 transition matrices per head/segment for three Householder updates, increasing work and scratch; tested low-overhead tiled and fused alternatives did not improve end-to-end. `/tmp/ds4-bench-logs/plan-gdp-shared-ab.console`. |
| Plan Nano TensorOps 64x32 expert kernel (isolated `790e5ee5`, runtime MSL lvalue correction `3900ce89`) | Actual 768/4096 dimensions, T67/131 and route tile partitions 2/4 pass bounded-error up/down fixture. 4K PP forward 1316.01→1140.52, reverse 1210.24→1089.53, zero errors. Reject single-buffer staging; double-buffer variant `5f4ca384` next. Logs `/tmp/ds4-bench-logs/plan-expert-pp-ab.console`. |
| Plan route8 MXFP4 (isolated `61840629`, exact fixture correction `651d2586`) | T1–32 route counts/tails, both Nano projections, bit-identical to current pair/quad; staged reference has max relative error 0.0000195 in fixture. T24 12-launch micro up 7.103→7.235 ms, down 7.183→7.223 ms. Real 12cc 1K/1024 active TG forward 202.69→202.96, reverse 196.47→198.42; E2E 169.44→169.16 and 164.10→164.48, zero errors. Neutral within variance and micro slightly slower; reject. `/tmp/ds4-bench-logs/plan-expert-route8-ab.console`. |
| [#1469](https://github.com/antirez/ds4/pull/1469) (open, not applied) | Current Edge 0039 already vectorizes finite/max scan. Adapted PR lane-ID scan `1c2e35d3`; isolated 262144-logit CPU comparison exact with masked inputs, tied maxima and tail lengths, 1000 iterations old 49.96/50.68 ms versus PR 92.28/93.70 ms. Reject overlapping PR; retain existing faster local vectorization. |
| [#1461](https://github.com/antirez/ds4/pull/1461) (open, existing local equivalent) | Edge `ds4_session_payload_bytes` already computes Mistral-specific header, token, logits and tensor payload lengths. Live 256K snapshots succeeded. No duplicate import. |
| Plan snapshot NEON conversion (isolated `9b764fc3`) | Exhaustive 65,536 half and 262,144 F32 inputs including rounding/tails/saturation matched scalar bits. CPU 65,536 values x80 F16→F32 1.80→0.42 ms, F32→F16 6.43→1.54 ms. Actual model cache timing and compatibility pending. |
| [#1471](https://github.com/antirez/ds4/pull/1471) (open) | Write payload once in cache directory and backfill length, avoiding temporary payload plus final file write. Adapt to current eviction and trailer accounting; model snapshot timing pending. |
| [#1439](https://github.com/antirez/ds4/pull/1439) and [#1470](https://github.com/antirez/ds4/pull/1470) (open) | Candidate correctness fixes for clamped activation/extreme router and quality split-attention with one-row scratch, PR source adaptations in `/tmp/ds4-pr-fixes-plan`. Pending Metal parity and model test. |
| Plan phase 4/5 synthetic GPU screens | Batch predictor argmax actual V262144×12 exact, sequential 6.490→batched 3.015 ms (single measured pass, model A/B pending); fused pair norm and independent padded QKV overlap exact. `/tmp/ds4-bench-logs/plan-mtp-parity.log`. |
| Plan MTP batched generic argmax (isolated `a4b383ad`) | 12cc 1K/1024 model active TG 206.64→202.70, reverse 201.49→201.96; E2E 173.88→171.87, reverse 168.23→167.30, zero errors. No gain, reject generic batch sort. New two-pass direct argmax `159ffd31` / `ff5705df` avoids sort/merge ladder for single and batched Mistral. Pending GPU test. Logs `/tmp/ds4-bench-logs/plan-mtp-argmax-ab.console`. |
| Shared generic MXFP4 failure diagnosis | `tests/test_mxfp4_metal` fails baseline with MPP down, passes with `DS4_METAL_DISABLE_MXFP4_MM_ID_MPP=1`, confirmed `/tmp/ds4-bench-logs/plan-mxfp4-no-mpp.log`. Existing source path bug isolated to MPP down; correction under investigation. |
| Plan direct Metal shared-buffer snapshot (`3d46d941` with NEON `9b764fc3`) | Synthetic Mistral snapshot F16 continuation, F32 import and CPU round-trip passed with both flags enabled. Actual 256K growing-context control started; compare actual serialized sizes, save times and restored cache compatibility. |
| Plan starting-source 256K growing conversation control | Real prompts 1398 / 15894 / 66085 / 129134 / 239934; exact live cached previous prefixes 0 / 1399 / 15895 / 66086 / 129135. Incremental PP 1185 (14495/12.23s) / 1167 (50190/43.02s) / 1048 (63048/60.14s) / 899.38 (110799/123.20s) t/s. At 240089 tokens, cached 240062, only 27 PP in 0.120s, 128 TG at 72.34 t/s; 240217-token 4724 MiB disk save 1326.2 ms, peak sampled RSS 53.77 GiB (not full GPU resident accounting). Zero failures. Logs `/tmp/ds4-bench-logs/plan-long-control.GyRLWc`. |
| Snapshot benchmark timing correction | Existing Edge `save_t0` starts after `ds4_session_stage_payload`, so its printed `save=` excludes serialization/staging. The PR #1471 timer includes serialization. Use diagnostic control `622cfec8` with timer before stage for fair complete-checkpoint comparison; same-state payload save/restore fixture `ed8d59a2` isolates conversion cost. |
| PR #1439/#1470 correctness screen | Extreme Mistral squared ReLU and router exact; one-row quality split attention exact; #1470 retained as 0054. Generic fused MXFP4 MoE test `bout` fails identically on baseline and PR candidate (max_abs=1.08545), separate investigation underway. Model regression test pending. |

| 0055 Mistral NEON/direct snapshot | Real Nano 32768-token checkpoint, 703922228 bytes, exact logits and subsequent token after restores. Scalar save 45.862/46.307 ms, restore 77.561/76.408 ms; NEON 16.682/16.796 and 43.459/45.762; direct + NEON 11.898/11.749 and 41.693/39.813. Retain both on Apple Mistral; original M5S1 bytes preserved. `/tmp/ds4-bench-logs/plan-real-kv-perf.log`. |

| PR #1471 complete-timer A/B (0056) | Actual 66K growing Nano, matching snapshots, exact cached follow-up 66213/66240 and 128 output both; 32K save 234.8→105.2 ms, 42K 320.6→124.7 ms, shutdown 363.7→262.0 ms. Control `plan-kv-fair-control.PIjcxe`, PR `plan-kv-fair-pr.zkHnic`; both conversion flags off to isolate disk path. CPU near-tail cache regression passed. Retain single-write checkpoint. |

| 0057 shared Metal MPP scratch bug | Upstream main already has allocation defect: non-packed MXFP4/IQ2 MPP selected while `mm_id_mpp_active` only marked Q4, allocated 8KiB instead of 12KiB for double A/B staging. Correct selected-pipeline flag, no shape downgrade. T48/T64 Nano dimensions exact F16 mids, per-route max 1.67e-6, summed 3.10e-6. Previously failing generic fused MoE max 1.08545 now 1.19e-7, PASS. `/tmp/ds4-bench-logs/plan-mpp-fix.log`. |
| Phase 2 DSA warmed exact screen | Tiled selector exact at actual 64K/262K, H4/8 T1/2/16, 2.18–3.36→1.53–2.72 ms. Shared H4/T2 16K 1.89→1.75, 64K 1.83→1.87, 128K 2.04→2.33 ms. Query-first H4/T128 32K 2.87→1.73, 64K 3.22→3.33 ms with exact causal scores and selected IDs. Real model evaluation next. Logs `plan-dsa-warmed.log`, `plan-dsa-query-parity.log`. |
| Phase 4 MTP direct argmax screen | Warm V262144 T12 exact including ties: original 1.30–1.55 ms, generic batched 0.93–0.94, direct two-pass 0.173–0.182. Real model A/B underway. `/tmp/ds4-bench-logs/plan-pairbatch-parity.log`. |
| Phase 6 native prefill parity | Synthetic F32 mini Mistral MoE/MTP fixture passed both standard and quality packed independent continuation, max logits difference below 1e-5. Model benchmarks pending. `plan-native-parity.log`. |

| Phase 4 direct argmax 12cc mixed (512 max) | Warm micro 8x faster, but A/B active TG 213.45→210.02 and reverse 212.79→211.35, E2E 152.76→152.96 and 153.44→154.26, all zero errors. Full-width draft ~5.7→4.7 ms offset by target variation. No 12cc end-to-end gain established; evaluate smaller single/6-session path before decision. `plan-argmax2-*`. |

| Phase 1 double-buffer TensorOps MXFP4 (5f4ca384) | Actual Nano 12cc 4K PP: forward 1208.34→1050.07, reverse 1256.03→1071.98 t/s, zero errors. Exact/bounded kernel parity passed, but both real orders regress 13–15%. Reject. Logs `plan-expert-double-*`. |

| Phase 2 real 66K DSA screen | Exact same 66085-prompt and 66260 cached follow-up, 256 output, control/tiled/query-first 50K incremental prefill 40.958/40.988/41.374 s; cached TG 84.62/84.60/84.35 t/s. No real 64K gain despite micro selector improvement. Profile at 16K: 72 PP calls score 118.44 ms, select 44.62 ms, attention 793.79 ms; 304 decode calls 52.46/59.91/54.94 ms respectively (diagnostic wall time includes barriers). Attention is main PP stage; inspect traffic, test near-256K cached decode separately. Logs `plan-dsa-long-*`, `plan-dsa-stage-profile.*`. |

| Phase 6 initial-only native short pack (4096 scratch/budget) | Actual 12cc PP 1K/1: baseline PP1 1127.57, PP4 1201.10, candidate PP4 1228.45 t/s, one 2077-row group at 1505 t/s. Mixed 1K/512 PP 1165.50→1099.34, active TG 222.98→220.21, E2E 162.85→158.74, all 0 errors. Candidate only packs the first group because first prefill completion registers a generation before any decode actually runs. New bounded initial-burst guard `02ec6c58` permits pack while no generation has taken a decode turn and no grace is configured; server tests pass, retest. Logs `plan-native-short-*`, `plan-native-mixed-*`. |

| Phase 6 initial-burst policy (02ec6c58) | Real 12cc: 1K/1 PP 1319.18 (PP4 same-cap control 1201.10, PP1 1127.57), four groups at 1374–1496 t/s. 1K/512 mix PP 1165.50→1232.31, active TG 222.98→228.12, E2E 162.85→168.69. Reverse full 1K/1024 mix PP 1119.13→1252.57, TTFT 10428.66→9285.87 ms, active TG 212.71→211.50, E2E 178.11→180.15, zero errors. Candidate long 4K/1 PP 1299.49, matched long control and staggered tests running. Logs `plan-native-burst-*`. |

| 0058 native initial-burst prefill final gates | Matched 4K/1 long scalar control 1316.20 vs candidate 1299.49 (−1.27%, within observed run spread). Actual 12-worker staggered 24 requests, short 130 and long 6466-token prompts, wall 70.47→67.90 s, aggregate 15.64→16.05 completion t/s, TTFT 17.63→17.58 s, all requests successful. Some second-turn greedy lengths differ after alternative chunking; synthetic packed normal/quality logits bounded <1e-5. Retain bounded feature, no native packing once a current generation has executed a decode turn. Cancellation and integrated tests pending. `plan-native-staggered-*`. |

| Vision upstream #1430/#1464/#1463 screen | Weight-free grouped-query attention passes 27/255/256/259/1531 rows, 2–16 heads, max error 5.61e-7. Actual embedded Nano CPU/Metal embedding fixture fails at 140x112 both starting Edge relL2 0.009646167 and #1430/combined 0.009655713, smaller cases within 0.0011. Upstream #1440 fixes BF16 matrix activation staging using half, including overflow above 65504 in vision FFN; adapting with scaled-row regression before accepting vision changes. Actual full-image A/B underway. Logs `plan-vision-parity*`. |
| PR #1439 + 0057 correctness | Shared generic fused MXFP4 fixture fully passes with both fixes, previously failed before 0057. Model regression screen remains. `plan-pr1439-final-parity.log`. |
| Phase 1 bulk expert host encoding | Candidate `a8e8d6a1` grouped up/down with preserved geometry and intervening barrier passed complete GPU session-state test including exact actual Nano-shaped fixture, actual model pending. `plan-expert-bulk-parity.log`. |

| Vision real-image baseline (embedded Nano) | Seven encodes per fixture (one warmup, six median), 1000×800 text 9805.73 ms, spatial 9872.11, 1200×700 diagram 10406.02, 1400×900 screenshot 20258.78, 512×507 earth 1862.36. Every image repeat byte-identical. Live process sample confirms CPU `m5_vis_mm_mt` dominates projector time. PR1430-only and full candidate next. `plan-vision-bench-ds4-edge-m5-vision-baseline.log`. |

| PR #1430 actual isolated projector | Text 9805.73→6230.11 ms, spatial 9872.11→6226.93, diagram 10406.02→6616.10, screenshot 20258.78→14655.85, earth 1862.36→809.45; 28–57% lower full-file encode latency. Each candidate repeat byte-identical, but baseline and candidate hashes differ (GPU projector arithmetic), CPU/Metal 140×112 reference still has baseline drift until #1440. Full fixed candidate in progress. `plan-vision-bench-ds4-edge-m5-vision-pr1430-only.log`. |

| Full upstream vision chain #1430+#1464+#1440, actual embedded Nano | Text 3190.41ms (baseline 9805.73), spatial 3104.78 (9872.11), diagram 3454.11 (10406.02), screenshot 6285.83 (20258.78), earth 589.74 (1862.36). Repeated embedding hashes are identical within each variant; approximately 67–69% latency reduction for all five fixtures. Actual CPU/Metal reference and finite screenshot gate in progress. `plan-vision-bench-ds4-edge-vision-pr1430-1464.log`. |

| Vision #1440 validated correctness and retained #1430/#1464/#1463 | Actual 140×112 embedded Nano CPU/Metal worst relative L2 starting Edge 0.009646167, pre1440 stack 0.009655713, final F32 0.000187914; smaller cases 8.82e-6 or better, full and truncated layer tests pass. Scaled BF16 input >65504 regression plus GLM KDA GPU test passes. Actual screenshot fixed encoder 6100.79 ms, nonfinite=0, repeated hash `9d4a0ed6a36f5aaf`. Retain PRs as 0059–0062; raw float exponent finite assertion added for fast-math test. `plan-vision-f32-final-parity.log`. |

| PR #1434 correctness (0063) | GPU session-state fixture passed; actual Metal synthetic mini Mistral server greedy `ignore_eos` MTP vs plain exact text/finish/completion count (6 tokens). Correct upstream fixture comparison to expected committed row. Retain to materialize stale host logits before stop filtering, sampling, logprob/copy and snapshot. Full Python suite initially lacked `ds4` in candidate worktree; targeted server case ran and passed, integrated full suite pending. `plan-pr1434-gpu-state.log`, `plan-pr1434-ignore-eos.log`. |
| Vision attribution and numerical check | Pre-1440 grouped attention screenshot 6192.92 ms versus PR1430-only 14655.85, same candidate hash `85b63fba4fa0936f`. #1440 fixed hash and reference quality; raw-exponent scaled fixture passes even with fast-math. `plan-vision-pre1440-screenshot.log`, `plan-vision-raw-finite.log`. |
| NEON saturation follow-up | Alternative numeric SIMD clamp bit-exact on CPU including qNaN/sNaN, ±0, infinities, tails and saturation, but 1.26 vs retained 1.27 ms at 80×262144 values; no benefit. Shared F32 staging is required for F32→F16 restore, existing direct writes already skip tensor copy. Reject. |
| Phase 2 eight-head shared attention first fixture | `5da04617` failed bitwise comparison at actual Nano H16/D256/T32/top-k2048. Investigating before any real-model benchmark; no import. `plan-dsa-oct-parity.log`. |

| PR #1439 real model screen | 12cc 1K/512 integrated control vs PR: active PP 1194.38→988.55, active TG 212.19→170.69, E2E 158.05→128.35, full-width target ~78→100ms; 0 errors and extreme numerical fixture passes. Reject this implementation as-is. New isolated safety-preserving `e3726d45` uses one-pass unsigned local candidate selection plus branchless positive activation, tests pending; retain only if correctness and throughput recover. `plan-pr1439-integrated-*`. |

| Phase 4 direct argmax single/small | 6cc 512 active TG 120.68→119.89, E2E 92.84→94.92 (neutral); 1cc/512 active 70.75→72.23, E2E 60.54→61.68; reverse 1cc/1024 active 86.72→87.36, E2E 80.45→81.08, zero errors. Scoped candidate `04957ead` keeps native batched path, uses two-pass GPU reduction for sequential M5 predictor/verification only; integrated fixture and model checks pending. `plan-argmax1-*`, `plan-argmax6-*`. |
| Phase 5 batch pair normalization | Actual 12cc 512 control→pair active TG 183.11→185.71, E2E 135.56→131.53, zero errors; exact fixture, no useful mixed improvement. Reject pair-normalization candidate. `plan-fusion-pairs.oYXbtn`. |
| 0064 batch QKV overlap | Exact T24/E3072 GPU fixture; full-width target from ~92–93 to ~87–89ms forward. Actual 12cc 512 forward active TG 183.11→191.70, E2E 135.56→135.49; reverse active TG 206.21→212.87, E2E 149.35→154.47, all zero errors. Retain on M5 12–31 Q8 rows with independent outputs; `DS4_M5_BATCH_QKV_OVERLAP=0` opt-out. Logs `plan-fusion-*`. |
| Phase 6 cancellation test refinement | 25-token native packed run completed all ten exact clients and follow-up and trace contained one prefill cancellation and one generation cancel after 3 tokens; shared trace interleaving invalidated per-request block parser. First 1K rerun warmed a disk checkpoint via reference request and tested after-restore cancellation instead of packed prefill. Driver corrected to omit warmup, rerun with min checkpoint > prompt. `plan-native-cancel.KpH4h7`, `plan-native-cancel1k.IIR0yU`. |
| Phase 2 oct mismatch diagnostics | 121686 bit differences across 131072 float values, no nonfinite, max absolute 1.49e-8, first 0.00316209137 vs 0.0031620909. Tiny cross-kernel floating rounding. Expand bounded fixture and evaluate real model before retaining. `plan-dsa-oct-diagnostic.log`. |

| PR #1477 actual 47K visible tool continuation (0065) | Both initial calls same 47130 prompt tokens, 91 completion, one tool, ~38.8s. Original visible-only replay cached 40960 and regenerated 6189 prompt tokens, 6.270s total. Candidate preserves 47222 EOS-inclusive tokens and evaluates only 9 new tokens, PP 0.042s, total 0.562s (42 output vs previous 57). Retain PR's own source commit with suffix starting after EOS; stacked #1433 rewind is unnecessary and omitted. Server tests passed. `plan-pr1477-tool-control.UrXyqW`, `plan-pr1477-tool-candidate.ky3wZr`. |
| Phase 6 actual cancellation | Corrected trace parser and cold driver: 25-token 12cc all ten exact greedy successes, both real prefill and TG cancellations and exact fresh follow-up. 1025-token 12cc packed case all ten clean length=128, both cancellation stages confirmed, exact follow-up; 4/10 hashes identical to reference, six share a coherent alternate continuation, consistent token counts. Investigate same uninterrupted control to isolate batch numerical variation. `plan-native-cancel-short-final.ETNmH5`, `plan-native-cancel-cold1k-candidate.XQVfOx`. |
| Phase 2 expanded oct fixture | Five F16/F32 quality dense/sparse shapes (T32/33/48, K0/1/257/2048), max absolute <=8.94e-8, RMS <=4.56e-9, zero nonfinite. Bounded parity passes after measuring actual floating-point drift; real long PP next. `plan-dsa-oct-bounded.log`. |

| Phase 6 cancellation and greedy variation control | Actual 1025-token canceled scalar control: 10 successful, 9/10 exact, two response hashes `6cee2abe…`/`c7c1e027…`; same two hashes in native packed canceled case (4/10 reference exact), same exact follow-up hash `6cee2abe…`. Uninterrupted native 12-request burst also produces two coherent alternatives (one shared hash), all same length/usage and no cancellation markers. Thus strict cross-slot text equality is not stable even without native packing or cancellation; cancellation lifecycle itself passes (short exact, 1K both real cancellation stages and successful clients, exact follow-up vs scalar). Keep strict diagnostic reporting variant; no hidden failure. `plan-native-cold1k-control-repeat.87ww9u`, `plan-native-cold1k-uninterrupted.ebjXQZ`. |

| Moved PR #1466 new head `d45a66a04731` | Added FFN scratch reuse for GDP and DSA aux when 10980 floats/row fit MAX_FF 12288. Nano saves 85.78 MiB at 2048 rows, 171.56 MiB at 4096 (independent of context). Agent adapted existing SSD scratch budget and unified allocator/estimator with CPU fixture. Actual Nano same-binary 4096×262144 F32 quality logits (4GiB) separate/shared byte-identical SHA256 `b9ef77c941e08fc73c5588ef7d82e4e0daa2a4d26b3b54a9736683e4cecacecf`; CPU and GPU session state pass. Server throughput and owning 0045 reroll pending. `plan-pr1466-nano-alias.log`, `plan-pr1466-gpu-state.log`. |
| PR1456 Mistral history draft adaptation | 8 repeated greedy edit turns 1cc exact text/reasoning/counts, 57.45→62.80 aggregate t/s (+9.3%), 85 matches/81 bypass/76 accepted/5 rejected/4 stop fallbacks. 4cc 32 requests all exact, 84.19→84.96 (+0.9%); per-slot bypass acceptance 94–96%. Less repetitive long comparison pending, preserve greedy-only verified state. `plan-lookup-1-*`, `plan-lookup-4-*`. |
| Phase 1 bulk expert encode | Actual 12cc 4K PP 1275.79→1159.11 (−9.1%); reverse mixed 512 active TG 179.17→187.58, E2E 128.49→134.19, PP 876.10→906.56. Exact kernel parity. Refine to resident decode only (`2031bbfc`) to avoid PP regression, measure same binary. `plan-expert-bulk-*`. |
| PR1439 refined correctness | One-pass `e3726d45` reverse real 12cc active TG 203.11→213.26, E2E 152.40→158.00, PP 1170.24→1174.67, zero errors; extreme fixture exact. Further nonfinite selected weight correction `763625c8` mixed +Inf/finite/−Inf/NaN, all−Inf, allNaN GPU fixtures all exact; final model screen pending. `plan-pr1439-fast-*`, `plan-pr1439-nonfinite-parity.log`. |
| Phase 4 scoped direct argmax integrated screen | Specific M5 one/two-row V262144 exact GPU fixture incl +Inf/NaN/ties passed, 12cc native path active 202.73 vs recent control 203.11, full-width target similar. Single final candidate 78.54 vs same-binary control85.93 in one ordering, contradicts small original 2.1%/0.7% gains. Retest before retention. `plan-single-integrated-*`. |

| Phase 2 oct attention real-model screen | Actual 1-session 66K growing Nano: 14.5K incremental PP 11.436→13.164s; 50.2K 44.138→51.573s, cached TG 75.33→71.48 t/s, all successful. F16/F32 bounded parity passes but doubled head-group footprint likely reduces occupancy. Reject oct. `plan-dsa-oct-long-control.iZVVee`, `plan-dsa-oct-long-candidate.sNTtxM`. |

| PR1456 generic long greedy comparison | Actual 2-session 16K growing-context output, all six response hashes/usage exact against baseline. Long prefill+decode 29.18/28.92→29.34/28.95s; cached 256 output requests 5.31/5.48→5.45/5.67s. Only 21 matches/19 accepted, long cached decode 2.7–3.5% slower. Retain repeated-edit optional mode only (single repeat +9.3%, normal sampled path untouched); integrated source adaptation and tests pending. `plan-lookup-long-control.3IoBQg`, `plan-lookup-long-candidate.XmvcfR`. |

| PR #1439 final adaptation (0066) | Original regression corrected with one-pass unsigned expert scan, bounded branchless activation, and finite normalization for selected NaN/−Inf or wholly degenerate rows. GPU squared ReLU/router/ties/mixed nonfinite/all−Inf/allNaN exact. Final 12cc 1K/512 candidate→control order: active TG 192.72→200.29, E2E 140.72→144.21, PP 1004.12→989.89 (−1.4%), all zero errors. Earlier one-pass reverse also 203.11→213.26. Retain adapted PR, no supplemental patch. `plan-pr1439-safe-final.ZxNRcu`, `plan-pr1439-safe-control.C99rHL`, `plan-pr1439-nonfinite-parity.log`. |
| Phase 4 context policy first pass | Actual 2cc 16K MTP on/off, cached 256 tokens: existing adaptive 5.05/5.07s, context-aware 4.90/4.97s, plain no MTP 5.49/5.62s. Five of six response hashes identical; one cached output differs with verified schedule while token usage remains exact. Reverse-order policy comparison pending. `plan-mtp-context-*`. |

| PR #1456 retained as 0067 | Repeated 1/4cc exact model evidence and generic long exact with modest slowdown led to explicit opt-in only. Source cleanly adapted over 0063 logit coherency, 0058 native prefill, 0064 QKV overlap and retained EOS. Integrated CPU session test passes; final GPU/repeated-edit check pending. |

| Phase 1 resident-only bulk expert encoding refinement | Actual 12cc 1K/512 same-source control→candidate active TG 200.92→199.28, E2E 144.94→143.50, PP 996.35→986.08. Neutral/slightly slower after earlier broad mixed apparent gain and real 4K PP regression. Reject. `plan-expert-tg-only-control.FDuBMs`, `plan-expert-tg-only-candidate.9mMZHY`. Phase 1 distinct TensorOps, route reuse and bulk encoding avenues exhausted with model evidence. |

| Final scoped single argmax candidate reject | Actual same-binary 1cc/1024 direct candidate vs control 78.54 vs85.93 active TG, E2E 72.97 vs79.70; retry direct75.48 vs76.28, E2E70.03 vs71.08. Original isolated 0.7–2.1% apparent wins did not reproduce on current integrated source. Direct kernel exact and low micro latency, but no repeatable model gain. Reject. `plan-single-integrated-*`. |

| Phase 4 context policy reverse | 2cc 16K cached 256-token decode candidate 4.930/4.939s, default control 4.859/5.005s (neutral). First-order +2–3% not repeated; MTP-off first-order 5.492/5.617s confirms ordinary MTP benefit. Reject new context bucket policy, retain existing adaptive schedule. `plan-mtp-context-reverse-*`. |

| Integrated PR1456 validation | Candidate rebuilt with 0063/0064/0065, GPU session-state and server unit tests pass. Real repeated 1cc eight turns all exact vs original control, 62.61 vs57.45 completion t/s (+9.0%), confirms opt-in benefit after integration. `plan-history-integrated-gpu.log`, `plan-history-integrated-repeat.lajU1h`. |

| Moved #1466 actual server A/B | Same binary forced separate/shared, 262144 configured context, 4096 prefill, 12cc. 4K/1 active PP 1216.44→1186.31 (−2.48%, within observed control variability). Reverse 1K/512 active TG 193.08→202.52, E2E 139.89→146.23, PP 981.03→1012.29. Both actual allocation paths logged `floats=10980 capacity=12288 rows=4096`; 171.56 MiB savings per full prefill workspace, exact actual 4GiB logits, all zero errors. Retain updated head in owning 0045; rerolled in original owner steps. `plan-pr1466-shared-*`. |
| Moved #1444 new `e43a903f5e86` | Live head extends M5 Ultra split DSA selector cutoff 32→64 and adds exact 63/64/65 boundary test. M5 Max cutoff remains 16, other devices remain 2; adapt owning 0031 and test Metal fixtures. No M5 Ultra hardware present, performance on that device unmeasured. |

| Integrated starting-source control, actual 256K configured context | Source `548eb532`, 2048 prefill cap, PP1, 1K/1024 mixed. 1cc active TG 75.69, PP 1031.27, E2E TG 70.52, TTFT 0.970s; 6cc TG 150.82, PP 1070.02, E2E 131.71, TTFT 5.415s; 12cc TG 185.95, PP 1070.78, E2E 157.06, TTFT 10.891s. All requests successful. Fresh control replaces cross-time comparison for final 256K configuration. `plan-final-baseline-mixed-1.q3n9OG`, `plan-final-baseline-mixed-6.M8tkQc`, `plan-final-baseline-mixed-12.Jih8Sn`. |
| Moved #1444 GPU validation | Updated 64-row Ultra cutoff fixture builds and `./ds4_test --metal-kernels` passes on actual M5 Max (`plan-pr1444-metal-kernels.log`); Max cutoff remains 16, Ultra runtime speed unmeasured. Owning 0031 rerolled. |
| Integrated starting-source short/medium PP controls | 256K configured context, 2048 cap, PP1, OSL1: 12cc 1K/4K active PP 948.79/1056.18 t/s, TTFT 12.625/46.516s; 16K 1cc/12cc PP 1079.01/1088.05 t/s, TTFT 15.184/180.674s. All zero request errors. Logs `plan-final-baseline-pp-1000-12.xXTrpG`, `plan-final-baseline-pp-4096-12.GOaCjE`, `plan-final-baseline-pp-16384-1.NunHco`, `plan-final-baseline-pp-16384-12.k2mmRs`. 32K 1cc/12cc active PP 1045.68/1032.71 t/s, TTFT 31.336/380.732s, zero request errors, logs `plan-final-baseline-pp-32768-1.RRyxLJ`, `plan-final-baseline-pp-32768-12.ZM1JT6`. |
| Integrated final default mixed, 1/6cc | Source tree `1e90c0be97ba`, 256K context, cap4096, PP4/native burst, OSL1024. 1cc TG74.16/PP1005.01/E2E69.07/TTFT0.995s vs control 75.69/1031.27/70.52/0.970s. 6cc TG150.48/PP1095.00/E2E131.89/TTFT5.271s vs 150.82/1070.02/131.71/5.415s. All zero request errors. `plan-final-edge-mixed-1.sAAMtJ`, `plan-final-edge-mixed-6.Oi3hlr`. |
| Integrated final default 12cc mixed and short PP | 1K/1024 active TG 198.96 (+7.0%), E2E TG 167.27 (+6.5%), active PP1060.93 (−0.9%), TTFT10.992s (+0.9%). 1K/1 active PP1232.56 (+29.9%), TTFT9.716s (−23.0%). All zero request errors. `plan-final-edge-mixed-12.2vgKTJ`, `plan-final-edge-pp-1000-12.n7OkoT`. |
| Integrated final 4K/12cc and 16K/1cc PP | 4K/12 active PP1259.11 (+19.2%), TTFT39.017s (−16.1%); 16K/1 active PP1292.15 (+19.8%), TTFT12.680s (−16.5%). All zero request errors. `plan-final-edge-pp-4096-12.opaeRD`, `plan-final-edge-pp-16384-1.IHGHfP`. |
| Integrated final 16K/12cc PP | Active PP1252.74 (+15.1%), TTFT156.921s (−13.1%), zero request errors. `plan-final-edge-pp-16384-12.B3QBcB`. |
| Integrated final 32K/1cc PP | Active PP1269.67 (+21.4%), TTFT25.808s (−17.6%), zero request errors. `plan-final-edge-pp-32768-1.qcxPCt`. |
| Integrated final 32K/12cc PP | Active PP1243.19 (+20.4%), TTFT316.270s (−16.9%), zero request errors. `plan-final-edge-pp-32768-12.09QLGK`. Final short and medium suite passed all 9 runs. |
| Final CPU build guard correction | Owning 0001.52 (#1156) declared GGUF-type test inside GPU-only guard, leaving CPU test dispatch with undeclared symbol. Isolated CPU build failed before relocation, then `make -j4 cpu ds4_test_cpu` and `./ds4_test_cpu --gguf-types` passed. Full 120-step replay tree `7fac8e338a7aa78ce75ca8b307fb9d680296f244`; only test-file declaration/wrapper relocation vs benchmarked source. All 67 live PR heads and upstream main checked at `f58b7046`, zero moved/missing. |
| Integrated 256K growing conversation and first restart diagnostic | Actual 1398/15894/66085/129134/239934 prompt tokens; live prefix reuse exact 0/1399/15895/66086/129135. Incremental PP 14495/12.04s, 50190/40.61s, 63048/56.31s, 110799/110.347s (1004.09 t/s vs control 899.38, +11.6%). Final cached turn reused 240062/240089, PP 27/0.104s, TG128/1.541s (83.09 vs control72.34, +14.9%). First disk hit 235631 tokens, 4859932915 bytes, 348.6ms; strict response/usage failed because driver saved payload referencing mutable message list, appended terminal assistant response after request. Server log confirms terminal assistant converted to user, prompt 240064 vs intended239934. Reproduced driver aliasing; corrected `completion_payload` list snapshot and reconstructed original artifact from validated exact appended response, preserving failed artifact. Replay corrected request with cloned same cache prefix next. `plan-final-edge-restart240k.jTH2bL`. |
| Corrected actual 240K disk restart | Identical original prompt239934 and output128, exact content/reasoning/response hashes, finish and usage counts, dashboard 1 KV hit/4859932915 bytes, restored235631 tokens in445.1ms with 4303 suffix PP in4.358s, TG128 at78.73 t/s, full request6.449s. `plan-final-edge-restart240k-exact.MR1DCP/restore.json` passed every check. Benchmark-only cache trimmed to selected prefix for isolated same-prefix DSA trials. |
| Phase 2 near-240K same-binary DSA A/B | Final-source candidate `2c7d87b6`, exact tiled/shared/query-first fixtures passed on M5 Max. Six isolated copy-on-write replays from identical 235631-token prefix, original 239934/128 request: all exact response/usage/disk-hit checks pass. Control A/B TG82.11/82.06, tiled A/B79.48/79.62 (−3.1%), shared80.40 (−2.1%), query-first82.17 (neutral). Suffix PP3.977–3.986s control, 3.963–3.966s candidates; full E2E5.984–6.035s, no actionable gains. Reject all three variants, retain measured #1444/#1466 owning patches. `plan-final-dsa240-*` fixtures and runs. |
| Final long tool-turn starting control | 7000 source lines rendered167130 tokens, accepted one tool call, completion91, first request158.976s. Visible-only assistant/tool continuation prompt167149 restored163840 from disk (374.5ms), replayed3309 PP in3.374s, generated64, request5.436s. `plan-final-baseline-tool-long.EYR9Zf`. Final integrated comparison running. |
| Integrated 167K accepted EOS/tool continuation | Same first prompt167130 and generation91, one tool call, first request157.062s. Visible-only follow-up reused resident167222 of167231, prefilled only9 tokens in0.049s, generated51 and accepted stop in0.732s vs baseline5.436s (−86.5% request latency, PP3309→9; finish/length differ due retained hidden prefix). No disk lookup or full-prefix rewind, correct usage and tool lifecycle. `plan-final-edge-tool-long.xmdvP5`. |
| Final 64K multi-session PP, 2cc | Configured262144, actual66706/66757 prompt tokens, active PP1163.53, TTFT112.642s, zero errors. Peak sampled process RSS53.13 GiB (does not measure all GPU residence), memory free48% near finish. `plan-final-edge-pp-65536-2.fOnFWQ`, `plan-final-64k-memory.log`. 6/12 running. |
| Final 64K multi-session PP, 6cc | Actual aggregate 399799 prompt tokens (mean66633.17), active PP1154.95, TTFT340.439s, zero errors. Peak sampled process RSS56.57 GiB. `plan-final-edge-pp-65536-6.WsYGfJ`, `plan-final-64k-memory.log`; 12cc running. |
| Final 64K multi-session PP, 12cc | Actual aggregate799269 prompt tokens (mean66605.75), active PP1155.39, TTFT680.638s, zero errors. Peak sampled RSS61.52 GiB; across sweep min system free41%, min disk free89.34 GiB vs initial141.12, with benchmark cache automatically removed. `plan-final-edge-pp-65536-12.izKdeZ`, `plan-final-64k-memory.log`. Full context plan 35.35GiB shared context buffers/51.37GiB resident model, progressive actual allocation lower; observed disk budget restricts larger concurrency with continued snapshots. |
| Final actual Nano image-conditioned disk restart | Three fresh Metal servers with native batching1 and MTP, 8192 context, real `text.png` followed by changed `earth.jpg`. Initial4113 prompt/16 output; identical request restored all4113 from disk-vision in10.2ms, zero new PP, exact message/reasoning and canonical usage. Changed image correctly rejected disk-vision and reused only1998 pre-image text tokens, canonical usage3382/16. `plan-final-image-kv.console`, `/tmp/ds4-nano-vision-kv-restart.6_m2qtln/report.json`; reproducible driver `bench-mistral-vision-restart.py`. |
| Actual near-240K DSA stage profile | Final-source instrumentation `4fb44084`, no checkpoint writes, 13384 stage samples across actual 1398→15894→66085→129134→239934 + cached240089. PP score/selection/attention percentages of synchronized DSA stage wall time: <16K 12.9/4.7/82.4; 16–64K 33.1/14.0/52.9; 64–128K 46.5/21.6/31.9; 128–192K 57.8/18.7/23.5; 192–240K 60.9/19.9/19.2 (8803/2882/2776ms); near240K TG 43.1/29.7/27.2. Profile overhead includes barriers, only stage attribution. `plan-final-dsa-stage-profile.IE952R`, `plan-final-dsa-stage-profile-aggregate.csv`. High-width score dominates; evaluate longer high-context query-first PP A/B independent of profiler before final rejection. |
| High-width query-first PP real A/B | Same final-source binary, no disk IO, actual growing context 16/64/128/240K. Stage request seconds control→candidate10.654→11.196,38.434→39.392,55.566→53.242,106.566→106.245; cached generation1.619→1.626. All six response hashes and full usage identical. Near240K +0.3%, overall neutral, reject query-first even for longer high-width PP. `plan-dsa-highpp-query-0.cTXfR2`, `plan-dsa-highpp-query-1.Ey6crD`. Investigate distinct Q64 intermediate score tile (high-width score tiles often divisible16 but not32, current Q32 fallback). |
| Upstream #1432 review and forced-stop regression | Live head `42466df41cb9` still open. Existing 0053 retained committed EOS and 0065/#1477 visible-history reuse address the old speculative-stop rewind, preserving accepted pair work. Isolated fixture `36f924a7` verifies accepted EOS, rejected EOS and accepted non-stop pair on CPU and Metal, exact output/finish/count and accepted-EOS trace; all passed. No additional production patch needed. `plan-pr1432-forced-stop-metal.log`. |
| Upstream #1429 isolated scalar checkpoint candidate | Live head `4221456af38c`, candidate `a2bbea52`; relative cap chunking on resumed scalar suffix misaligns original boundary (17→33 instead of32), and progress callbacks previously lacked valid logits. Candidate aligns cap frontier, makes coherent text checkpoint before callback, preserves aligned SSD pair dispatch, vision wrapper compatibility and native batching. Actual Nano Metal fixture cap16 cancellation at absolute32, staged payload restore and exact continuation top logits/argmax passed. `plan-pr1429-scalar-checkpoint.log`; actual server interrupted-prefill A/B pending. |
| Final 128K/2cc capacity test | Actual133402/133488 input, 266890 aggregate prompt tokens, active PP1160.81, TTFT225.819s, zero errors. Peak sampled process RSS54.46GiB, min system memory free46%, sampled disk free132.66→96.24GiB (36.42GiB checkpoint growth before shutdown). `plan-final-edge-pp-131072-2.jVH6am`, `plan-final-128k-memory.log`. Six 128K requests extrapolate ~109GiB pre-shutdown snapshot growth + ~15GiB final snapshots, against ~133GiB free, leaving <10GiB for OS and write temporaries; twelve exceed disk capacity. Likewise two near240K would approach available space (single240K checkpoint set used ~60GiB). Tested default checkpoint policy at highest safe measured long concurrency: 12×64K, 2×128K, 1×240K; no claim for larger simultaneous contexts. |
| Phase 2 distinct high-width Q64 scoring candidate | `7f3116c4` opt-in `DS4_M5_DSA_SCORE_Q64=1` uses intermediate query tile when Q128 cannot evenly divide T but Q64 can (H4 16 query rows, H8 8); existing path otherwise. Exact causal/tie/selected-ID H4/T272 and H8/T264 at width240K F16 plus existing cases passed M5 Max `--mistral5-dsa-exact`. `plan-dsa-q64-exact.log`. Actual high-context PP same-binary A/B running. |
| Phase 2 Q64 actual model A/B | Same binary `7f3116c4`, no disk writes, full identical 16/64/128/240K sequence, all six exact response hashes and usage. Request seconds control→Q64 10.056→10.858,38.735→39.333,53.676→54.056,104.821→105.852; cached1.628→1.628. High-width PP −1.0%, no measured gain; reject distinct intermediate tile. Ultra query-first override would also require an additional mid-tile guard before any adoption; no change shipped. `plan-dsa-highpp-q64-0.Y5EGvu`, `plan-dsa-highpp-q64-1.X30PoL`. Phase 2 complete after exact tiled/shared/query-first/octet/Q64 alternatives and current upstream DSA updates. |
| #1429 actual server harness diagnostic | First interrupted-prefill A/B control rendered16140 tokens and did persist continued checkpoint10240 despite CLI interval2048; harness incorrectly waited for store after2048 and then for a missing scalar-prefill `client disconnected` log (actual cancellation trace uses `cancelled during prefill`). Stopped the owned test process after store/connection close, preserved logs; no candidate inference or comparative claim. `plan-pr1429-scalar-ab.console`, `/var/folders/6w/tgkcg9k96gjdrvkt8q7bmp8w0000gn/T/ds4-m5-scalar-ab-8x04dxbi/control-interrupted.log`. Correct harness to cancel at equal actual frontier and verify trace. Direct actual Nano checkpoint fixture already passed. |
| Upstream #1446 buffered image-tool retry actual A/B | Live head `f98b224c98e9`; model-free CPU/Metal server helper tests passed. Diagnostic-only build `57ab85b6`, forced one parsed tool rejection. First 64 output budget truncated reasoning before call (no actual retry; `plan-pr1446-actual-ab.console`). Repeated same real earth image + 9651-token prompt with512 budget: both produce valid `describe_image` tool calls. Control restored from start0/images0 for retry prompt9773, lost image match; request17.450s. Fixed start9755/images1, appends18, keeps image fingerprint, request11.453s (−34.4%). Tool description differs as expected from loss vs retained conditioning. Complete server logs/requests/traces/timing `/tmp/ds4-pr1446-actual-ab-512-20261222`. Retain production request-aware sync only, no diagnostic hooks. #1437 streaming and #1472 no-think closure are distinct current gaps identified by live PR triage. |
| Final native cancellation rerun | Actual12cc, 25-token and1025-token cold workloads at256K context, cap4096 native initial burst. Both passed 10/10 exact successful responses/usage, two client cancellations covering prefill and decode, exact fresh follow-up, trace counts. Long run min-disk-cache2048 avoids cached prefill. Earlier cross-slot variation remains documented; both final runs were exact. `plan-final-edge-cancel-short.hEqCGI`, `plan-final-edge-cancel-1k.FZidAx`. |
| #1429 actual equivalent-frontier cancellation A/B | Corrected harness uses trace cancellation and same completed4096 frontier. Real16140-token prompt, old store0/hit0/replay16140, candidate store4096/hit4096/replay12044, exact response/finish/canonical usage vs cold control for both. Restore11.732→8.916s (−24.0%), actual direct Nano fixture also passed. `plan-pr1429-scalar-ab-v2.console`, `/tmp/ds4-pr1429-actual-ab-v2/result.json`. Retained narrow upstream adaptation as 0068/PR1429 source `62504e44`; no blanket image rejection or paired-SSD downgrade. |
| #1446 production integration | Direct request-aware multimodal sync simplified to12 inserted/4 deleted source lines, model-free server suite passed and separate forced actual diagnostic proved preserved image context. Retained 0069/PR1446 source `3d3615ab`; excludes all diagnostic hooks and test-only abstraction. |
| #1452 actual Nano preprocessing/migration integration | Upstream `688d7c17fd0c` + Mistral-only image fingerprint domain `mistral-common-area-v1`. Independent actual area reference passed, Metal/CPU relative L2 max0.000187914, zero nonfinite. Same-row 3962-token old image cache rejected, new exact repeat hit all prompt rows, different image same-row missed, exact candidate canonical response/usage. Two same-size1044-image-token real medians baseline→candidate text2619.671→2710.667ms (+3.5%), spatial2674.302→2815.409ms (+5.3%). Changed embedding hash expected from corrected area preprocessing; eliminates full CHW temporary. Retain for reference correctness and cache safety, no speed claim. Source `fbd103be`, 0070. Logs `plan-pr1452-actual-vision-parity.log`, `plan-pr1452-vision-{baseline,candidate}.log`, `plan-pr1452-cache-migration.console`, `/tmp/ds4-m5-vision-cache-migration-logs-20261222`. |
| Integrated 0068–0070 regression and replay | Rebuilt root Metal binary, 123/123 sequential source steps matched named Edge history and target tree `7ce65551dcdb0383e56a2abf524008fab3abc296`, 70 tracked heads verified. Actual integrated Nano scalar direct checkpoint fixture and three-lifecycle native1/MTP image disk restart/changed-image invalidation passed again (`plan-integrated-pr1429-checkpoint.log`, `/tmp/ds4-nano-vision-kv-restart.0vir6qoj/report.json`). `plan-pr1452-root-replay.log`. Reverse short mixed/PP runs started. |
| Integrated reverse mixed 1cc | Final then starting source, same 256K benchmark protocol. Active TG87.35 vs87.29, PP1122.35 vs1112.25, E2E81.04 vs80.93, TTFT0.891 vs0.899s, zero errors. Neutral TG, confirms earlier single-session small variation is not a reproducible regression. `plan-final-reverse-edge-mixed-1.JmyNPb`, `plan-final-reverse-baseline-mixed-1.cRcn6R`. |
| Integrated reverse mixed 6cc | Final then starting source: active TG166.60 vs143.05 (+16.5%), active PP1318.52 vs926.77, E2E147.49 vs122.51, TTFT4.382 vs6.262s, zero errors. Prior same-protocol 6cc comparison nearly neutral TG and +2.3% PP; host/load variation visible, report both rather than attribute full reverse change to source. `plan-final-reverse-edge-mixed-6.6ia4z6`, `plan-final-reverse-baseline-mixed-6.RB2EQv`. |
| Integrated reverse mixed 12cc | Final then starting source: active TG187.56 vs196.47 (−4.5%), E2E159.88 vs162.55 (−1.6%), active PP1121.59 vs992.28 (+13.0%), TTFT10.376 vs11.757s (−11.7%), per-user16.90 vs17.88, zero errors. Completion tokens11348 vs11168. Full12 MTP profile emitted199–212 vs199–219; target timing variable. Earlier A/B TG185.95→198.96 (+7.0%); reverse shows no reproducible aggregate TG gain across complete stack yet, mixed E2E within observed variation. Retained individual kernel wins remain documented. `plan-final-reverse-edge-mixed-12.5ulibw`, `plan-final-reverse-baseline-mixed-12.Z9aCNY`. |
| Integrated reverse 12cc short PP | 1K/1 final1139.08 vs control1050.01 (+8.5%), TTFT10.498 vs11.408s (−8.0%); 4K/1 final1157.42 vs control1156.24 (+0.1%), TTFT42.446 vs42.488s. All zero errors. Previously A/B +29.9%/19.2%; short1K gain reproduced in reverse, 4K result varies with host. `plan-final-reverse-edge-pp-1000-12.vpDEgl`, `plan-final-reverse-baseline-pp-1000-12.jONy67`, `plan-final-reverse-edge-pp-4096-12.z6R2l2`, `plan-final-reverse-baseline-pp-4096-12.E6gT9M`. |
| Integrated reverse 16K/1cc PP | Final1388.13 vs starting1367.68 (+1.5%), TTFT11.803 vs11.979s, zero errors. Earlier A/B +19.8%; reverse shows smaller gain under faster host conditions. `plan-final-reverse-edge-pp-16384-1.M3ongP`, `plan-final-reverse-baseline-pp-16384-1.WRztuN`. |
| Integrated reverse 16K/12cc PP | Final1192.29 vs starting1190.92 (+0.1%), TTFT164.879 vs165.067s, zero errors. Prior A/B +15.1%; reverse neutral, so cumulative medium PP gain is configuration/host dependent and not consistently quantified by these runs. `plan-final-reverse-edge-pp-16384-12.3R6MhA`, `plan-final-reverse-baseline-pp-16384-12.BbDX3u`. |
| #1472 actual no-think correctness and latency | Seven identical Nano greedy requests (`think:false`, `reasoning_effort:none`, buffered/streamed plain and tools). Control four replies had explicit reasoning bytes864 total, three streamed contained raw think markers, both tool prompts exhausted96-token limit without a call. Candidate zero reasoning/markers on all7, valid buffered and streamed tool calls, total completion533→105, sum request9.033→2.507s (−72.2%, semantic fix, not raw TG rate); retained-EOS no-think checkpoint fixture and CPU server tests pass. Retained0071 source `d2381ae7`. Full SSE/body/report `/tmp/m5-nothink-1472/result.json`, `plan-pr1472-nothink-ab.console`, reproducible `bench-mistral-nothink-ab.py`. |
| #1437 actual streamed malformed-tool recovery | Three-mode diagnostic forced one real parsed Nano tool call rejection. Retry-disabled legacy ends stop/no tool at13.443s; text retry loses image/starts0/replays9799, valid call at18.427s; fixed multimodal retains one image, reuses9781, appends18, valid Africa image description at10.729s (−41.8% vs text retry). No raw malformed block leaked, distinct valid arguments allowed. CPU/server and synthetic Mini retry fixtures pass. Retain0072 source `a811522e`, diagnostic-only hooks excluded. Full raw SSE/trace/logs `/tmp/ds4-pr1437-stream-ab-20261222`, `plan-pr1437-stream-ab.console`. |
| Integrated #1472/#1437 server and retained-EOS regression | Root Metal build and server unit suite pass; 125/125 named source steps replay and match target tree `a823d0efee34134aaa458e66f548c913b45eb730`, 72 tracked refs. Actual35130-token prompt generated90 and one tool call; visible tool continuation reused35221/35230, only9 PP in42ms, completed64 tokens in0.801s. No full-prefix replay. `plan-pr1472-1437-root-{build,server,replay}.log`, `plan-pr1472-1437-integrated-tool-turn.tWy73k`. |
| Integrated reverse 32K/1cc PP | Final1295.50 vs starting1035.79 (+25.1%), TTFT25.294 vs31.636s (−20.0%), zero errors. Earlier A/B +21.4%; 32K single gain reproduced. `plan-final-reverse-edge-pp-32768-1.dsQg2q`, `plan-final-reverse-baseline-pp-32768-1.VvXYfB`. 12cc running. |
| Integrated reverse 32K/12cc PP | Final1035.28 vs starting1065.69 (−2.9%), TTFT379.788 vs368.955s, zero errors. Prior A/B +20.4%; reverse shows multi-session medium PP gain is not reproducible at that magnitude. Host build activity was observed during this pair; no GPU workload overlapped. `plan-final-reverse-edge-pp-32768-12.lF4EY5`, `plan-final-reverse-baseline-pp-32768-12.Do1JEZ`. All 18 starting/final short/medium first-order runs and 18 reverse-order runs succeeded. |
| #1431 scoped atomic-marker parser | Head `d0ac9dae59a1`, source commits a4660de7/c3c7264f. Server parser treats markers as executable only when sampled atomic IDs match, skips quoted controls inside complete JSON, resets/prunes offsets on retry/truncation. CPU and Metal-linked server fixtures cover literal marker text, adjacent calls, JSON embedded marker, thinking/stream projection. Actual Nano four requests each: buffered/streamed none finish stop, low finish length; visible content, reasoning and usage matched, zero calls. Model sampled atomic marker9/32 inside reasoning but did not reproduce literal BPE case; typed fixtures are the exact regression evidence. `plan-pr1431-metal-server-fixture.log`, `/tmp/ds4-m5-literal-controls-ab`, `plan-pr1431-literal-ab.console`. Retained0073 source `f9854b5c`; defer ce7adde and remaining renderer/schema/image-placement/agent compaction changes, which alter prompt/token/cache semantics outside this scoped performance/parser plan and need separate reference/model/cache review. |

#### Local native batching research

Live Nano dashboard observation on the 12-slot configuration: 135 aggregate
TG t/s with nine decoding requests, and 132 t/s with 12; zero KV disk hits
for 12 submitted requests. These are instantaneous observations, not a
controlled benchmark or proof of actual GPU batch width.

1. Batch the MTP predictor and accepted-draft predictor cache advance across
   sessions. Patch 0029 batches target rows, but it calls
   `m5_graph_mtp_predict_ex` separately for every member. The Nano 262,144 ×
   3,072 output projection alone contains 805M weights; sharing its reads
   across draft rows can matter substantially.
2. Add an adaptive MTP policy by width and acceptance, analogous to
   `qwen4_batch_spec_next`. Compare ordinary and speculative cost at the same
   batch width with greedy and sampled workloads. Speculate when observed
   extra accepted tokens repay draft and verification time.
3. Create packed mixer views once per batch (as Qwen does), batch the DSA
   query/key/weight projections, leave cache writes and attention/GDP state
   independent, and explore concurrent stateful dispatches with barriers.
4. Benchmark small-batch expert weight reuse: our target path uses direct
   MoE kernels for up to 32 rows, whereas the grouped route-list path starts
   at 64 rows on Metal. Compare actual small-batch throughput with lower
   thresholds and exact-row Q8 projections from PR #1286.
5. Extend native row grouping to independent prefill chunks. The current
   scheduler rotates one prompt slice per GPU turn, so concurrent prompt
   processing cannot aggregate rows into the grouped expert path. Keep
   per-session histories and consider a shared prefill scratch arena to
   reduce 12-slot memory pressure.

Suggested measurement: fixed synthetic 1,000-input/512-output token runs
at concurrency 1, 2, 4, 8, 12; repeat ordinary and MTP decode, native enabled
and disabled, temperature 0 and production temperature, then a 32K/65K live
history sweep. Record aggregate TG, per-request decode speed, TTFT, TPOT,
error count, actual batch width and MTP accept rate. Measure A/B alternately
on the same weights and startup profile, with no other GPU work. No new speed
result is established by patch applicability or the live dashboard samples.

### Other model families

No additional isolated model-family benchmarks in this review.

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

## Mistral performance goal final verification — 22 December 2026

Starting source `548eb532`, 106 steps, 256K configured context for the matched integrated comparisons. Final source tree `b984cbc304d7142def1b3f14c39ea5f49bcc3c1a`, 126 sequential steps. The final default launcher uses 262144 context, 12 resident sessions and request gate, PP4, native initial burst and 4096 scratch/batch budget. Starting controls use PP1 and a 2048 prefill cap. Both use the same Nano GGUF, MTP, seeds, prompt corpus, output limits and AIPerf 0.13.0. Report the two observed run orders independently because host load and completion lengths varied. Aggregate active TG includes periods with differing active batch widths. E2E TG below is the AIPerf per-user E2E measure.

| Sessions | Order | Active TG t/s | Active PP t/s | E2E TG t/s/user | TTFT ms | Completion tokens total |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Starting → final | 75.69 → 74.16 | 1031.27 → 1005.01 | 70.54 → 69.08 | 969.68 → 995.01 | 1024 → 1024 |
| 1 | Reverse | 87.29 → 87.35 | 1112.25 → 1122.35 | 80.96 → 81.07 | 899.07 → 890.99 | 1024 → 1024 |
| 6 | Starting → final | 150.82 → 150.48 | 1070.02 → 1095.00 | 23.57 → 23.41 | 5414.66 → 5270.89 | 5667 → 5667 |
| 6 | Reverse | 143.05 → 166.60 | 926.77 → 1318.52 | 22.24 → 26.28 | 6261.59 → 4381.54 | 5383 → 5667 |
| 12 | Starting → final | 185.95 → 198.96 | 1070.78 → 1060.93 | 14.12 → 14.57 | 10891.45 → 10992.18 | 11049 → 11666 |
| 12 | Reverse | 196.47 → 187.56 | 992.28 → 1121.59 | 14.51 → 14.17 | 11757.47 → 10376.44 | 11168 → 11348 |

All 36 first/reverse mixed and PP runs passed without request errors. The aggregate 12-session TG result varies across the two orders (+7.0% and −4.5%); the cumulative TG gain is not a reproducible point estimate. Individual retained kernel gains have separate A/B evidence above.

| PP workload | First-order starting → final t/s | Reverse starting → final t/s | First / reverse gain |
| --- | ---: | ---: | ---: |
| 1K / 12 | 948.79 → 1232.56 | 1050.01 → 1139.08 | +29.9% / +8.5% |
| 4K / 12 | 1056.18 → 1259.11 | 1156.24 → 1157.42 | +19.2% / +0.1% |
| 16K / 1 | 1079.01 → 1292.15 | 1367.68 → 1388.13 | +19.8% / +1.5% |
| 16K / 12 | 1088.05 → 1252.74 | 1190.92 → 1192.29 | +15.1% / +0.1% |
| 32K / 1 | 1045.68 → 1269.67 | 1035.79 → 1295.50 | +21.4% / +25.1% |
| 32K / 12 | 1032.71 → 1243.19 | 1065.69 → 1035.28 | +20.4% / −2.9% |

The 1K/12 and 32K/1 PP improvements reproduced in reverse. Other integrated medium PP gains vary across hardware/load conditions. No broad raw TG speedup is claimed from the no-think fix, which removes unintended reasoning and recovers intended tool calls. Actual long capacity, cache/turn, and no-think measurements are independent of the short throughput averages.

| Actual long workload | Observed outcome |
| --- | --- |
| 64K PP 2/6/12 sessions | 1163.53 / 1154.95 / 1155.39 aggregate t/s; peak sampled RSS 53.13 / 56.57 / 61.52 GiB; zero errors |
| 128K PP 2 sessions | 1160.81 aggregate t/s; peak sampled RSS 54.46 GiB; zero errors |
| 240K live incremental PP | 899.38 → 1004.09 t/s (+11.6%), with matched prior prompt lengths |
| 240K live cached TG | 72.34 → 83.09 t/s (+14.9%), 128 output and only 27 PP tokens |
| 240K actual disk restart | 235631 restored tokens in 445.1ms, suffix PP4303, exact response/reasoning/finish/canonical usage |
| 167K visible tool continuation | 5.436 → 0.732s, 3309 → 9 PP tokens; accepted closing EOS retained. Output length differs |
| Scalar interrupted prefill #1429 | Equal4096 frontier, 0 → 4096 restored; 11.732 → 8.916s, exact cold response both |
| Buffered image-tool retry #1446 | 17.450 → 11.453s, 9773 → 18 PP tokens, image identity retained |
| Streamed image-tool retry #1437 | Legacy drops rejected tool; retained-image retry10.729s vs text re-prefill18.427s, valid SSE tool output |
| Explicit no-think #1472 | Seven requests 9.033 → 2.507s, completion533 → 105, zero reasoning/markers, both requested tool calls recovered |
| Final actual vision | CPU/Metal reference max relative L2 0.000187914; image medians text2599.876, spatial2855.631, diagram2964.414, screenshot6507.435, earth651.906ms; zero nonfinite; old/changed image cache invalidated, new exact repeat hit |

The default cache's sampled disk growth limits simultaneous long workloads; measured 12×64K, 2×128K, 1×240K. No unmeasured multi-session near-256K claim. RSS is sampled process memory, not a complete GPU residency total. M5 Ultra-only selector performance remains unmeasured on this M5 Max.

### Source provenance added during this goal

| Step | PR or local patch | Source commit |
| --- | --- | --- |
| 0054 | #1470 quality split attention | `9f3624a800d7` |
| 0055 | `0055-mistral-neon-snapshot-conversion.patch` | `0ddb40919db5` |
| 0056 | #1471 direct KV checkpoint | `ba56e678481f` |
| 0057 | `0057-metal-mpp-threadgroup-scratch.patch` | `d8f86f2a25ec` |
| 0058 | `0058-mistral-native-initial-burst-prefill.patch` | `f7d4e8c0238d` |
| 0059 | #1430 Metal vision projector | `94e5b01e0a27` |
| 0060 | #1464 grouped vision attention | `274435e961f1` |
| 0061 | #1463 vision attention reference | `45a6ca8a8cef` |
| 0062 | #1440 BF16 F32 activation tiles | `d6375cb7bb6a` |
| 0063 | #1434 MTP logit coherency | `2c2fb8b2ea64` |
| 0064 | `0064-mistral-batch-qkv-overlap.patch` | `24c38856dc1f` |
| 0065 | #1477 visible tool continuation | `5da293943cab` |
| 0066 | #1439 finite activation/router | `5e366d2f63e7` |
| 0067 | #1456 verified history drafts (opt-in) | `fb7cb5baa19b` |
| 0068 | #1429 scalar checkpoint frontiers (partial adaptation) | `62504e440212` |
| 0069 | #1446 buffered image tool retry | `3d3615abc6d2` |
| 0070 | #1452 reference image preprocessing | `fbd103be311d` |
| 0071 | #1472 no-think closure | `d2381ae7cd22` |
| 0072 | #1437 streamed tool retry | `a811522e13c2` |
| 0073 | #1431 atomic sampled controls (partial adaptation) | `f9854b5ca932` |

Existing owning steps updated without follow-on patch layers: 0031/#1444 `0cea2b7c035b` current head `e43a903f5e86`, 0045/#1466 `741fd812df34` head `d45a66a04731`, 0001.52/#1156 `37ed1710a255` CPU test guard. Dependent 0048/#1457, 0049/#1443, 0051/#1465 were rerolled for context in the updated chain. No extra root source commits for rejected experiments or diagnostic hooks. #1432 was verified covered by existing retained-EOS behavior, and the broader #1431 renderer/schema/agent changes are explicitly outside this scoped parser adaptation.

### Final correctness and maintenance evidence

Final root suite ran serially on source `b984cbc3`. All 20 recorded commands exited successfully: root Metal build, CPU/GPU session state, server suite, GGUF type fixture, Metal kernels, QKV overlap, MXFP4 Metal + MPP scratch, GLM53 KDA, grouped vision reference, SSD expert tests, actual scalar checkpoint, actual vision preprocessing/reference and CPU/Metal parity, five-image benchmark, actual image disk restart, quant library build, complete synthetic Mistral parity using NumPy calibration, `python3 tp-patches/maintain.py --offline`, Metal linkage. The parity run includes CPU/Metal/SSD/2-rank TCP TP, MTP and ignore-EOS, F16/F32 KV growth and restore, packed independent prefill/cancellation, streamed tool retry, invalid image/logits and IQ2/Q2 calibration. Logs `plan-final-check-*.log`. Current remote main `dd23541a2df726dae82fbba1cbb4fb233a6e5f02` matches recipe, 73 refs found and exact (66 open, 6 closed, 1 merged); full 126-step replay matches source tree and labeled linear source commits. Final actual mixed/tool/no-think and endpoint results follow.

### Final source clean 12-session checks and restored launcher

All agent builds and other GPU workloads had completed before these four runs. Final source `b984cbc3`, same AIPerf 1K/1024 workload and explicit concurrency12, 256K context.

| Order | Active TG t/s | Active PP t/s | E2E aggregate TG t/s | Active TG t/s/user | TTFT ms | Completion tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| base-a.0L3htd | 203.91 | 1183.68 | 172.83 | 18.52 | 9844.99 | 11245 |
| edge-a.YBPPS8 | 206.35 | 1155.18 | 174.02 | 18.70 | 10075.72 | 11321 |
| edge-b.BQbA75 | 204.79 | 1161.23 | 173.32 | 18.40 | 10035.08 | 11441 |
| base-b.eB6Hna | 200.47 | 1072.39 | 167.36 | 18.35 | 10872.19 | 11122 |

Mean starting→final active TG 202.19→205.57 (+1.7%), active PP 1128.04→1158.20, aggregate E2E TG 170.10→173.67, active TG/user 18.44→18.55, TTFT 10.359→10.055s. Zero request errors across all four runs; final two active TG results 205.57 mean are consistent within 1% of each other. This is a small raw TG improvement on the already optimized starting source; first/reverse wider matrix variation remains recorded above. Artifacts `/tmp/ds4-bench-logs/plan-final-clean-mixed12-*`.

Final source actual 7-request no-think diagnostic passed again with zero reasoning markers and valid buffered/streamed calls (`/tmp/m5-final-nothink-1431/result.json`). Actual final 35130-token tool turn produced one valid call/90 completion tokens, subsequent visible continuation reused35221/35230 and prefilled9 in40ms, request0.774s (`plan-final-actual-tool-turn.QwyEHl`). Final all tests passed including full NumPy calibration and real image cache restart, maintenance 126 source steps, 73 live refs and current source tree.

Restored the actual local Nano launcher with `CONCURRENT=12 ./init.d/mistral5-nano.sh --mtp --mtp-timing` without wiping the user cache. PID44543, `/v1/models` HTTP success, advertised `mistral-5-nano` text/image and context262144. Startup confirms Metal, resident_sessions12, concurrent_tg12, concurrent_pp4, polite scheduler, prefill cap4096, MTP enabled in native batching and embeddings disabled. Existing `/Users/valerio/.ds4/kvcache` preserved and server left running on port8000. Startup log `/tmp/ds4-bench-logs/mistral5-nano-20261222-033836-44543.log`. Root tracked source clean, user-local `init.d/` and archive retained.

## Nano launcher comparison — 23 December 2026

Local Edge `6939364f`, Apple M5 Max 128 GiB, resident Nano Q8_0/MXFP4,
262144 context, PP4/TG12, 4096 prefill cap, MTP without timing. AIPerf
0.13.0 sent 12 streaming coding requests per fresh cache, seed 42, input
1000 and output cap 1024. Each batch rendered 12443 prompt tokens. The two
paths to the GGUF resolve to the same file. The previous clean Edge records
are from `430329d1` (source tree excluding this directory matches `b984cbc3`).
Their mean of 205.57 active TG covers two Edge batches with timing. The
other two batches were controls. Bare main was not rerun.

Four initial launcher-profile runs averaged 180.59 active TG, 151.02 output
t/s, 13.42 E2E t/s/user and 12.25 s TTFT. Of 48 requests, 14 stopped at EOS
and 34 reached the limit, including 28 still reasoning. The instrumented
screen reached 189.83 active TG. Two stale-binary screens were excluded.

The following blocks used the same rebuilt server. Switches in order are
`DS4_M5_PROGRESSIVE_KV`, `DS4_M5_SPARSE_UP` and `DS4_M5_MTP_LOOKUP`.
The sampled workload does not use greedy history drafts.

| Order | Switches | Active TG t/s | Output t/s | Mean TTFT s |
| --- | --- | ---: | ---: | ---: |
| A1 | 1/0/0 | 206.25 | 177.26 | 9.18 |
| B1 | 0/1/1 | 169.49 | 139.40 | 13.47 |
| B2 | 0/1/1 | 173.77 | 145.15 | 12.49 |
| A2 | 1/0/0 | 177.49 | 148.64 | 11.83 |
| C1 | 1/1/1 | 182.74 | 153.52 | 11.29 |
| D1 | 0/0/1 | 176.28 | 147.38 | 12.33 |
| D2 | 0/0/1 | 194.90 | 161.96 | 11.91 |
| C2 | 1/1/1 | 190.15 | 161.52 | 10.16 |

All 96 requests succeeded. The A/B gap shrank from 17.8% to 2.1% in reverse
and C/D reversed sign. Short-run variation prevents attribution to one flag.
System-wide AGX memory in use during B2 and A2 had medians 95.5 and 68.1
GiB (11 samples per run at four-second intervals, 250–1000 generated tokens).
These short sessions fit inside the first 8192 rows. Progressive growth saves
initial memory but can stall decode at later boundaries. See the
[run data](validation-20261223/edge-profile.csv) and
[performance guide](../docs/MISTRAL5_PERFORMANCE.md).

The [greedy launcher matrix](validation-20261223/edge-greedy.csv) covers
21 fresh-cache batches of 12 Go edits on the same build, 228/260 prompt
tokens, temperature 0, 23 tokens per answer. All 252 responses matched
the first Edge control by worker for answer, reasoning, finish and counts.
The three controls averaged 66.40 server output t/s over wall time.
Single trials with grouped experts disabled, session batching disabled
and serial prefill yielded 31.11, 44.41 and 49.32 t/s respectively.
The simple edit does not resolve the real Nano packed logit discrepancies.

The Mistral parity suite passed on `b51923e3` with the optional NumPy fitting
case skipped. At that checkpoint, offline maintenance replayed all 86
then-current steps including the Edge documentation patch, matched all 73
cached PR heads and the source history, built the server and CLI, and passed
the server and Qwen memory checks. The local boot script passed Bash syntax
and argument checks. Benchmark servers were shut down after their runs. The
86-step recipe before 0026.03 bundled the 48 Mistral commits into step 0000;
the older 126-step recipe was the pre-aggregation history. The subsequent
offline maintenance run at `51390ee4` matched all 87 steps and the pinned
tree `491eefecb8eaefec98e35fdc5f25bab721d3a561`. Server and Qwen memory
checks passed, as did the synthetic Mistral suite with the optional NumPy
case skipped.

### Historical Edge binary comparison — 23 December 2026

Separate clean builds of `0393095a` and `1adc4fed` used the original 12-slot
M5 Max resident Nano Q8_0/MXFP4 settings, including progressive KV and MTP
timing, with sparse-up and lookup disabled. In backup/current/current/backup
order, active TG was 149.71 / 174.86 / 170.20 / 166.19 t/s. Current Edge
led by 16.8% and 2.4% in the two orders. All 48 sampled requests succeeded.
The backup also ran below its earlier 205.57 t/s. No revision slowdown
was reproduced. All 12 separate greedy edits matched across revisions.
See the [direct comparison](validation-20261223/README.md#backup-versus-current-edge)
for commands, target timing, actual token counts and interpretation.

### Matched Edge benchmark repeat — 23 December 2026

Clean detached builds of backup `0393095a` and current `51390ee4` ran
backup/current/current/backup, then current/backup/backup/current. The
workload and serving settings matched the historical comparison above.
All 96 requests completed without errors, and all runs reported 12,443
prompt tokens. The two builds use the same decode kernels; progressive KV
was selected on current to match the backup, and both used packed prefill.

| Trial | Build | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) | Completion tokens | Draft acceptance | Median target ms at 12.00 sessions / 23.62 rows |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Backup | 1313.08 | 217.61 | 186.75 | 8.841 | 11558 | 66.06% | 73.22 |
| 2 | Current | 1291.62 | 208.06 | 179.24 | 8.994 | 11500 | 63.05% | 74.36 |
| 3 | Current | 1196.15 | 209.05 | 177.15 | 9.732 | 11185 | 64.65% | 76.61 |
| 4 | Backup | 1201.86 | 215.59 | 183.14 | 9.692 | 11682 | 67.67% | 75.47 |
| 5 | Current | 1179.21 | 215.14 | 182.06 | 9.889 | 11766 | 64.21% | 75.03 |
| 6 | Backup | 1212.05 | 215.16 | 182.12 | 9.613 | 11498 | 65.11% | 74.59 |
| 7 | Backup | 1215.02 | 210.85 | 178.75 | 9.587 | 11367 | 64.77% | 74.46 |
| 8 | Current | 1221.14 | 216.61 | 183.59 | 9.536 | 11606 | 66.18% | 74.38 |

Backup and current averaged 214.80 and 212.22 active TG t/s, respectively
(-1.20% on current); paired changes were -4.39%, -3.03%, -0.01% and +2.73%.
The earlier +9.23% lead did not reproduce. The ranges overlap, and completion
lengths and draft acceptance varied, so this does not establish a regression.
Both builds exceeded the earlier 205.57 t/s figure in all eight runs.
At the matched width, run medians were 73.22–76.61 ms (1–4 windows per
run), below the 84.20–108.78 ms medians in the previous comparison.
The tests do not identify the cause of that earlier slowdown.

### Real-Nano prefill recheck on `51390ee4`

The native-prefill fixture used the resident Nano Q8_0/MXFP4 model with
adaptive MTP disabled. Packed mode failed the standard and quality logit
tolerances (worst absolute error 3.2099 and 2.79939 respectively); it failed
on the initial unequal-width prompts and did not reach the ordinary
continuation pass. Serial standard passed the full fixture. Serial quality
matched logits exactly at positions 17, 29, 20 and 48, then failed after
cancellation at position 51 (0.000133514 against the 0.0001 limit). These
are fixture logits; the recheck did not measure generated-response parity.

Disabling padded Q8 alone left both modes failing the cold checks.
Disabling grouped MoE alone brought the cold quality checks within tolerance,
but standard mode still failed there. Disabling both brought the cold checks
below 0.000003 in both modes. The shorter continuation still failed at
position 20 (0.6737 standard, 0.274901 quality), and the cancellation sequence
still failed at position 22 (0.961042 standard, 0.0320761 quality). No packed
setting passed; the ablations narrow the cold-prompt discrepancy and leave
the continuation discrepancy open.

**Continuation trace.** With both optimizations disabled, captured each
layer's mixer and block output for the three-token suffix at frontier 17.
The traced run still failed at position 20 with error 0.6737. The first
layer already showed small differences (at most 3.05e-9 absolute in the
wide residual). At zero-based layer 19, suffix row 1 had relative L2 error
0.001414 after the mixer and 0.071436 after the expert block. This was the
first change of selected expert set for any of the three suffix rows:
scalar selected expert 303, packed selected 459 in its place. The maximum
router-logit difference that row was 0.005214. Later layers changed more
expert sets. This identifies an amplification mechanism, not a proof that
the router itself computes the wrong ranking. Turning off QKV overlap
alongside both earlier toggles left all fixture errors unchanged.

**Serial cancellation control.** The original interrupted run committed a
short prefix before resuming; the uninterrupted scalar reference put those
tokens into one larger chunk. Repeating serial quality mode with identical
committed chunk boundaries gave zero logit difference at all 14 comparisons
and passed the cancellation, divergent-prefix and MTP checks. The old unequal
history result remains evidence of numerical sensitivity to chunking.

Fixture reproduction from a built research checkout, with `MODEL` set to the
resident Nano Q8_0/MXFP4 GGUF:

```sh
make -j4 ds4_test
for option in --mistral5-native-prefill --mistral5-native-prefill-quality; do
    DS4_M5_PREFILL_BATCH=1 DS4_M5_MTP_ADAPTIVE=0 DS4_M5_PREFILL_BATCH_MODE=serial \
        ./ds4_test "$option" "$MODEL"
    DS4_M5_PREFILL_BATCH=1 DS4_M5_MTP_ADAPTIVE=0 DS4_M5_PREFILL_BATCH_MODE=packed \
        DS4_M5_Q8_PADDED_MPP=0 DS4_M5_BATCH_GROUPED_MOE=0 ./ds4_test "$option" "$MODEL"
done
```

The packed cases are diagnostic and are expected to exceed the fixture's
tolerances. The campaign directory preserves the trace instrumentation as
`native-prefill-diagnostics.patch`, the raw layer dumps under `layers/`, and
the derived `layer-delta.csv` and `router-delta.csv`.

**Serving cost of the serial mitigation.** The same `51390ee4` server ran
packed/serial/serial/packed with the matched 12-request workload above, changing
only `DS4_M5_PREFILL_BATCH_MODE`. The default padded Q8 and grouped expert settings
were left in place. Each trial reported 12,443 prompt tokens and 12 successful
requests. Target time is the median at 12.00 sessions / 23.62 target rows.

| Mode | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) | Completion tokens | Native groups | Target ms (windows) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Packed | 1300.95 | 209.68 | 179.78 | 8.924 | 11350 | 4 | 74.19 (3) |
| Serial | 1018.05 | 194.21 | 162.91 | 11.477 | 11689 | 5 | 82.62 (3) |
| Serial | 947.40 | 192.84 | 159.26 | 12.350 | 11397 | 4 | 83.19 (3) |
| Packed | 1087.37 | 194.78 | 164.75 | 10.738 | 11589 | 4 | 81.79 (2) |

Serial active PP was 21.75% and 12.87% lower in the two pairs, with mean TTFT
28.61% and 15.02% higher. Active TG fell 7.38% and 1.00%, within the spread
between the two packed runs; completion lengths and decode schedules differed.
The PP/TTFT direction replicated in both orders in this workload. These two
pairs do not isolate a decode effect or establish general speed gains.

The four single-session 64K runs used the same order and generated 14 tokens
at 65,740 prompt tokens, then 110 tokens on the cached turn at 65,783.
The 64K TTFT was 62.230 / 60.210 / 60.992 / 56.154 s. Cached-turn TTFT was
0.136 / 0.126 / 0.123 / 0.126 s and output throughput was
76.09 / 81.45 / 83.03 / 81.30 t/s. All three response hashes, finish reasons,
and usage counts matched across all four runs. No run formed a native prefill
group, so this checks the long single-session workload, not packed long
prefill. There was no consistent latency direction in the two pairs.

The campaign's `run-prefill-mitigation.sh` reproduces these trials;
`mitigation-runs/` contains each command line, metrics and server log.

**Q8 projection-width probe.** In this fixture the scalar short suffix has
three rows and the packed graph has 22. For eligible Q8 projections, the
default extended-matvec limit of 16 puts those shapes on different kernel
paths. With padded Q8 and grouped MoE still disabled, setting
`DS4_METAL_Q8_MV_EXT_MAX_TOKENS=128` changed position-20 error from 0.6737
to 0.000131369 in standard and from 0.274901 to 0.0000135899 in quality.
Standard passed the full fixture; quality still failed after cancellation
at position 22 (0.000141978 against the 0.0001 limit). Disabling
`DS4_M5_F32_TOK` changed none of those outcomes, with or without the Q8
override. This implicates projection-width dispatch in the large
continuation drift; the Q8 override is an experiment, not a packed fix.
`run-prefill-width-probe.sh` and `width-*.log` preserve the trial matrix.

**Decision.** Use `DS4_M5_PREFILL_BATCH_MODE=serial` for the validated
mitigation. The aligned real-Nano fixture produced zero difference across
all 14 comparisons in each of standard and quality. The synthetic Mistral
suite passed (optional NumPy calibration skipped). In the separate
12-worker greedy edit, native serial emitted 276 tokens across four native
prefill groups; ordinary scalar serving emitted 276 with no native groups.
All 12 answers, reasoning, finish reasons and usage matched. That one
workload does not establish general response parity.

Do not retain a packed candidate on the strength of the measured prefill
gain. The packed path still exceeds real-Nano tolerances, and the Q8
override has not passed the quality gate. No production default or launcher
was changed in these trials.

### Hybrid packed prefill experiment

The original exact-row candidate is recorded in `97df9001`; two-row
weight reuse and compatible grouped experts are recorded in `1e997b85`.
Both passed real-Nano fixtures but lost the prefill throughput advantage.
Forcing the wide tiled Q8 matrix kernel at every width gave exact cold
logits but failed short continuation and post-cancellation checks.

The hybrid uses the tiled Q8 matrix kernel when every member would use a
wide scalar chunk (64 or more tokens) and exact-row Q8 for short chunks.
It preserves scalar grouped experts for wide chunks and declines mixed
width-policy or scalar chunk-boundary crossings before modifying state.
The short and ~1K fixtures passed in standard and quality with grouped
experts allowed or disabled. The wide fixture also verifies that a mixed
17/~1K pack is rejected without advancing either member.

| Trial | Mode | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) | Completion tokens | Target ms (windows) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Ordinary serial | 1158.81 | 201.80 | 171.01 | 10.070 | 11081 | 76.91 (1) |
| 2 | Hybrid packed | 867.28 | 197.36 | 160.17 | 13.548 | 11358 | 80.44 (2) |
| 3 | Hybrid packed | 832.55 | 204.40 | 162.82 | 14.124 | 11330 | 78.61 (2) |
| 4 | Ordinary serial | 1092.67 | 207.20 | 172.42 | 10.698 | 11092 | 76.51 (3) |

All 48 requests succeeded with matched prompt usage and four native groups
per run. The hybrid recovered most of the prefill loss from the earlier
prototypes, but still averaged 24.5% below ordinary serial active PP.
`matmul-rows/` contains the raw evidence. Do not retain this matrix-kernel
variant for serving on these results.

The next hybrid copied the existing padded TensorOps idea to wide Q8
prefill, choosing one tile size for standalone and packed projections.
The path checks rounded input and output capacity before it can dispatch
and never commits the padded rows as prompt tokens. Short chunks still
use exact rows; decode dispatch is unchanged. The 32-row version passed
all eight fixture combinations. In the matching four-trial serving run:

| Mode | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) | Completion tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary serial | 1183.50 | 210.77 | 178.37 | 9.851 | 11553 |
| TensorOps 32 packed | 1159.81 | 199.09 | 167.90 | 10.054 | 10862 |
| TensorOps 32 packed | 1146.29 | 193.43 | 164.79 | 10.165 | 11427 |
| Ordinary serial | 940.38 | 186.76 | 155.31 | 12.436 | 11602 |

Matched run order changed the PP result from -2.0% to +21.9%.
This recovered the former prefill loss but did not show a repeatable gain.
The initial 32-row logs are under `nax-rows/`; the selector was generalized
to `DS4_M5_PREFILL_NAX_TILE` for subsequent trials.

**TensorOps 128-row candidate.** Explicitly set `DS4_M5_Q8_FIXED_ROWS=1`,
`DS4_M5_PREFILL_NAX_TILE=128`, and `DS4_M5_PREFILL_BATCH_MODE=packed` in the
research build. All eight real-Nano checks passed. With grouping enabled,
all 14 checks per fixture passed; the largest absolute logit errors were
0.000235081 standard and 0.0000143051 quality for the short fixture, and
0.0000602007 standard and 0.000014782 quality for the ~1K fixture.

The 12-request benchmark used serial/packed/packed/serial then
packed/serial/serial/packed. The ordinary serial control kept its stock
arithmetic. All 96 requests succeeded; each trial used 12,443 prompt
tokens. Logs show four or five native groups each.

| Trial | Profile | Active PP | Active TG | Output t/s | Mean TTFT (s) | Completion tokens | Target ms at 12.00 / 23.62 (windows) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Ordinary serial | 1044.07 | 188.09 | 158.32 | 11.184 | 11313 | 83.68 (2) |
| 2 | TensorOps 128 packed | 1068.16 | 183.69 | 155.65 | 10.895 | 11200 | 87.09 (3) |
| 3 | TensorOps 128 packed | 1105.09 | 187.69 | 159.66 | 10.535 | 11340 | 85.95 (3) |
| 4 | Ordinary serial | 989.52 | 194.38 | 160.91 | 11.819 | 11154 | 82.30 (3) |
| 5 | TensorOps 128 packed | 1149.10 | 193.57 | 164.01 | 10.122 | 10969 | 81.30 (2) |
| 6 | Ordinary serial | 1007.25 | 196.69 | 163.05 | 11.605 | 11142 | 81.30 (3) |
| 7 | Ordinary serial | 1019.09 | 196.99 | 164.44 | 11.470 | 11520 | 81.59 (2) |
| 8 | TensorOps 128 packed | 1165.21 | 194.13 | 165.80 | 9.968 | 11445 | 81.59 (3) |

Packed gained 2.31%, 11.68%, 14.08%, and 14.34% active PP in the paired
orders, averaging 1,121.89 versus 1,014.98 t/s (+10.53%). Mean TTFT was
10.380 versus 11.520 s (-9.89%). Active TG averaged 189.77 versus 194.04
t/s (-2.20%) and aggregate output was 161.28 versus 161.68 t/s (-0.25%).
This is a prefill/TTFT gain for this workload, not an output rate gain.

In the separate 12-worker greedy edit, ordinary serial, TensorOps serial,
and TensorOps packed all produced exactly the same answers, reasoning,
finish reasons, and usage (276 completion tokens each). The exact response
comparison is limited to those inputs; it is not a bitwise arithmetic claim.
See `nax128-rows/serving/`, `nax128-rows/greedy/` and the campaign shell
scripts for configurations, counters, and raw logs.

The two-worker continuation workload formed one native group on the
1,400-token first turn in every trial. Both workers then reached 31,849
prompt tokens and finished with 14 generated tokens on the long turn.
The cached turn at 31,892 prompt tokens emitted 110/113 tokens. In order
serial/packed/packed/serial, mean long-turn TTFT was
53.543 / 52.179 / 52.683 / 54.573 s. Cached-turn TTFT was
0.249 / 0.391 / 0.401 / 0.249 s. All 24 requests succeeded. The first
two turns matched exactly; worker 1's cached-turn response hash differed
from ordinary serial in both packed runs, with identical finish reason
and usage. Do not generalize the short greedy result to this history.
The synthetic suite passed with optional NumPy calibration skipped.

Two additional long runs used serial prefill with exactly the candidate
TensorOps arithmetic. Each matched all six packed response hashes, finish
reasons, and usage counts. Each differed from ordinary serial only on the
same worker-1 cached turn. The observed output change follows the new
arithmetic policy without packing. Keep the candidate opt-in, where lower
short-prompt TTFT is useful and strict ordinary-serial text identity is
not required. This is not proof that arbitrary packed histories match.

### Guarded opt-in gate (`62433d88`)

An independent read-only review of the diff found no memory-safety
blockers: the NAX dispatch reads and writes exactly the checked
`padded_rows` range, exact rows are capacity-validated, batch rejection is
state-free (the wide fixture asserts both sessions stay at position 0),
and the mode is `__thread`-scoped to two prefill entry points with
unconditional resets, leaving decode, MTP verify, and the MTP predictor on
their original kernels. It flagged two gate-scope items, both now closed:

- `DS4_M5_PREFILL_NAX_TILE` defaults to the validated 128-row schedule
  (`ds4_gpu_m5_prefill_nax_tile`); an unrecognized value declines fixed
  mode before mutating state instead of silently degrading to the generic
  kernel. Image prefill and calibration runs are excluded from fixed mode.
- Wide packs are declined when the rounded tile does not fit the member
  capacity (`m5_prefill_tile_fits`), single and batch; a new synthetic
  fixture (`DS4_TEST_M5_PREFILL_PAD_GUARD`) asserts that a 65+65-token
  pack is rejected without advancing either session.
- A one-time stderr note records a fixed wide chunk that falls back to the
  generic tiled kernel (standard mode with the Tensor API disabled).

The quality-mode single-schedule invariant is structurally preserved: the
NAX dispatch sits inside the existing `ds4_gpu_mpp_available()` gate
(`g_metal4_tensor_api_enabled && !g_quality_mode`), so `--quality` never
dispatches the 128-row tile; the quality fixtures validate the generic
bc_out schedule that fixed mode uses there.

With only `DS4_M5_Q8_FIXED_ROWS=1` set (tile env unset, default 128), all
eight real-Nano fixtures passed again, the padding-guard rejection passed
in standard and quality, and the synthetic `test-mistral5` suite passed.
Logs are under `guarded-rows/`.

The guarded build also re-ran the 12-request serving comparison with the
exact shipping environment (only `DS4_M5_Q8_FIXED_ROWS=1` and
`DS4_M5_PREFILL_BATCH_MODE=packed`; no tile env). All 48 requests
succeeded with 12,443 prompt tokens each:

| Trial | Mode | Active PP t/s | Active TG t/s | Output t/s | Mean TTFT (s) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Ordinary serial | 1183.67 | 213.18 | 179.73 | 9.856 |
| 2 | Guarded packed | 1385.93 | 217.69 | 187.61 | 8.367 |
| 3 | Guarded packed | 1263.23 | 215.37 | 182.84 | 9.206 |
| 4 | Ordinary serial | 1094.90 | 212.14 | 176.34 | 10.676 |

Paired gains were +17.09% and +15.37% active PP (average +16.26%,
1,324.58 versus 1,139.29 t/s) and -15.11% / -13.77% mean TTFT (average
-14.41%, 8.786 versus 10.266 s). Active TG averaged +1.82% and output
+4.04%. Logs are under `final-rows/`.

### Retain decision for the packed Nano prefill research

**Retain as an explicit opt-in, not a default.** The candidate on
`research/nano-packed-matmul` (`62433d88`) is the only packed variant that
passes every real-Nano correctness gate — cold short and ~1K prompts,
mixed-width continuation, cancellation and resume, and a subsequent decode
check, in standard and quality with grouped experts allowed and disabled —
while also beating the ordinary-serial control in the 12-request workload:
+10.5% average active prefill throughput across all four matched pairs,
-9.9% mean TTFT, flat output throughput, and 12/12 exact greedy outputs.
Enable it with `DS4_M5_Q8_FIXED_ROWS=1` and
`DS4_M5_PREFILL_BATCH_MODE=packed` (default tile 128) where short-prompt
TTFT matters and exact ordinary-serial text identity is not required. The
guarded build's four-trial shipping-environment check measured +16.26%
average active PP and -14.41% mean TTFT, confirming the eight-trial
result with the exact operator configuration.
Known boundary: the ~32K cached-turn text change follows the new
arithmetic, as proven by the matched-arithmetic serial control, so do not
deploy it where long-history text identity is a requirement. The untested
MXFP4 route-pair prototype (`research/nano-packed-grouped`) is not pursued:
its `moe_reduce` is not bit-exact with the scalar fma schedule, and the
TensorOps candidate already meets the correctness and speed bar, so the
prototype solves no remaining problem. The `edge` and `mistral+edge`
branches remain untouched; nothing was pushed.

### Exact per-member dispatch (`M5_Q8_EXACT`) — 24 December 2026

The 128-row TILED hybrid above was retired and replaced by `M5_Q8_EXACT`,
which replays each packed member through the single-session forward at its
own serial width (`m5_graph_forward_tokens_ex` with `m5_exact_n = 1`) so
every kernel sees the same row count an independent serial prefill would.
The 23 December retain decision's known boundary — "do not deploy where
long-history text identity is a requirement" — is resolved: packed EXACT is
now bit-identical to serial, including the ~32K cached turn.

**Root cause of the last residual divergence.** Both modes are
deterministic and were bit-identical through position 31,891 of the 32K
continuation (all 155 persistent-state buffers identical at the 31,864
pre-state of the final T=28 prefill). The final T=28 prefill's state write
diverged (152/155 buffers at 31,892; last-28 `kv_k` rows off by 1–2 f16
ulp). Layer dumps of block 5 in that prefill showed the layer input `normed`
differing in 4/28 rows while `k_buf` — the plain `dense_mm(normed, W_k)`
output — differed in all 28: a silent kernel switch, not input
propagation.

The switch is the padded Q8 tile's 32-row buffer guard. For 12 <= T < 32,
`m5_graph_dense_mm_rows` dispatches Q8_0 through
`ds4_gpu_m5_matmul_q8_0_padded_tensor`, which requires
`ds4_gpu_tensor_bytes(x) >= 32 * in_dim * sizeof(float)`. Serial passes the
full-capacity graph buffers (guard passes -> padded 32-row-tile TensorOps
kernel); packed EXACT passed a per-member `ds4_gpu_tensor_view` sized to
exactly 28 rows (guard fails -> generic `ds4_gpu_qwen4_matmul_q8_0_tensor`
fall-through). Different kernels, same inputs, different bits. The switch
only bites when 12 <= T < 32 and the member width < 32 rows — exactly the
final 28-row prefill in the 32K continuation, which is why everything
before position 31,892 was bit-exact.

**Fix.** `m5_graph_dense_mm` passes the original full-capacity tensors
(not the width-sized view) to `m5_graph_dense_mm_rows` when the EXACT
dispatch covers a single member (`m5_exact_n == 1`); the view is at offset
0, so the data is identical and the padded-kernel dispatch now matches
serial. The dead tile machinery
(`ds4_gpu_m5_matmul_q8_0_fixed_tensor`, `ds4_gpu_m5_prefill_nax_tile`, the
fixed-tile NAX branch) was removed from `ds4_metal.m`/`ds4_gpu.h`, and the
server's growth prefills (frontier > 0) now batch as well as initial
prefills, keeping co-resident sessions lockstep.

**Earlier hypotheses, ruled out.** 1024-phase batched-vs-scalar decode
(the final-phase MTP decodes are batched in both modes and the trajectory
stayed aligned across them; a server-side forced-scalar first decode does
not remove the divergence). Growth-prefill ordering (31,864 pre-state
identical). Batched-MTP slot/member order (`--mistral5-decode-order`
fixture: `worst=0`, identical accepted tokens). On-disk KV cache
(no-`--kv-disk-dir` run reproduced the divergence).

**Post-fix evidence (real Nano, packed EXACT vs serial).** Layer dumps in
the final T=28 prefill: all nine block-5 tensors byte-identical. Persistent
state at 31,892: 155/155 buffers identical (was 152/155); 31,849 and the
31,864 pre-state also identical. MTP trunk readout: 138/138 per-position
files identical. Matched 32K continuation
(`bench-mistral-continuation-same.py`): all six response+reasoning SHA-256
hashes identical per worker and phase — 1024 `dac13b08`/1 tok, 32K
`6fdb916b`/14 tok, cached-generation w0 `f1a4e6aa`/110 tok, w1
`f2c14fcf`/113 tok (previously packed w1 was `5584c7d1`/110). All eight
standard fixtures (standard + quality, grouped experts on/off, short +
wide) `max_diff=0` — 112 assertions, zero non-zero. The
`--mistral5-decode-batch-vs-scalar` fixture documents that the batched T=2
decode remains intentionally not bit-exact with the scalar T=1 decode at
the engine level (a different Q8 schedule); that gap is outside the prefill
bit-exactness guarantee.

**Serving cost (8-trial, 12 concurrent x 1,000-token requests).**
serial/packed x4 in alternating pairs, `bench-mistral.sh` with
`--prefill-chunk 4096`, 12/12 successful requests in every trial:

| Trial | Active PP t/s | Active TG t/s | Request latency (ms) | ITL (ms) |
| --- | ---: | ---: | ---: | ---: |
| 1-serial | 1,191.08 | 208.25 | 58,148.99 | 52.64 |
| 2-packed | 1,026.35 | 204.20 | 59,486.20 | 53.16 |
| 3-packed | 1,025.90 | 206.79 | 62,417.94 | 54.22 |
| 4-serial | 1,043.77 | 212.14 | 60,707.00 | 52.80 |
| 5-packed | 1,058.66 | 209.27 | 57,339.32 | 51.83 |
| 6-serial | 1,063.89 | 208.98 | 58,567.55 | 52.46 |
| 7-serial | 1,072.24 | 209.86 | 58,647.19 | 52.04 |
| 8-packed | 1,069.61 | 213.04 | 58,877.46 | 51.69 |
| serial mean | 1,092.74 | 209.81 | 59,017.68 | 52.48 |
| packed mean | 1,045.13 | 208.32 | 59,530.23 | 52.73 |

Packed EXACT is -4.36% active prefill throughput, -0.71% active decode,
+0.87% request latency — flat. The cost is expected, not a regression:
EXACT mode replays each member through a single-session forward at its own
width, so the 12-session lockstep budget (~341 rows/member/round for a
1,000-token prompt at the 4096 budget) runs 36 smaller forwards where
serial runs 12 larger ones. The TILED variant's +10.5% active PP came from
the batched 4092-row GEMM that EXACT mode deliberately gives up for
bit-exactness. In the 2-session 32K continuation the member widths
(1,400-2,048) are wide enough that per-member replay costs nothing: both
modes sustain ~1,350-1,385 t/s on the 4,096-row growth prefills. Enable
`DS4_M5_Q8_FIXED_ROWS=1 DS4_M5_PREFILL_BATCH_MODE=packed` where
long-history text identity is required; use `DS4_M5_PREFILL_BATCH_MODE=serial`
when raw short-prompt prefill throughput matters more.

### Nano GDP decode overlap — 24 December 2026

Apple M5 Max, resident Nano Q8_0/MXFP4, 12 sessions, 2K coding prompts,
1,024-token output limit and seed 42. The split target profiler reports
median trunk/head/readback times of 60.20/2.45/0.20 ms at 12 rows and
81.60/2.50/0.38 ms at 24 rows. The extra synchronization is diagnostic
only and was disabled for throughput comparisons.

| `DS4_M5_BATCH_GDP_GATE_OVERLAP` | Control active TG | Overlap active TG |
| --- | ---: | ---: |
| Plain, two runs per side | 193.15 t/s | 195.11 t/s (+1.0%) |
| Forced MTP, two runs per side | 205.18 t/s | 207.65 t/s (+1.2%) |

All 96 requests in the eight clean trials completed without errors.
One additional speculative trial was excluded because a second client
sent 12 extra requests. `--mistral5-gdp-gate-overlap` matched logits
byte-for-byte and accepted tokens at both widths. The gate path remains
opt-in. Step 0026.08 also includes an independent opt-in for concurrent
GDP session convolution and recurrent scan (`DS4_M5_BATCH_GDP_STATE_OVERLAP`).

**Edge state-overlap follow-up (`603fb5ed`).** With gate overlap enabled
in every trial, state overlap lost in both orders at 12 concurrent
sessions with forced MTP:

| Order | State overlap | Active TG (t/s) | Median full-width target (ms) |
| ---: | --- | ---: | ---: |
| 1 | off | 213.97 | 74.75 |
| 2 | on | 199.49 | 80.68 |
| 3 | on | 201.37 | 79.80 |
| 4 | off | 203.90 | 78.78 |

Active TG averaged 208.94 off versus 200.43 on (**−4.1%**).
All 48 requests completed without errors. The Edge fixture
`--mistral5-gdp-state-overlap` matched logits and accepted tokens at 12
and 24 rows, including a plain step after 12 rejected drafts.
State overlap was removed in step 0026.09. The Edge server unit suite passed; all 92
recipe steps matched their pinned trees and Edge history with
`python3 tp-patches/maintain.py --offline --skip-tests`.

To reproduce the historical experiment, build `ds4-server` and `ds4_test`
at `603fb5ed` and run the
following with `MODEL` pointing to the Nano Q8_0/MXFP4 GGUF:

```sh
DS4_M5_MTP_LOOKUP=0 ./ds4_test --mistral5-gdp-state-overlap "$MODEL"
export BENCH_MODEL="$MODEL" BENCH_CONTEXT=262144 BENCH_ISL=2000
export BENCH_OSL=1024 BENCH_TIMEOUT=300 BENCH_MTP=0 CONCURRENT=12
export DS4_M5_MTP_LOOKUP=0 DS4_M5_SPARSE_UP=1 DS4_M5_BATCH_PROFILE=1
export DS4_M5_MTP_ADAPTIVE=0 DS4_M5_NATIVE_PREFILL=0
export DS4_M5_BATCH_QKV_OVERLAP=1 DS4_M5_BATCH_GDP_GATE_OVERLAP=1
unset DS4_M5_BATCH_TARGET_PROFILE
for trial in 1:0 2:1 3:1 4:0; do
  DS4_M5_BATCH_GDP_STATE_OVERLAP="${trial##*:}" \
    bash tp-patches/bench-mistral.sh "$PWD" "gdp-state-${trial%:*}" \
      --mtp --prefill-chunk 4096
done
```

### Nano routed-expert reduction plus RMSNorm — 24 December 2026

The experiment fused the grouped MoE weighted sum and RMSNorm for Nano's
768-channel latent in the batched target trunk. Gate overlap was enabled
on both sides. The real-model fixture matched logits byte-for-byte and
accepted tokens at 12 and 24 rows, including after 12 rejected drafts.

| Order | Reduce + RMSNorm | Active TG (t/s) | Median 24-row target (ms) |
| ---: | --- | ---: | ---: |
| 1 | separate | 209.65 | 75.28 |
| 2 | fused | 195.69 | 81.76 |
| 3 | fused | 198.59 | 81.29 |
| 4 | separate | 200.81 | 80.21 |

Same Nano 12-session 2K/1024 coding workload with forced MTP, seed 42
and the split profiler off. All 48 requests completed without errors.
Fusion averaged 197.14 versus 205.23 active t/s (**−3.9%**) and lost in
both run orders. Removed from the working tree without packaging it.
Raw trial logs, configurations and `rejected-experiment.patch` are in
the local `ds4-bench-moe-rms-edge` benchmark directory.

### Nano Metal decode encoder trace — 24 December 2026

On Edge `30f47981`, run the resident Nano Q8_0/MXFP4 12-session
2K/64-token workload with forced MTP and gate overlap. Set
`DS4_METAL_ENCODER_TIMELINE` to a fresh output file and
`DS4_M5_SESSION_BATCH_LOG=1` to identify exact batch widths. Twelve
requests finished without errors. The trace contains 35 complete target
command buffers with 24 live rows. Medians per target buffer:

| GPU encoder group | Time |
| --- | ---: |
| All timed encoders | 72.88 ms |
| Q8 matmul, including the vocabulary projection | 30.54 ms |
| Routed MXFP4 expert up + down | 28.32 ms |
| GDP scan | 2.86 ms |
| GDP QKV convolution | 1.58 ms |
| Routed sum + RMSNorm, separate encoders | 0.30 ms |

Q8 matmuls and routed MXFP4 account for a median 80.9% of time
inside these encoders. The biggest routed grids are 512×240 and
96×240 threadgroups (expert up and down respectively), at four
SIMDgroups per threadgroup. The trace adds pass boundaries and is
diagnostic only; it is not a throughput measurement. The raw trace,
run settings, and aggregation script are in `nano-decode-metal-trace`
under the local benchmark directory.

**Wider routed-MXFP4 threadgroups.** The experiment used eight
SIMDgroups instead of four for small resident route-pair grids on M5.
The real Nano fixture matched logits and accepted tokens at 12 and
24 rows, including rollback after 12 rejected drafts. Clean rerun on
Edge `30f47981`, 12 sessions, 2K/1024 coding, forced MTP, gate overlap
enabled throughout, encoder tracing disabled:

| Order | Threadgroup width | Active TG (t/s) | Median full-width target (ms) |
| ---: | --- | ---: | ---: |
| 1 | four SIMDgroups | 211.60 | 75.31 |
| 2 | eight SIMDgroups | 209.24 | 76.94 |
| 3 | eight SIMDgroups | 208.80 | 76.97 |
| 4 | four SIMDgroups | 209.77 | 76.56 |

All 48 requests completed without errors. The eight-SIMDgroup variant
averaged 209.02 versus 210.69 active t/s (**−0.8%**) and showed no
improvement in either order. Removed from Edge without packaging it.
Raw logs, per-trial settings, and `rejected-experiment.patch` are
retained in the local `ds4-wide-route-rerun.yjw3Ak` directory.

**GPU-built compact expert grid (infeasible on Metal).** The
experiment appended the active expert IDs and two
`MTLDispatchIndirectBufferData` records to the route count buffer via a
one-SIMDgroup kernel, then dispatched the routed-MXFP4 pair kernels
with `dispatchThreadgroupsWithIndirectBuffer:` so only active-expert
tiles ran instead of all `T*K` route slots. The real-Nano parity
fixture failed on the first step: every output float kept its fill
value, i.e. the indirect dispatch launched zero threadgroups. A
standalone probe (`indtest.m`) pinned the cause: a writer kernel in the
same command buffer encoded a correct record
(`0 0 0 1 2 1`, verified after completion) before an indirect dispatch
of a second kernel, and the dispatch still launched nothing with no
command buffer error. Metal samples indirect dispatch arguments from
the buffer at CPU encode time, not at GPU execution time, so a
GPU-produced grid cannot feed a dispatch in the same (or a later)
command buffer without a blocking readback, which would serialize the
encoded layers. The per-layer threadgroup waste the compact grid would
have removed is small — idle route-pair threadgroups perform three
loads and exit, roughly 0.5% of the active pair-kernel work at 24
rows — so the work-stealing alternative was not pursued. Removed from
Edge without benchmarking it. The probe, its output, the parity logs,
and `rejected-experiment.patch` are retained in the local
`ds4-compact-grid.lTsGNf` directory.

**Q8 MPP k-loop variants (k64, u2).** The M5 12–31-row padded decode
matmuls (`kernel_mul_mm_q8_0_f32_nax_direct_rhs`) run 96 serial
run/stage/barrier 32-k steps per dispatch; the N=3072 group is 14.85 ms
of the 30.56 ms per-batch Q8 total at ~6× off the memory floor. Two
variants were tried, both opt-in and both falling back to the 32-k
one-step kernel when the pipeline or threadgroup memory is missing:

- `DS4_M5_Q8_MPP_K64`: one 64-k MPP step per barrier (the tensor unit
  steps the 64-k tile in 32-k chunks, so the accumulation order is
  unchanged), 16 KiB threadgroup memory.
- `DS4_M5_Q8_MPP_U2`: two 32-k MPP steps per barrier. The first
  (two-buffer, 8 KiB) form failed parity nondeterministically
  (maxdiff 0.448 then 0.668 across runs, bit-identical in an isolated
  single-dispatch probe): MPP `run()` does not retire the
  tensor-core reads of the threadgroup operand on return — the
  `threadgroup_barrier` does — so restaging a buffer the pair just
  read races under load. The corrected form rotates four 32-k buffers
  (chunk j → buffer j % 4, a buffer is restaged only two pairs after
  its last read), 16 KiB.

k64 passed the real-Nano parity fixture (5 steps byte-exact at 12
sessions, 12 rejected-draft rollbacks). The u2 four-buffer form
passed it after fixing a pair-selection bug (odd pairs had read the
stale buffers). Four-trial benchmarks, 12 sessions, 2K/1024, forced
MTP, standard gate-overlap environment, port 18458:

| Variant | t1 | t2 | t3 | t4 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| k64 (control/k64/k64/control) | 208.07 | 198.45 | 201.42 | 201.90 | −4.9% (199.94 vs 204.99) |
| u2 four-buffer (control/u2/u2/control) | 210.81 | 197.55 | 201.23 | 206.19 | −4.4% (199.39 vs 208.50) |

All 96 requests completed without errors; max resident-slot queue 12.
Both variants lost by the same ~4–5% in both orders: the 16 KiB
threadgroup budget halves the concurrent threadgroups per core, and
the lost latency hiding on the staging device reads outweighs the
halved barrier/run/stage count. The 8 KiB one-step kernel is the local
optimum for this family. Removed from Edge without packaging them.
The generalized parity fixture (per-setting env toggle, maxdiff
diagnostics) was kept in `tests/ds4_test.c`. Raw logs, per-trial
settings, and `rejected-q8-mpp-variants.patch` are retained in the
local `ds4-k64-q8` directory.

**Q8 NAX deep staging ring (p4).** The padded 12–31-row decode
matmuls (`ds4_gpu_m5_matmul_q8_0_padded_tensor`) dispatch
`kernel_mul_mm_q8_0_f32_nax_direct_rhs` with 48 threadgroups for the
N=3072 projections (132 dispatches per 24-row batch at 112.5 µs mean,
14.85 ms of the 72.45 ms batch) at ~172 GB/s effective — 4–5× off the
memory floor, the same shape running at 354 GB/s at 4096
threadgroups. Hypothesis: with only 48 concurrent threadgroups the
2-stage A-staging pipeline cannot hide the weight-tile dequant device
read latency. `DS4_M5_Q8_NAX_P4` (default on) added a four-stage A
ring (`kernel_mul_mm_q8_0_f32_nax_direct_rhs_p4`, new `NS` template
parameter on `kernel_mul_mm_mpp_direct_rhs`, 16 KiB threadgroup
memory): k-step i reads buffer i and restages buffer i−1, whose reads
the previous `threadgroup_barrier` retired, so the ring keeps one
barrier per step and the matmul order — hence the arithmetic — is
unchanged. The real-Nano parity fixture (`--mistral5-q8-nax-p4`)
passed: 5 steps byte-exact at 12 sessions with 12 rejected-draft
rollbacks. Four-trial benchmark, 12 sessions, 2K/1024, forced MTP,
standard gate-overlap environment, port 18458, order
control/variant/variant/control:

| Variant | t1 | t2 | t3 | t4 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| p4 (control/p4/p4/control) | 186.34 | 182.64 | 184.44 | 186.79 | −1.6% (183.54 vs 186.57) |

All 48 requests completed without errors; no resident-slot queueing in
any trial. The p50 cross-check agrees (202.91 vs 207.97, −2.4%). The
16 KiB threadgroup budget cost — the same one that sank k64 and the
u2 four-buffer form — outweighs the added latency hiding: the 8 KiB
2-stage kernel remains the local optimum for this family, and the
N=3072 group's 48-threadgroup shape needs more threadgroups, not a
deeper per-threadgroup pipeline. Removed from Edge without packaging
it. Raw logs retained in the local `ds4-k64-q8` directory
(`bench-nax-p4`).

**Q8 NAX 32-row weight tile (r32).** p4 established that the 8 KiB
2-stage form is the local optimum per threadgroup, so the next lever
for the 48-threadgroup N=3072 decode shape (132 dispatches per
24-row batch at 112.5 µs mean, 14.85 ms of the 72.45 ms batch,
~172 GB/s effective) was the threadgroup count. `DS4_M5_Q8_NAX_R32`
(default off) instantiated `kernel_mul_mm_mpp_direct_rhs` with a
32-row weight tile (`kernel_mul_mm_q8_0_f32_nax_direct_rhs_r32`, new
`NR0_T` template parameter, 4 KiB threadgroup memory): 96
threadgroups for the N=3072 shape, same matmul order per output
element, so bit-identical. The real-Nano parity fixture
(`--mistral5-q8-nax-r32`) passed: 5 steps byte-exact at 12 sessions
with 12 rejected-draft rollbacks. Four-trial benchmark, 12 sessions,
2K/1024, forced MTP, standard gate-overlap environment, port 18458,
order control/variant/variant/control:

| Variant | t1 | t2 | t3 | t4 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| r32 (control/r32/r32/control) | 194.77 | 185.80 | 190.75 | 189.04 | −1.9% (188.28 vs 191.91) |

All 48 requests completed without errors; no resident-slot queueing
in any trial. The p50 cross-check agrees (205.13 vs 210.44, −2.5%).
Every threadgroup reads the full f32 activation tile (32 tokens ×
3072 K × 4 B), so halving the weight tile doubles activation
traffic and cancels the extra threadgroups. The 64-row tile at 48
threadgroups is the local optimum for this family; with p4, k64, u2,
and r32 all losing, the N=3072 group's gap to the 354 GB/s floor
(354 GB/s at the 4096-threadgroup LM head shape) cannot be closed
by tiling changes under the bit-exact constraint — it would require
cutting activation traffic (an f16 activation path changes the
arithmetic) or a different kernel structure. Removed from Edge
without packaging it. Raw logs retained in the local `ds4-k64-q8`
directory (`bench-nax-r32`).

**Mixer small product overlap (0026.11).** Promoted. The small
plain-Q8 mixer products — GDP decay (64-dim) and beta (128-dim) in the
32 GDP blocks and the DSA index key (64-dim) in the 8 attention
blocks, 72 single/threadgroup `kernel_mul_mm_q8_0_f32` dispatches per
24-row batch at ~82 µs mean, ~3.3 ms GPU-busy plus serial launch
latency — ran serially after the concurrent QKV region ended.
`DS4_M5_MIXER_SMALL_OVERLAP=1` moves them inside the concurrent
encoder: each writes its own output buffer and only reads the shared
`normed` input, so they are independent of the QKV/gate tiles and of
each other, and closing the concurrent encoder preserves ordering
against the sections that consume their outputs. Same kernels and
buffers as the serial path; only the execution ordering changes, so
logits are byte-identical. The real-Nano parity fixture
(`--mistral5-mixer-small-overlap`) passed: 5 steps byte-exact at 12
sessions with 12 rejected-draft rollbacks. Four-trial benchmark, 12
sessions, 2K/1024, forced MTP, standard gate-overlap environment,
port 18458, order control/variant/variant/control:

| Variant | t1 | t2 | t3 | t4 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| mixer-small (control/variant/variant/control) | 216.11 | 225.76 | 225.93 | 216.37 | +4.4% (225.85 vs 216.24) |

All 48 requests completed without errors; no resident-slot queueing in
any trial. The p50 cross-check agrees (242.98 vs 231.74, +4.8%).
Controls agree with each other to 0.1% and variants to 0.1%, so the
gap is not variance. An earlier confirmation round agreed in
direction (variants 207.42/209.71 beat the warm control 202.42; its
first control trial, 171.63, was a 93 s cold-start outlier versus
75 s for every other trial). Packaging note: the generalized decode
parity helper left in `tests/ds4_test.c` by the rejected nax
experiments (`e90087d2`) was its own source commit, so the promotion
ships as two steps — `0026.10-decode-parity-helper.patch` (tests only)
and `0026.11-mixer-small-overlap.patch` (feature) — because the recipe
count invariant maps one recipe step per Edge source commit. Raw logs
retained in the local `ds4-k64-q8` directory (`bench-mixer-small`).

**GDP session batch (0026.12).** Promoted. The per-session loop runs the
32 GDP blocks' conv4 history update and SSM scan as 768 dispatches per
24-row decode batch (384 conv4 at ~4.2 µs plus 384 scan at ~7.6 µs, with
~4.7 µs mean CPU encode gap each), ~8.1 ms wall per batch.
`DS4_M5_GDP_SESSION_BATCH=1` collapses a uniform-width batch (2-12
sessions, same width and MTP status) into one dispatch pair per block:
conv4 is split into three per-q/k/v-channel kernels (grid.y = session)
and the scan is one simdgroup kernel (grid.z = session), 96 conv4 plus
32 scan dispatches per batch. The per-session hist/snap/state buffers
are declared kernel parameters, because this driver (macOS 26.7.3, M5
Max / AGXG17) only maps buffers a kernel references: raw gpuAddress
indirection through a table buffer silently reads 0 and discards writes
for buffers of 16 KB or more (reproduced in a standalone harness), and
the classic argument-buffer API (`newArgumentBufferWithLength:`,
`setArgumentBuffer:offset:atIndex:`) is absent from this runtime — only
the Metal 4 argument-table API exists, and a plain struct-of-pointers
buffer is not mapped in the server's process context. `a_log`/`dt_bias`
ride in the `setBytes` args struct to stay within the 31 buffer-parameter
limit (verified maximum on this driver). The per-session math is the
released kernels' bodies, so the results are byte-identical to the loop.
The real-Nano parity fixture (`--mistral5-gdp-session-batch`) passed:
5 steps byte-exact at 12 sessions with 12 rejected-draft rollbacks.
Four-trial benchmark, 12 sessions, 2K/1024, forced MTP, standard
gate-overlap environment, port 18458, order
control/variant/variant/control:

| Variant | t1 | t2 | t3 | t4 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| gdp-session-batch (control/variant/variant/control) | 222.40 | 232.16 | 230.09 | 227.95 | +2.6% (231.13 vs 225.18) |

The p50 cross-check agrees (250.52 vs 243.49, +2.9%). Controls agree to
2.5% and variants to 0.9%; the distributions do not overlap (control
max 227.95 < variant min 230.09). All 48 requests completed without
errors; no resident-slot queueing in any trial. The measured gain is
below the 4.4-6% pre-estimate: the 3-way conv4 split (96 dispatches
instead of 32) and the 27-30 buffer binds per dispatch cost part of the
savings. Packaging note: the first benchmark round ran against a stale
`ds4-server` binary (built before the rewrite) and produced invalid
variant numbers (11 of 12 requests failed at the first decode batch
with `native decode batch failed`); the server was rebuilt and the full
four-trial round rerun clean. Raw logs retained in the local `ds4-k64-q8`
directory (`bench-gdp-batch`).

**Attention session batch (attn-batch).** The GDP batch left the
per-session attention path as the next dispatch-count target: each
(session, attention block) step runs `kv_store` + idx-k layernorm +
DSA key selection (~10 dispatches) + `attn_pair` + `attn_merge`.
`DS4_M5_ATTN_SESSION_BATCH` (default off) added three batched kernels
— `kernel_m5_kv_store_batch` (grid.z = session),
`kernel_m5_attn_pair_batch` (grid.x folds head-pair × session, six
sessions per dispatch at the 31-parameter limit), and
`kernel_m5_attn_merge_batch` (grid.x folds row × session, twelve
sessions) — with per-session buffers as declared kernel parameters and
per-session positions in the `setBytes` args struct (a device pos
buffer would race the in-flight command buffers). The per-session
math is the released kernels' bodies, and the DSA selection plus
idx-k layernorm stay per-session. The real-Nano parity fixture
(`--mistral5-attn-session-batch`) passed: 5 steps byte-exact at 12
sessions with 12 rejected-draft rollbacks, both alone and combined
with `DS4_M5_GDP_SESSION_BATCH=1`; the profiler confirmed the batched
kernels dispatch (40 kv_store, 80 pair, 40 merge over 5 steps).
Six-trial benchmark, 12 sessions, 2K/1024, forced MTP, standard
gate-overlap environment plus `DS4_M5_GDP_SESSION_BATCH=1`, port
18458, order control/variant/variant/control then control/variant:

| Variant | t1 | t2 | t3 | t4 | t5 | t6 | Mean vs control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| attn-batch (ctl/var/var/ctl/ctl/var) | 228.81 | 231.87 | 231.56 | 232.01 | 221.66 | 224.17 | +0.75% (229.20 vs 227.49) |

The p50 cross-check agrees (253.25 vs 251.07, +0.87%; p50 positive in
all three paired rounds). All 72 requests completed without errors;
no resident-slot queueing in any trial. The gain is within trial
noise on the mean metric (control spread 221.66-232.01 overlaps the
variant spread 224.17-231.87; one paired round negative) and far
below the GDP batch's non-overlapping +2.6%. DSA key selection and
idx-k layernorm remain per-session. At full width the three batched
kernels remove 256 dispatches per step (36 to 4 per attention block,
eight blocks); the DSA dispatch count depends on context length and
is higher above the split-selection threshold. Removed from Edge
without packaging it. Raw
logs retained in the local `ds4-k64-q8` directory
(`bench-attn-batch`).

**Decode command-buffer profile and family-cost isolation (round-end
study).** After the attention session batch came out neutral, a
profiling pass established where the decode step's time actually goes,
using the existing `DS4_METAL_CB_TIMES` command-buffer probe (per-buffer
GPU span) and `DS4_M5_BATCH_PROFILE` (per-stage split) on the standard
12-session, 54-token prompt / up to 512 generated tokens, forced-MTP
diagnostic workload (port 18458).

Per step (means over the steady-state run):

| Stage | Time | Share |
| --- | ---: | ---: |
| target forward (44 blocks, 24 rows) | 62.2 ms | 88% |
| MTP draft prediction (nextn layer) | 5.5 ms | 8% |
| CPU sampling (top-p, 24 rows) | 1.6 ms | 2% |
| MTP cache advance | 1.4 ms | 2% |

Command-buffer accounting over 23.3 s of decode: 335 large buffers
(target forwards, 58.6 ms mean GPU span) plus 679 small buffers
(draft/advance, 2.9 ms mean). Summed GPU span is 92.9% of decode wall
time, including any gaps inside those spans; summed CPU encode is
1.7%. The large buffers' commit-to-done time exceeded their GPU span
by 0.21 ms on average. The target forward dominates this workload;
the command-buffer span alone does not measure GPU utilization or
isolate kernel launch costs.

Family isolation (temporary timing-only gates that no-op a family's
kernels while the rest of the step runs on stale data; MTP disabled,
with 12 rows in the steady-state samples). These are timing deltas
from separate runs, not isolated kernel measurements:

| Diagnostic arm | Mean target time | Difference from baseline |
| --- | ---: | ---: |
| baseline | 48.44 ms | — |
| skip attention compute | 47.71 ms | −0.74 ms |
| skip GDP conv4 + scan | 44.88 ms | −3.56 ms |

Means are unweighted across the eight profile windows per arm.
Changing intermediates also changes downstream routing. These deltas
cannot be scaled to the 24-row MTP step or used to attribute its
remaining time to MoE. The separate MTP-on DSA-skip diagnostic used
the same short prompt. It did not reach Nano's 2,048-key sparse
threshold, so it did not measure the sparse selection chain or its
launch cost.

The temporary gates were removed. The measurements establish that
target forward is the largest stage on this workload. Separating its
dense Q8 and routed MXFP4 work requires direct timing with both paths
intact. The original logs were written under the local `ds4-k64-q8`
directory (`prof-gpu`, `ab-dsa`, `ab-fam0`).

**Direct matmul timing, sparse decode.** Profiled Edge `04ea04b7`
with `DS4_METAL_ENCODER_TIMELINE`, the promoted decode switches on,
and forced MTP. Twelve concurrent greedy Nano requests each used
2,312 prompt tokens and generated 96 tokens. All 12 completed; the
server logged 12 resident-slot queue entries. The sample contains
49 full-width target buffers identified by their 56 routed matmul
dispatches (28 up and 28 down), each on a 240-route grid (24 rows).

| GPU timing per full-width target buffer | Median |
| --- | ---: |
| Target buffer span | 67.31 ms |
| Routed MXFP4 up + down | 27.34 ms |
| Routed MXFP4 up / down separately | 14.73 / 12.56 ms |
| Dedicated Q8 passes | 16.94 ms |
| All Q8-containing passes, including mixed concurrent groups | 25.45 ms |
| Sparse DSA score and select passes | 1.71 ms |

The mixed passes do not expose Q8's individual contribution. The
timeline inserts encoder boundaries, so these are diagnostic timings,
not a throughput result. Sparse DSA ran 192 score/select dispatches
per full-width buffer at this context length. Routed MXFP4 is the
largest separately timed family; a candidate for byte-exact testing
is computing four expert output rows per SIMDgroup to reuse input
loads while retaining each output's existing lane mapping, FMA order,
and reduction. The previous wider-threadgroup trial kept two output
rows per SIMDgroup and tested a different change. No kernel candidate
was timed here. Trace and request results were saved in the local
`ds4-matmul-sparse.sAG59s` directory.

**Routed MXFP4 four output rows per SIMDgroup.** Reused each lane's
activation loads across four output rows instead of two, with the
same per-output block order, FMA sequence and SIMD reduction. Nano
parity passed all five steps across 12 sessions, with identical logits
and accepted tokens and 12 rejected drafts. The standard 12-session,
2K/1024 forced-MTP benchmark ran control/variant/variant/control:

| Active TG (t/s) | Control A | Variant A | Variant B | Control B | Variant vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mean | 225.41 | 216.92 | 224.59 | 222.70 | −1.47% |
| p50 | 245.35 | 233.00 | 237.14 | 243.24 | −3.78% |

All 48 requests completed with zero errors. Each trial logged 12
resident-slot queue entries, within the limit. The wrapper reported
a shell interpolation error after printing the fourth result; the
four AIPerf and server logs were checked separately. Removed the
candidate without promotion. Logs and the experiment diff are under
the local `ds4-mxfp4-r4.SZ8cDy` directory.

**MXFP4 prefill direct register scatter.** The candidate wrote the
SIMD accumulators directly to the route outputs, removing the
threadgroup-memory transpose and reducing scratch from 16 to 8 KiB.
Real Nano logits were byte-identical at 4,096 tokens, following a
512-token extension, and on the next decode step. The parity timeline
confirmed 112 expert dispatches per path. In that trace the 4,096-token
expert passes totaled 1,318 ms (control) and 1,351 ms (variant).

Six serving trials at 12 concurrent requests, 4K input and one output
token, order control/variant/variant/control/control/variant:

| Metric | Control A | Variant A | Variant B | Control B | Control C | Variant C | Variant vs control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Active PP (t/s) | 1,332.44 | 1,321.77 | 1,336.26 | 1,296.17 | 1,325.85 | 1,331.60 | +0.89% |
| Mean TTFT (ms) | 36,006.73 | 36,298.15 | 35,903.60 | 37,014.15 | 36,186.00 | 36,029.94 | −0.89% |

All 72 requests completed with zero errors and 12 queue entries per
trial. The throughput ranges overlap and the extra pair gained only
0.43%. Together with the slower traced expert passes, this was not
enough evidence for promotion. Logs and diff are under the local
`ds4-pp-scatter.RiOy0D` directory.

**MXFP4 prefill two-pass output transpose (8 KiB scratch).** Kept
coalesced writes, halved threadgroup scratch, and split the output
transpose at 32 routes for 48- and 64-route tiles. Nano logits were
byte-identical at 4,096 and 4,608 tokens and on the next decode step;
the trace confirmed 112 candidate dispatches. In the same 12-request
4K/1 serving workload, active PP was 1,323.73 / 1,063.01 / 1,061.64 /
1,269.09 t/s (control/variant/variant/control), a mean loss of
18.06% (1,062.33 vs 1,296.41 t/s). Mean TTFT increased 21.99%
(45.17 vs 37.02 s). All 48 requests completed without errors, with
12 resident-slot queue entries per trial. Removed without promotion;
logs and diff are under the local `ds4-pp-half-scratch.ZnX4nP` directory.

**Q8 narrow padded RHS.** Used 16-row and 24-row TensorOps tiles for
12–16 and 17–24 live rows respectively, keeping the 64-row weight
tile and 32-K loop. Real Nano passed all five byte-exact decode
steps at 12 sessions with identical accepted tokens and 12 rejected
drafts. The trace confirmed 653 passes containing the 16-row pipeline
and 418 containing the 24-row pipeline. The standard 12-session
2K/1024 forced-MTP control/variant/variant/control benchmark gave
226.94 / 211.45 / 219.38 / 225.84 active TG t/s: **−4.85%** mean
(215.42 vs 226.39), **−5.31%** p50 (237.51 vs 250.82). All 48
requests succeeded with 12 resident-slot queue entries per trial.
Narrowing the activation tile regressed both trial orders. Removed
without promotion. Logs and diff are in the local
`ds4-q8-narrow-rhs.Iz7OdJ` directory.

**Prefill expert route-tile sweep.** Used the existing
`DS4_M5_PP_EXPERT_TILES` override to compare two and eight tiles
against the default (four for 4K). Both matched logits byte-for-byte
at 4,096 tokens, after a 512-token extension and after one decode
step. Each 4K trace confirmed 56 dispatches using the selected grid.
The 12-request 4K/1 serving results:

| Candidate | Controls (PP t/s) | Candidates (PP t/s) | Mean change |
| --- | --- | --- | ---: |
| Two tiles, original and reverse orders | 1,302.94, 1,231.30, 1,325.24, 1,291.56 | 1,322.69, 1,252.05, 1,292.20, 1,299.05 | +0.29% |
| Eight tiles | 1,237.37, 1,255.08 | 1,247.82, 1,254.78 | +0.41% |

Two tiles gained 1.60% in the first round but lost 0.98% in the
reverse round. Its isolated 4K expert trace was slower as well
(1,423.59 vs 1,319.86 ms). All 144 requests succeeded, with 12
resident-slot queue entries per trial. Kept the default schedule
and removed the temporary parity fixture. Logs and fixture diff
are under the local `ds4-pp-tiles.02HiQp` directory.

**Routed MXFP4 packed nibble lookup.** Tested two replacements for
the constant table in the small-batch expert kernel: packed integer
magnitudes converted to float, then construction using only the float
bit fields. A CPU check reproduced all 16 float patterns, including
negative zero. Both variants nevertheless failed real-Nano parity
on the first 12-session decode step: maximum logit difference
0.00306963921 in all sessions. The lookup check does not establish
identical GPU dot-product code generation. Neither variant was
benchmarked; both were removed. The two logs are under the local
`ds4-mxfp4-packed-nibbles.EG1dYR` and `ds4-mxfp4-nibble-bits.CTJ4QJ`
directories; the latter also contains the final experiment diff.

**Prefill attention merge scale sharing.** Replaced repeated
exponentials in the final four-head merge with a SIMD-lane shuffle
of the same scale values, retaining the accumulation order. Nano
passed byte-exact parity at 4,096 and 4,608 tokens and on the next
decode step. The trace confirmed 16 attention dispatches per mode;
the 4,096-token attention passes totaled 139.92 ms in the control
and 142.26 ms in the candidate. In four 12-request 8K/1 serving
trials (control/variant/variant/control), active PP was 1,288.03 /
1,303.75 / 1,138.30 / 1,173.55 t/s; mean PP fell 0.79% and mean
TTFT rose 1.05%, with substantial trial drift. All 48 requests
completed without errors, with 12 queue entries per trial. Removed
without promotion; logs and diff are under `ds4-pp-attn-merge.CNvJft`.

**Wide DSA selector for sparse decode (0026.13, promoted opt-in).**
`DS4_M5_DSA_WIDE_DECODE=1` selects the existing 1,024-thread radix
selector for batches of one or two token rows below the split-selection
threshold, if the pipeline supports that threadgroup size. The default
scheduling policy is unchanged. On M5 Max with real Nano Q8_0/MXFP4
and 8,192 prompt tokens, all five decode steps matched logits and
accepted tokens byte-for-byte across 12 sessions, including 24 rejected
draft rollbacks. The trace confirmed 480 candidate dispatches;
median selection passes were 31.04 → 22.33 µs (one row) and
29.08 → 23.15 µs (two rows).

| Active TG (t/s) | Control A | Variant A | Variant B | Control B | Candidate vs control |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mean | 206.76 | 213.10 | 214.56 | 212.57 | +1.99% |
| p50 | 214.05 | 219.15 | 221.56 | 217.28 | +2.17% |

The 12-session, 8K/512, forced-MTP AIPerf runs used promoted decode
settings and port 18458. All 48 requests succeeded, with 12
resident-slot queue entries per trial. Both candidate runs exceeded
both controls on both metrics. This does not establish a win across
the entire eligible context range, so the switch remains explicit.
Logs are in the local `ds4-dsa-wide-decode.7SKteA` directory.

**Resident Q8 half-weight cache.** The candidate cached the same
half-rounded operands used by the Q8 tensor tile for resident
3,072-by-3,072 projections (2.25 GiB cap). It passed five exact
Nano steps at 12 sessions, with 12 rejected drafts. The trace
contained 160 passes using the F16 direct RHS pipeline. The standard
12-session 2K/1024 forced-MTP benchmark (control/variant/variant/control)
returned 194.44 / 177.33 / 192.92 / 191.17 active TG t/s, a mean
loss of 3.98% (185.13 vs 192.81); average p50 fell 7.07%.
All 48 requests succeeded with 12 resident-slot entries in each trial.
The first variant run regressed and the reverse order did not show
enough improvement to justify the cache. Removed without promotion.
Logs and diff are under `ds4-q8-half-weights.Rz38iY`.

**Prefill MXFP4 integer nibble expansion.** Replaced the table
lookup inside the direct expert matrix-fragment load with integer
construction of the same float bits. Unlike the routed decode
variant, this passed byte-exact logits at 4,096 and 4,608 tokens and
on the next decode step. The trace confirmed 112 candidate passes;
4K expert time rose from 1,503.70 to 1,526.74 ms. The 12-request
4K/1 benchmark returned 1,154.79 / 1,152.46 / 1,046.31 / 1,106.74
active PP t/s (control/variant/variant/control), a mean loss of
2.78% and a TTFT increase of 3.05%. All 48 requests succeeded, with
12 queue entries per trial. Removed without promotion. Logs and diff
are under `ds4-pp-mxfp4-packed.pfIcyL`.

**Wide DSA selection across the split boundary (0026.14, promoted
opt-in).** Extended `DS4_M5_DSA_WIDE_DECODE=1` to one- and two-row
decode below 32K keys. If the device cannot run the 1,024-thread
pipeline, the existing selector still runs. Both the original 8,192
and new 16,384-token parity fixtures passed five exact steps with
24 rejected drafts per fixture on the final implementation. The
16,384-token trace confirmed 480 wide selectors against the existing
split path (1,920 histogram dispatches in the initial trace).

At 12 sessions, 17K/512, forced MTP, all 72 serving requests passed
with 12 resident-slot queue entries per trial:

| Active TG (t/s) | Control A | Variant A | Variant B | Control B | Variant C | Control C | Variant vs control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mean | 211.32 | 233.39 | 233.61 | 231.66 | 234.00 | 231.33 | +3.96% |
| p50 | 214.43 | 233.22 | 235.48 | 232.88 | 235.13 | 231.62 | +3.67% |

The last pair tested the final shared switch; mean gained 1.15%
and p50 gained 1.52% in that pair. The slow first control inflates
the overall average, but every candidate run exceeded every control
on both metrics. The default remains unchanged. Logs are under
`ds4-dsa-wide-long.0nhJlq` and `ds4-dsa-wide-unified.r8Im5q`.

**F32 prefill router batched reduction.** Published all eight token
partials in one shared-memory barrier while keeping both SIMD sums
in the original lane order. Real Nano logits matched exactly at
4,096 and 4,608 tokens and after the next decode token. The trace
confirmed 56 candidate dispatches; router projection time for the
first 4,096 tokens fell from 207.65 to 185.26 ms (−10.8%).

| 12-session 4K/1 active PP (t/s) | Controls | Candidate | Mean change |
| --- | --- | --- | ---: |
| First round | 1,353.86, 1,229.78 | 1,343.68, 1,370.45 | +5.05% |
| Reverse round | 1,344.65, 1,287.05 | 1,316.66, 1,299.41 | −0.59% |
| Combined means | 1,303.84 | 1,332.55 | +2.20% |

All 96 requests succeeded with 12 queue entries per trial. The
isolated kernel improved, but serving did not reproduce the first
round's throughput gain; one slow control materially influenced
the combined mean. The eight-token variant was not promoted.
Logs and diff are under `ds4-pp-f32-batch-reduce.cAp447`.

**F32 prefill router 16-token tile.** Doubled weight reuse and used the
batched reduction from the eight-token experiment. Nano matched logits
byte-for-byte at 4,096 and 4,608 tokens and on the next decode token.
The trace confirmed 56 candidate passes, with 4K router projection
time improving from 207.33 to 183.20 ms. In the four standard 12-session
4K/1 trials, PP was 1,359.69 / 1,334.48 / 1,355.18 / 1,303.21 t/s
(control/variant/variant/control), +1.00% mean with overlapping ranges.
Mean TTFT fell 1.03%. All 48 requests passed with 12 queue entries
per trial. As with the eight-token variant, the kernel gain did not
translate into a repeatable serving win. Removed without promotion.
Logs and diff are under `ds4-pp-f32-n16.6dDB2t`.

**Decode directly from the shared logits buffer.** Removed the
intermediate host copy while retaining each session's own final
logits copy and sampling logic. Real Nano passed all five exact
steps at 12 sessions, with 12 rejected drafts. The target profile
showed the removed readback took 0.215–1.774 ms in the control.
Four 12-session 2K/1024 forced-MTP trials returned 230.07 / 223.22 /
223.44 / 224.25 active TG t/s (control/variant/variant/control).
Mean fell 1.69% and p50 fell 1.06%. All 48 requests succeeded with
12 queue entries per trial. Both mean comparisons lost despite the
copy saving. Removed without promotion; logs and diff are under
`ds4-tg-shared-logits.V9T4vb`.

**Q8 prefill 256-token TensorOps tile.** Doubled the aligned
prefill RHS tile from 128 to 256 while retaining the 64-row weight
tile and 32-K accumulation steps. Real Nano logits matched exactly
at 4,096 and 4,608 tokens and on the next decode token; the trace
confirmed 656 candidate dispatches. At 4,096 tokens traced Q8
TensorOps time increased from 599.44 to 2,463.29 ms. Four
12-session 4K/1 trials returned 1,361.81 / 910.83 / 943.18 /
1,365.13 active PP t/s (control/variant/variant/control), a
32.01% mean loss and a 47.15% increase in mean TTFT. All 48
requests succeeded with 12 queue entries per trial. Removed without
promotion. Logs and diff are under `ds4-pp-q8-n256.47pNTA`.

**Integrated wide DSA check with launcher settings.** Rebuilt the
promoted source and passed `ds4_test --server` and launcher syntax
validation. Four 12-session 8K/512 trials used native packed exact
prefill and adaptive MTP with history lookup enabled (control/variant/
variant/control). All 48 requests passed with 12 queue entries each.
Mean TG was 217.94 / 208.62 / 216.90 / 214.00 t/s; aggregate
mean fell 1.49% and p50 fell 1.38%. PP fell 3.51%, even though the
switch only affects decode selection, indicating run-to-run drift
in this mixed workload. The forced-MTP gains do not establish an
adaptive-MTP gain. Keep the opt-in and leave the launcher default
unchanged. Logs are under `ds4-nano-integrated.lD8wNH`.

**Q8 prefill wide prefix with a normal tail.** Used 128-token TensorOps
tiles for the bulk of an otherwise narrow-tiled prompt, retaining the
original tail kernels. Nano logits matched exactly at 4,000 and
4,511 tokens and on the next decode step. The 4,000-token Q8 trace
improved from 758.02 to 601.67 ms, with 328 wide prefix passes.
Eight 12-session 4K/1 serving trials averaged 1,299.16 vs 1,283.66
active PP t/s (+1.21%), with overlapping ranges. Four single-request
trials averaged 1,379.75 vs 1,382.56 t/s (−0.20%), with no repeatable
gain in either order. All 100 requests completed without errors.
Removed without promotion. Logs and diff are under
`ds4-pp-q8-wide-prefix.edEBXO`.

**Prefill Q/K/V projection overlap (0026.15, promoted opt-in).**
`DS4_M5_PP_QKV_OVERLAP=1` concurrently encodes three resident Q8
projections for prompt chunks of at least 512 rows on M5. Each uses
the normal matmul and writes to its own output; optional weight
unpack stays serial. On M5 Max with real Nano Q8_0/MXFP4, logits
were byte-identical at 4,001 tokens, after a 512-token continuation,
and on the next decode step. The 4,001-token trace recorded 40
concurrent Q8 passes with at least three dispatches each.

| 12-session 4K/1 | Control A | Variant A | Variant B | Control B | Mean change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Active PP (t/s) | 1,333.28 | 1,363.49 | 1,374.60 | 1,300.94 | +3.94% |
| TTFT (ms) | 35,983.90 | 35,186.98 | 34,901.99 | 36,879.50 | −3.81% |

Both variants beat both controls on both metrics with packed exact
prefill. All 48 requests succeeded with 12 resident-slot queue
entries per trial. The setting remains explicit until tested on
broader mixed and long-context workloads. Logs are under
`ds4-pp-qkv-overlap.cBjGAL`.

**QKV overlap integrated serving check (opt-in retained, launcher
unchanged).** Under the adaptive serving profile at 8K/512 (native
prefill, adaptive MTP, history lookup), four 12-session trials
averaged 218.74 vs 221.12 active TG t/s (−1.08%), 1,312.86 vs
1,325.94 active PP t/s (−0.99%), and 72,849.97 vs 72,164.70 ms TTFT
(+0.95%). The packed 4K/1 win does not transfer, matching the wide
DSA selector's profile sensitivity. `DS4_M5_PP_QKV_OVERLAP=1` stays
opt-in. Logs are under `ds4-pp-qkv-integrated.uPyajh`.

**Expert MXFP4 128-route token tile.** Extended the direct writeback
expert kernel to 128-route tiles using the full 32 KB of M5
threadgroup memory (device limit confirmed at 32,768 B), halving
each expert's per-token-tile weight re-reads. Nano logits matched
exactly at 4,001 and 4,513 tokens and on the next decode step, with
168 `widths128` dispatches in the trace. The same-trace kernel time
was 1,669.83 ms (9.94 ms average) vs 1,493.78 ms (8.89 ms) for the
64-route kernel, and four 12-session 4K/1 serving trials averaged
1,241.71 vs 1,366.25 active PP t/s (−9.12%) with TTFT 38,649.34 vs
35,115.44 ms (+10.06%). The occupancy cost of a 32 KB
threadgroup-memory tile outweighs the reduced weight traffic;
M5 sustains more 16 KB tiles per core. Removed without promotion.
Logs and diff are under `ds4-pp-expert-tile128.mj5E04`.

**Wide decode route-pair tile (8 rows per simdgroup).** The pair-grid
expert kernel for resident decode launches one 128-thread threadgroup
per route; the wide variant covers 8 rows per simdgroup (32 per
threadgroup), cutting the launch count 4x. The 12-session 8K decode
parity was exact for all five steps including 24 rejected drafts, but
the same-trace kernel time was 0.300 vs 0.260 ms average per
dispatch (+15%) and four 2K/1024 serving trials averaged 235.37 vs
237.44 active TG t/s (−0.87%), with PP unchanged (−0.09%). The pass
is work-bound, not launch-bound, so the larger tile loses. Removed
without promotion. Logs and diff are under
`ds4-tg-route-wide.fEHIw7`.

**32-row prefill expert tile.** Split the direct writeback expert
kernel's 64 weight rows into two 32-row threadgroups (128 threads,
8 KB scratch) to test reducing per-tile weight traffic. Nano logits
matched exactly at 4,001 and 4,513 tokens and on the next decode step,
with 168 `direct32_widths` dispatches in the trace. The same-trace
kernel time was 10.738 vs 8.890 ms average per dispatch (+20.8%), and
four 12-session 4K/1 serving trials averaged 1,275.57 vs 1,352.92
active PP t/s (−5.72%) with TTFT 37,611.80 vs 35,463.83 ms (+6.06%).
The loss exposes the real bottleneck: splitting the weight rows keeps
total *weight* reads identical (rows×cols per route tile) but doubles
the *activation* device re-reads, because every weight-row
threadgroup re-reads the full 64-route activation tile. Activation
traffic scales as rows×n×cols/R and is already minimized at the
maximum R=64 that fits the 16 KB occupancy budget, so the expert pass
is at its tiling optimum and weight-staging cannot help either.
Removed without promotion. Logs and diff are under
`ds4-pp-expert-direct32.pNtCAL`.

**Wide residual read/RMSNorm prefill.** An opt-in reused the
1024-thread decode kernel for prefill rows, preserving the 256-thread
sum order while using 25 KiB of threadgroup scratch. The isolated
three-row test was byte-exact. On M5 Max with real Nano Q8_0/MXFP4,
all logits matched at 4,001 and 4,513 tokens and after the same
greedy decode token. The trace confirmed 300 wide prefill dispatches.

| 17K/1, one session | Control A | Variant A | Variant B | Control B | Mean change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Active PP (t/s) | 1,378.63 | 1,362.03 | 1,350.38 | 1,349.10 | −0.56% |
| TTFT (ms) | 12,331.10 | 12,481.40 | 12,589.05 | 12,600.98 | +0.56% |

All four requests completed with 17,259 rendered prompt tokens and
one output token, zero errors, and one slot queue entry per trial.
The paired PP results changed sign. Removed without promotion.
Logs and diff are under `ds4-pp-wr-wide.KcMLDf`.

**128-weight-row MXFP4 prefill tile (16 SIMDgroups).** Doubled the
weight rows per threadgroup while retaining the 64-route tile cap.
Register scatter kept scratch at 8 KiB and halved activation loads
across the grid. On M5 Max with real Nano Q8_0/MXFP4, logits were
byte-identical at 4,001 and 4,513 tokens and after the same greedy
decode token. The trace saw 168 expert dispatches per path, averaging
9.771 ms for 128 rows versus 9.038 ms for 64 rows (+8.11%).

| 12-session 4K/1 | Control A | Variant A | Variant B | Control B | Mean change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Active PP (t/s) | 1,315.64 | 1,323.30 | 1,257.30 | 1,251.71 | +0.52% |
| TTFT (ms) | 36,466.69 | 36,255.21 | 38,159.29 | 38,330.25 | −0.51% |

All 48 requests emitted one token with zero errors and 12 slot queue
entries per trial. Both paired gains were below 0.6%, against
approximately 5% drift between trial pairs and a slower traced expert
pass. Removed without promotion. Logs and diff are under
`ds4-pp-expert-128-rows.OOnLX3`.

## 27 December 2026 — trellis expert staging fix folded into owning component

The 3386db40 rebase exposed a NaN regression in the `m5_f32_trellis` parity
case (resident and SSD Metal). Bisect pinned first-bad to
`29801f23` "Accelerate Mistral Metal prefill kernels" (component
`0033-pr1435-mistral-prefill-kernels.patch`, step 0000). The new 64-row expert
kernel `m5_expert_tile_r` staged weights with an unguarded `qwen4_mm_stage8`
call that cannot decode TQ2 (type 128) / TQ2_5 (type 129) calibrated 2-bit
blocks (marker: block scale d < 0). The fix replaces the call with the
trellis-aware `m5_stage8` under `#ifdef DS4_TRELLIS_H`, mirroring the legacy
`m5_expert_tile` kernel's pattern. Folded into the owning component per the
rebase checklist (step 4). 21 patches regenerated, 78 retained. No speed,
large-inference, CUDA, or distributed claims.

## 27 December 2026 — DeepSeek V4 Flash ds4f-q2 edge vs upstream performance

Measured on Apple M5 Max, 128 GiB, macOS 26.7.3 arm64, Metal backend.
Model: DeepSeek-V4-Flash-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8-chat-v2-imatrix-0731.gguf (86.7 GB), ID deepseek-chat, think disabled.
Tree SHAs: edge `8051e8f8db79a352535b20b4121e5e4caf536b63`, upstream `3386db4074203644fe089be721aa20a4c8069b7a`.

Protocol: port 8100, ctx 4096 (no c4 fallback triggered), 1024 prompt tokens / 256 max tokens,
8 threads, batched-session 4, warm-weights, MTP off, A/B+B/A order.
Requests: c1=4, c4=16. Driver: `serve_concurrency_bench.py`.

| Cell | Tree | Ctx | Done/Fail | TTFT p50/p90 (ms) | ITL p50/p90 (ms) | TPOT p50/p90 (ms) | E2E p50/p90 (ms) | Out tok/s |
|---|---|---|---|---|---|---|---|---:|
| edge-c1-ab | edge | 4096 | 4/0 | 2030.7 / 2074.4 | 22.3 / 22.7 | 22.3 / 22.5 | 7768.6 / 7771.8 | 33.37 |
| upstream-c1-ab | upstream | 4096 | 4/0 | 1945.9 / 2062.5 | 22.1 / 23.3 | 22.2 / 23.2 | 7601.6 / 7979.0 | 33.40 |
| upstream-c1-ba | upstream | 4096 | 4/0 | 2409.7 / 2522.8 | 25.8 / 27.1 | 25.8 / 25.8 | 8976.7 / 9083.0 | 28.55 |
| edge-c1-ba | edge | 4096 | 4/0 | 2164.3 / 2183.9 | 22.8 / 25.5 | 23.4 / 24.5 | 8150.2 / 8345.3 | 31.62 |
| edge-c4-ab | edge | 4096 | 16/0 | 5752.3 / 12330.6 | 102.7 / 106.9 | 131.8 / 140.2 | 40761.2 / 44293.8 | 25.69 |
| upstream-c4-ab | upstream | 4096 | 16/0 | 9202.4 / 12775.0 | 101.1 / 104.9 | 130.4 / 137.0 | 42591.9 / 43705.5 | 25.10 |
| upstream-c4-ba | upstream | 4096 | 16/0 | 9649.0 / 12146.5 | 96.7 / 102.1 | 120.7 / 125.8 | 41060.8 / 42022.7 | 25.94 |
| edge-c4-ba | edge | 4096 | 16/0 | 6565.7 / 11560.7 | 95.3 / 101.2 | 122.8 / 129.9 | 38487.5 / 40408.3 | 27.49 |

All 8 cells passed. No c4 ctx fallback triggered. No reruns needed.
Log paths: `$BASE/logs/ds4f/<cell>-{server,driver}.log` where `$BASE` is the
harness directory under `/private/var/folders/.../edge-main-perf/`.

## 27 December 2026 — GLM 5.3 Flash glm53-q2 edge vs upstream performance

Measured on Apple M5 Max, 128 GiB, macOS 26.7.3 arm64, Metal backend.
Model: GLM-5.3-Flash-Q2.gguf (96 GB), ID glm-5.3-flash.
Tree SHAs: edge `8051e8f8db79a352535b20b4121e5e4caf536b63`, upstream `3386db4074203644fe089be721aa20a4c8069b7a`.

Protocol: port 8100, ctx 4096 (no c4 fallback triggered), 1024 prompt tokens / 256 max tokens,
8 threads, batched-session 4, warm-weights, MTP off, A/B+B/A order.
Requests: c1=4, c4=16. Driver: `serve_concurrency_bench.py`.

| Cell | Tree | Ctx | Done/Fail | TTFT p50/p90 (ms) | ITL p50/p90 (ms) | TPOT p50/p90 (ms) | E2E p50/p90 (ms) | Out tok/s |
|---|---|---|---|---|---|---|---|---:|
| edge-c1-ab | edge | 4096 | 4/0 | 2664.6 / 2811.4 | 29.7 / 31.4 | 29.9 / 31.1 | 10186.5 / 10739.5 | 25.04 |
| upstream-c1-ab | upstream | 4096 | 4/0 | 2498.7 / 2577.3 | 28.9 / 29.2 | 28.9 / 29.0 | 9880.5 / 9962.8 | 26.04 |
| upstream-c1-ba | upstream | 4096 | 4/0 | 2815.3 / 2894.9 | 28.9 / 29.9 | 29.2 / 29.3 | 10278.9 / 10339.0 | 25.02 |
| edge-c1-ba | edge | 4096 | 4/0 | 2472.1 / 2474.0 | 29.0 / 29.6 | 29.2 / 29.2 | 9899.5 / 9913.0 | 26.08 |
| edge-c4-ab | edge | 4096 | 16/0 | 2977.1 / 9638.0 | 71.0 / 73.3 | 96.5 / 97.6 | 27632.0 / 31515.3 | 37.07 |
| upstream-c4-ab | upstream | 4096 | 16/0 | 3383.3 / 10284.5 | 71.5 / 73.5 | 98.2 / 100.8 | 28464.0 / 33020.2 | 35.92 |
| upstream-c4-ba | upstream | 4096 | 16/0 | 5287.4 / 10244.9 | 71.8 / 73.6 | 89.6 / 99.5 | 28076.3 / 32923.4 | 36.17 |
| edge-c4-ba | edge | 4096 | 16/0 | 4680.1 / 9774.2 | 71.9 / 74.1 | 90.0 / 98.7 | 27823.5 / 31887.1 | 36.94 |

All 8 cells passed. No c4 ctx fallback triggered. No reruns needed.
Log paths: `$BASE/logs/glm53/<cell>-{server,driver}.log` where `$BASE` is the
harness directory under `/private/var/folders/.../edge-main-perf/`.

## 1 January 2027 — refresh verification

- Apple M5 Max, 128 GiB, arm64 Metal. Trial `build.py --base origin/main` reported 14 moved PR heads before replay. The repinned `maintain.py --offline` rebuilt all 102 steps and verified every intermediate tree, all 48 Mistral review trees, all 73 PR refs, and the complete source history; server and Qwen memory tests passed.
- Clean `make -j4`, clean model-free `tests/ci_gate.sh`, and `make cpu` passed. The clean CI run included 92/92 GPU argument CLI cases, 114/114 placement checks and sampler parity. Final source changes after the measured run consist of the Mistral vision cache domain v2 and its regression test; the final incremental full build, session state and image decode tests passed. A second clean CI gate and Metal vision regression on the final independent recipe rebuild also passed.
- `make test-mistral5-vision-metal` passed all 11 shapes, including 2048/2049 rows with 16 heads. Largest absolute error 1.03e-06.
- Mistral synthetic parity passed 9 Metal/CPU, four grouped expert, two live generation and four SSD streaming fixtures. SSD streaming initially had a harness error because fixture directories were separate; rerun using a shared directory passed all four. SSD read-ahead and paired prefill, progressive F16/F32 KV growth and restore at 8193 rows, server snapshot roundtrip (18 snapshots, exact restore), speculative MTP, packed/serial prompt and cancellation parity, vision multimodal fixtures, ignore-EOS and stream tool retry also passed.
- `python3 tests/test_agent_api.py` passed the new upstream remote API fixtures using local mock servers. The upstream agent API header is unchanged, the #1061 shared Metal `dsv41_mma_coord` definition is unique, and the server/agent image trailer bit is disambiguated by the session-title flag while preserving existing disk layouts.
- Original Edge checkout, its previously modified performance records and ignored model files are verified against the saved inventory. CUDA, Linux runtime, distributed model inference, and real-model DeepSeek numerical regression were not run. The delivery branch requires the unavailable-check approval specified by `tp-patches/AGENTS.md`.

Logs: `/private/tmp/ds4-tp-refresh.rhhPOM/maintain.log`, `maintain-final.log`, `ci.log`, `cpu-build.log`,
`metal-final.log`, `ci-final.log`, `parity.log`, `parity-ssd-rerun.log`, `agent-api.log`,
`final-incremental.log` in the same directory.

## 1 January 2027 — concurrent Mistral Nano scheduling diagnostic

Measured the promoted Edge source `d204182d` on Apple M5 Max 128 GiB,
resident Nano Q8_0/MXFP4, Metal. The engine-level harness used 1024-token
context prompts and 128 measured greedy decode steps, no MTP. Output during
continuous decode without HTTP or overlapping prefill follows the batch width.

| Sessions | Aggregate TG tok/s | Per-session TG tok/s | Initial PP tok/s |
| ---: | ---: | ---: | ---: |
| 1 | 68.33 | 68.33 | 1454.93 |
| 2 | 120.23 | 60.12 | 1478.82 |
| 4 | 174.01 | 43.50 | 1487.04 |
| 8 | 231.92 | 28.99 | 1452.51 |
| 12 | 225.78 | 18.81 | 1409.64 |

The serving comparison used four resident sessions and four concurrent
requests, 16 requests per cell, 1024 input / 256 output tokens, ctx 4096,
prefill chunk 4096, TG4/PP4, MTP off, greedy no-think with EOS ignored,
eight threads, warm weights, new disk caches and client seed 42. One cell
per setting. The polite setting uses `DS4_SCHEDULER=polite`,
`DS4_ACTIVE_DECODE_PREFILL_QUANTUM=4096` and `DS4_PREFILL_DECODE_GRACE_MS=0`.
PP rates below are per-request wall-clock prompt rates from the server log.
TG final is the median of each request's final decode-wall average.

| Scheduler | Done | PP median (min–max) tok/s | TG final median tok/s | Aggregate output tok/s | TTFT p50 ms | TPOT p50 ms | ITL p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| default128 | 16/16 | 605.4 (334.5–1313.3) | 27.1 | 84.90 | 2220.5 | 37.22 | 195.2 |
| mixed1024 | 16/16 | 987.6 (498.5–1146.1) | 29.7 | 96.14 | 2038.2 | 33.58 | 71.9 |
| mixed4096 | 16/16 | 1109.7 (504.3–1264.1) | 28.5 | 97.04 | 1850.8 | 36.38 | 38.0 |
| polite4096 | 16/16 | 1125.3 (561.5–1386.4) | 29.6 | 98.49 | 2810.6 | 30.31 | 28.5 |

`--mixed-prefill-quantum 1024` improves median PP by 63.1% and aggregate
output by 13.2% relative to the 128-token default in this short mixed workload.
The 4096-token default-scheduler variant further improves PP, while polite
4096 achieves the highest aggregate output here at a higher median TTFT.
These are one run per variant; long-context and workload-dependent effects
remain unmeasured. The server defaults are unchanged by the dashboard fix.
At eight and twelve fully decoding sessions the measured per-stream rate
falls as aggregate inference approaches its observed saturation.

### Engine-wide dashboard correctness

Step 0026.19 distributes measured PP chunk progress across its observed elapsed
interval in the trailing server window, reports idle PP/TG as zero, clears
stale per-slot rates and removes the combined Total throughput line. This
prevents a chunk that finishes with a large token count from appearing as
one second of throughput. In a real Nano request with 1988 prompt tokens,
the backend reported 1428.42 PP tok/s over 1.392 seconds, and the sampled
max dashboard PP Now was 1391 tok/s. Nineteen generating samples cleared
PP Now, and idle server PP and TG both returned to zero. The model-free
server suite and JavaScript syntax and stale-zero rendering checks passed.
The independent `maintain.py --offline` run reproduced all 103 steps and
verified source history, PR pins, server tests and Qwen memory tests.

Raw engine CSV, serving JSON and dashboard samples are in
[concurrency diagnostic results](validation-20270101/concurrency-diagnostic/).
Full logs are retained at `/private/tmp/ds4-concurrency-20270101.KwQBD4`.

### Twelve-request steady decode ceiling — 1 January 2027

Apple M5 Max 128 GiB, resident Nano Q8_0/MXFP4 (all 29 routed up and
down projections are MXFP4), 4,096-token configured context, approximately
1,024 prompt tokens per request, 512 generated tokens, 12 simultaneous
requests. The server samples count actual emitted tokens between samples
with all 12 slots generating and PP Now equal to zero. Polite scheduling,
4,096 active decode prefill quantum, PP concurrency four, zero grace,
native batch decode enabled. The ordinary EOS workload requests a long
Italian continuation; all 12 streams generated 512 tokens in each run.

| TG concurrency limit | MTP | Aggregate TG tok/s | Mean per slot tok/s | Full-width median target ms |
| ---: | --- | ---: | ---: | ---: |
| 4 | Bypassed by ignore-EOS | 152.63 | 12.72 | 25.60 |
| 8 | Bypassed by ignore-EOS | 208.65 | 17.39 | 37.61 |
| 12 | Bypassed by ignore-EOS | 215.89 | 17.99 | 53.95 |
| 12 | Disabled, ignore-EOS | 216.22 | 18.02 | 53.92 |
| 4 | Adaptive, normal EOS | 157.65 | 13.14 | 24.67 |
| 12 | Disabled, normal EOS | 217.29 | 18.11 | 54.83 |
| 12 | Adaptive, normal EOS | 220.19 | 18.35 | 53.49 |
| 12 | Adaptive, three retained decode switches enabled | 231.78 | 19.32 | 51.06 |

The default server TG concurrency limit is four. The documented 12-session
launcher sets `DS4_CONCURRENT_TG=12`, which improves 12-request throughput.
There is no fixed per-slot token/s rate limiter in the native decode path.
At full width the target forward takes roughly 54 ms per batch; sampling
takes 0.18–0.19 ms. Adaptive MTP prefers plain decode at width 12 (223.1
plain versus 194.6 speculative tok/s in its final baseline policy estimate).
Existing decoder throughput is consistent with the historical clean12
per-user rate of about 18.55 tok/s, although the workloads differ.

Real-model ABBA engine checks at 512 prompt tokens, 48 steps per block,
two blocks per variant and 12 sessions measured 227.3→202.7 tok/s when
disabling MXFP4 route pairing and 226.8→205.0 when disabling grouped MoE.
Keep both active. A single matched ordinary-EOS server run with
`DS4_M5_BATCH_GDP_GATE_OVERLAP=1`, `DS4_M5_MIXER_SMALL_OVERLAP=1` and
`DS4_M5_GDP_SESSION_BATCH=1` improved aggregate TG 220.19→231.78 (+5.3%)
and per-slot TG 18.35→19.32. These switches were previously retained as
opt-in optimizations; this single short-context comparison does not justify
changing the default policy. No test used the user's exact prompt lengths
or sampled generation settings.

Correctness: inspection uncovered a separate rebase interaction for Nano
MXFP4-up/Q2_K-down models. Route-pair up returns before producing the short
expert jobs consumed by Q2_K down. Step 0026.20 builds current descriptors
for each short projection. The focused 12-row/512-expert Q2_K regression
with 16 live synthetic weight experts failed on the original dispatch and
passed with exact expected output, including changed routing on a second
pass. The tested actual model has MXFP4 down and does not enter this Q2_K
branch. Its 12-stream, four-step real-model greedy comparison agreed with
sequential decoding (worst absolute logit difference 0.7673, no token
divergence in those steps). The GPU session suite initially failed at the
preexisting synthetic greedy score fixture on both dispatches because its
logit row capacity was unset; initializing the capacity to two restored
the full suite. Mistral vision Metal and all three Metal SSD expert
variants passed. CUDA and distributed code are outside the changed Metal
short-projection path.

The independent offline maintenance replay matched all 104 source tree
pins and the labeled Edge history above `18495dccf94a`. The model-free
server and Qwen memory suites and full build in the fresh replay checkout
passed. The root server was rebuilt before the tuned live run, in which
all 12 requests finished successfully.

Raw summary JSON and engine CSV are in
[concurrency diagnostic results](validation-20270101/concurrency-diagnostic/).
Full logs and benchmark scripts are retained at
`/private/tmp/ds4-ceiling-20270101.hNT4vk`.

### Engine-wide per-slot PP current-rate visibility

Step 0026.21 fixes the one-second expiry introduced by 0026.19. A short
prefill may finish before the first browser poll and a longer chunk can
take several seconds between reports. The live slot table now retains the
latest measured progress interval for the active request, including the
last interval during generation. The phase and tooltip identify the last
measurement. The per-slot average uses total uncached prompt tokens and
elapsed time at the latest measured progress boundary or final completion.
The aggregate trailing-one-second rate still represents the rolling server
window and reaches zero during idle time. Idle and fully cached slots show
no PP rate. Model-free server regressions cover a single-chunk completion,
long gaps between callbacks, distinct instantaneous and average rates,
generation, completed slots and fully cached prompts. The server build,
server suite and embedded JavaScript syntax check passed.
Independent offline maintenance reproduced all 105 pinned source trees
and Edge history; the model-free server and Qwen memory suites passed.

Follow-up, 1 January 2027: prolonged concurrent prefill exposed a remaining
aggregate PP Now sampling defect. The live measurements and remediation
criteria are recorded in [the open dashboard bug report](BUG_REPORT_DASHBOARD_PP_NOW.md).

### Engine-wide strict prefill concurrency — 1 January 2027

The running Nano server configured `DS4_CONCURRENT_PP=1`, yet 12 unfinished
prompts rotated through 2,048-token turns. Measured aggregate progress over a
60-second window was 1,365.3 tok/s, about 114 tok/s per request. The previous
archived Edge had the same rotation code. `0010-add-server-scheduler.patch`
originally held admissions until generation or request exit;
`0015-rotate-prefill-turns.patch` removed the admission check and its direct
regression. It also changed the documented meaning of the cap.

Restore the original lifetime gate in 0015, honor it when grouping turns in
0016 and waiting in 0017, and ensure native Mistral selection in 0026.01
reserves only available seats, including when an admitted member is between
turns. `DS4_PP_CHUNK_STEPS` now rotates within the admitted cohort; its value
does not open a seat in a full cohort. The normal release at generation entry,
cancellation or job exit remains the boundary. The queued phase is visible
in the dashboard via the existing 0026.21 patch, distinct from an admitted
prefill. The 0026.08 test that changes the cap now releases the other seats
first.

The original 85 commits following 0014 were replayed with their original
subjects and author metadata. All affected hashes and source tree pins were
rerolled in the existing 105-step recipe. The model-free server suite passed
in the isolated source checkout, including the restored one-prompt tests in
all three scheduler modes, capped four-prompt rotation, native batch selection
with an occupied but temporarily unready seat, and queued dashboard phase.
No model inference or live server restart was performed for this correction.
The separate aggregate dashboard PP Now sampling bug remains documented above.
Independent `maintain.py --offline` reproduced all 105 steps and matched
Edge source history above the pinned `18495dccf94a` base. The server and Qwen
memory suites passed, as did a full build from the fresh replay checkout and
the embedded dashboard JavaScript syntax check. The pre-correction chain and
recipe are retained at local tag `edge/archive-20270101-pp-admission`.
