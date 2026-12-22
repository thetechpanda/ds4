# Mistral source review · 22 December 2026

Base `dd23541a` · candidate `66eef824` · 46 commits · 18 files.
The 28 linked PRs were open. Source revisions identify adaptations, not
claims that every upstream change was included. #1457 has advanced to
`64154f09c85f`. Its newer allocation fallback is outside this candidate.
The local series keeps per-commit history and one aggregate distribution patch.

## Review findings

- Standalone sampling can stop before feeding EOS back. The candidate now
  commits it before exposing a Mistral thinking key, preserves an already
  verified draft, and clears the key on failure. Check cancellation, client
  stops, full contexts, retries and both scalar and speculative EOS paths.
- The image disk migration scenario depended on Edge and contained a local
  model path. It stays with Edge. The standalone branch retains session
  fingerprint and changed-image coverage. The Metal prefill API is exercised
  by the parity runner. Automatic burst scheduling belongs to Edge.
- A fresh Mistral parity build now includes the server executable. The server
  runner otherwise skips cases when the executable is absent.
- ARM vocabulary sampling, direct KV file writes (#1471), routed MPP
  scratch and the shared GLM BF16 change are separate Edge steps.
  Mistral vision alone requests F32 activation tiles. Review the shared
  dispatch wrapper and confirm the GLM path still selects its original
  pipeline and threadgroup size. Check CUDA and ROCm independently.
- Keep the opt-in token trace for literal-control diagnosis. It can contain
  generated text. Do not publish request traces or private prompts.
- The scoped history omits the image disk migration script entirely.
  Its original local model path remains confined to the Edge recipe.
- Static review covered the aggregate diff, commit order, per-commit tree
  identity, whitespace, added call sites and historical source pins. Individual
  compilation, kernel parity and performance remain unverified. A clean patch
  application cannot establish executable correctness.

## Commit map

| Commit | Change | Adapted revision | PR author |
|---|---|---|---|
| `d0813ad9e` | Route Mistral sessions through their own Metal graph | — | Local |
| `d13b00172` | Enable sampled Mistral MTP in batched server mode | — | Local |
| `8457da0d3` | Batch Mistral Metal decode and speculative verification | — | Local |
| `52c8e69ce` | Reduce Mistral Metal decode work | #1438 `45e10d63c4` | [mvid](https://github.com/antirez/ds4/pull/1438) |
| `a78677280` | Accelerate Mistral long-context DSA | #1444 `e43a903f5e` | [mvid](https://github.com/antirez/ds4/pull/1444) |
| `23ae9e680` | Share Mistral split attention KV reads | #1453 `78b9adf023` | [mvid](https://github.com/antirez/ds4/pull/1453) |
| `ce204f521` | Accelerate Mistral Metal prefill kernels | #1435 `ad22d167b2` | [MineraleYT](https://github.com/antirez/ds4/pull/1435) |
| `a9bdb6afa` | Share the Mistral MTP vocabulary projection across sessions | — | Local |
| `97d0b0234` | Batch Mistral draft predictor projections | — | Local |
| `b0147d2c7` | Group routed Mistral experts across small batches | — | Local |
| `8b5ec5512` | Advance accepted Mistral draft caches in batches | — | Local |
| `ac4571640` | Batch Mistral DSA index projections | — | Local |
| `c1dd13d56` | Adapt Mistral speculation to measured batch throughput | — | Local |
| `cac0c119d` | Reuse MXFP4 expert weights across paired routes | — | Local |
| `27902937a` | Pad small Mistral Q8 batches for M5 TensorOps | — | Local |
| `1c987d5e8` | Skip zero Mistral expert rows on Metal | #1454 `3cbfcf0b81` | [mvid](https://github.com/antirez/ds4/pull/1454) |
| `ad805dc51` | Pair Mistral 5 value and index key projections | #1468 `143256846b` | [mvid](https://github.com/antirez/ds4/pull/1468) |
| `af8dc0f93` | Reuse inactive Mistral convolution storage for Metal DSA | #1466 `d45a66a047` | [mvid](https://github.com/antirez/ds4/pull/1466) |
| `701e53fe4` | Overlap Mistral SSD router and independent Metal decode sections | #1426 `a5a14917f3` | [MineraleYT](https://github.com/antirez/ds4/pull/1426) |
| `a250b4f62` | Overlap Mistral shared and routed experts | #1447 `d50eae0dc6` | [mvid](https://github.com/antirez/ds4/pull/1447) |
| `56146f219` | Retain streamed Mistral experts across prefill chunk pairs | #1457 `96566febaa` (partial) | [mvid](https://github.com/antirez/ds4/pull/1457) |
| `fc4e18949` | Store Mistral Metal attention caches in F16 | #1443 `573c36fcd7` | [mvid](https://github.com/antirez/ds4/pull/1443) |
| `dfe501146` | Use typed F16 quad Mistral attention kernel | #1475 `2beadec21d` | [cropduster](https://github.com/antirez/ds4/pull/1475) |
| `4d749d2dd` | Grow Mistral 5 Metal KV buffers on demand | #1465 `8d096bde18` (partial) | [GiorgioOppo](https://github.com/antirez/ds4/pull/1465) |
| `2f236d04b` | Load MXFP4 expert weights directly into SIMD matrix fragments | — | Local |
| `b9c3a4e2a` | Keep verified Mistral EOS tokens at speculative stops | — | Local |
| `bffbdfa05` | Match Mistral quality split attention with one-row scratch | #1470 `c09f8d26d2` | [mvid](https://github.com/antirez/ds4/pull/1470) |
| `0a7abc914` | Convert Mistral snapshots with NEON | — | Local |
| `13fb12f3a` | Batch short resident Mistral prompts before decode | — | Local |
| `bb42daa4f` | Project Mistral vision embeddings on Metal | #1430 `8c9ce845e2` | [mvid](https://github.com/antirez/ds4/pull/1430) |
| `96f28c303` | Share Mistral vision attention reads across four queries | #1464 `b92663016f` | [mvid](https://github.com/antirez/ds4/pull/1464) |
| `5426880fa` | Test Mistral Metal vision attention tails | #1463 `7cd76fb8ff` | [francosax](https://github.com/antirez/ds4/pull/1463) |
| `476667a5b` | Keep Mistral vision activations in F32 on Metal | #1440 `fa09c824eb` (vision only) | [a-ratz](https://github.com/antirez/ds4/pull/1440) |
| `aa597329a` | Materialize committed Mistral MTP logits for readers | #1434 `e3103b296b` | [a-ratz](https://github.com/antirez/ds4/pull/1434) |
| `0032e9178` | Overlap independent padded Q8 QKV projections in resident M5 batches | — | Local |
| `f15c7bff1` | Reuse visible Mistral tool turns with retained EOS | #1477 `661e6c7c13` | [mvid](https://github.com/antirez/ds4/pull/1477) |
| `c3c2f3de4` | Keep Mistral clamped activations and router selection finite | #1439 `751737e51e` | [mvid](https://github.com/antirez/ds4/pull/1439) |
| `5f9a755f7` | Verify Mistral history drafts in greedy Metal sessions | #1456 `50a1764680` | [mvid](https://github.com/antirez/ds4/pull/1456) |
| `e9eae436a` | Preserve scalar Mistral checkpoint frontiers | #1429 `4221456af3` (partial) | [mvid](https://github.com/antirez/ds4/pull/1429) |
| `766164131` | Preserve image-conditioned cache on buffered tool retry | #1446 `f98b224c98` | [a-ratz](https://github.com/antirez/ds4/pull/1446) |
| `b5f9ea4bb` | Match Mistral image grid and area preprocessing | #1452 `688d7c17fd` | [mvid](https://github.com/antirez/ds4/pull/1452) |
| `0546d1e1c` | Close Mistral no-think prompt and retry blocks | #1472 `8ca3aaa70d` | [MarcoPorcellato](https://github.com/antirez/ds4/pull/1472) |
| `c15c86e26` | Recover malformed Mistral tool calls in Chat SSE | #1437 `0b674f4d81` | [a-ratz](https://github.com/antirez/ds4/pull/1437) |
| `3043b0321` | Distinguish sampled atomic Mistral control markers | #1431 `d0ac9dae59` (partial) | [mvid](https://github.com/antirez/ds4/pull/1431) |
| `dfeb3fea6` | Require a committed EOS for visible Mistral checkpoints | — | Local |
| `66eef8244` | Build the server for Mistral parity checks | — | Local |
