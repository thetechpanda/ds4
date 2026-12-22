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

Pending paired runs against `dd23541a`. Report the machine, OS, compiler,
backend, exact model and quantization, commands and raw CSVs. Include
regressions, failed requests and memory limits.

| Workload | Main | Candidate | Change |
|---|---:|---:|---:|
| Incremental prefill by context (tokens/s) | — | — | — |
| Greedy decode by context (tokens/s) | — | — | — |
| Batched decode at 1, 6 and 12 sessions (tokens/s) | — | — | — |
| First token p50 and p95 (ms) | — | — | — |
| MTP acceptance and output throughput | — | — | — |
| Peak memory (GiB) | — | — | — |
| Image encoding (ms/image) | — | — | — |

## Correctness

Pending validation of the final revision. Include exact commands and results
for token and logit comparisons, speculative rollback, session isolation,
checkpoint restart, tool streaming, changed images and shared kernels.
State tolerances and identify failures reproduced on the base.

## Scope

The target is Mistral 5 Nano on Apple Metal. The packed prefill entry point
is available to callers. Server scheduling of simultaneous prompt bursts
is outside this change. The Mistral vision path uses a dedicated F32 tile
specialization for BF16 weights. Other models retain their existing kernel
and scratch size. CUDA declarations and
implementations change together. Report platform coverage explicitly.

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
