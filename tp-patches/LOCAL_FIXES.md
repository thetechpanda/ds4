# Retained local bug fixes

The listed fixes remain in the verified Edge source tree. The recipe step is
where their retained net adaptation is attributed. Related changes can overlap
other patches; the final replay tree remains the audited source of truth.

| Original commit | Fix | Recipe step |
| --- | --- | --- |
| `4c8757e8a664` | fix: tool recovery on incomplete call, more logs | `0001.30-recover-incomplete-tool-call.patch` |
| `9e6ee4eff83e` | server: rewind stop-boundary draft tokens instead of leaking them | `0001.03-pr1000-stop-boundary-rewind.patch` |
| `db930259e9d7` | server: serve a text-only continuation after a terminal rewind | `0001.03-pr1000-stop-boundary-rewind.patch` |
| `cf6fb026813d` | Harden DSpark rewind fast path against stale handles | `0001.41-pr1003-dspark-rewind.patch` |
| `cdecef751ce1` | tests: fix eviction victim accounting in the live-state probe | `0001.44-pr765-eviction-regression.patch` |
| `2f02e84ee615` | Fix batched prefill decode starvation | `0001.05-pr601-batched-prefill-scheduling.patch` |
| `13c30abf1de3` | Keep chat marker strings in message content out of the special-token path | `0001.02-pr1284-literal-chat-markers.patch` |
| `a2e700323938` | Fix PNG decode variants and multimodal tool cache reuse | `0001.31-png-and-multimodal-cache.patch` |
| `ec3010b85af8` | server: recover text prefixes after history rewrites | `0001.32-recover-text-prefixes.patch` |
| `62efcd9fdfcf` | server: unterminated tool call defers to parse-failure recovery | `0001.45-pr1163-tool-parse-recovery.patch` |
| `4a07ccab61d1` | Replace invalid UTF-8 with U+FFFD in server JSON output | `0001.33-replace-invalid-utf8.patch` |
| `0c2c47cdd28d` | Avoid nearest_int overflow after a collapsed weighted quant fit | `0001.34-fix-quant-fit-overflow.patch` |
| `06f5de7bed84` | Preserve bounded cold cache prefixes for long API prompts | `0001.35-preserve-bounded-cold-cache-prefix.patch` |
| `7c2b1a3d0fb6` | agent: stop a turn after repeated invalid tool calls | `0001.36-stop-repeated-invalid-tool-calls.patch` |
| `498b4facb315` | Fix Qwen tool-turn disk keys for reasoning-echo histories | `0001.50-pr1212-qwen-tool-turn-keys.patch` |
| `1c248fd234a4` | server: let the memory-text tier survive images (fixes #1214) | `0001.46-pr1221-image-memory-text-tier.patch` |
| `fff9c632ef63` | Keep the disk KV checkpoint the next request loads when storing an evict snapshot | `0001.19-pr1170-protect-disk-checkpoint.patch` |
| `7db0ad8e312e` | Drop the evict-snapshot grace period and tighten protection tests | `0001.19-pr1170-protect-disk-checkpoint.patch` |
| `685d231d2e09` | server: preserve Qwen Responses final-answer cache reuse | `0001.14-pr1206-responses-final-cache.patch` |
| `1cfd53075d57` | fix(qwen4): keep CUDA builds linking with the deferred HC write | `0001.20-pr1150-deferred-hc-write.patch` |
| `dfdffb63cb25` | Fix post-rebase test integration | 0001.50-pr1212-qwen-tool-turn-keys.patch and 0001-rebase-on-main.patch (adapted tests) |
| `8769aab3e770` | Keep MTP boundary before prefetched Qwen input staging | upstream f2e60304a |
| `669977dd9f05` | Link Qwen memory test with Darwin image frameworks | `0001.37-link-qwen-memory-darwin.patch` |
| `68bf2b2eed34` | kv cache: load the longer of the prompt-text and rendered-token disk hits | `0001.10-pr1059-rendered-token-disk-lookup.patch` |
| `4f75c543f017` | Restore queued V4.1 decode paths after the main rebase | 0001.38-pr1041-queued-v41-decode.patch and 0026-restore-upstream-v41-candidate-scoring.patch |
| `3fb1075bac4f` | Restore merged Metal shader helpers and rotated attention variant | `0007-repair-merged-metal-shaders.patch` |
| `837cef5809f0` | Route Mistral 5 Metal decode to its own session graph | `0027-route-mistral-through-its-session-graph.patch` |
| `e1bce80626de` | Enable sampled Mistral 5 MTP in batched server mode with per-request RNG | `0028-mistral-mtp-in-batched-session-mode.patch` |
| `6f314b735d09` | Batch resident Mistral 5 Metal decode and MTP target verification across sessions | `0029-native-mistral-metal-decode-and-mtp-batch.patch` |
| `4c7f20284866` | Share resident Mistral Metal MTP vocabulary projection across draft sessions with independent predictor state | `0034-mistral-batched-mtp-head.patch` |
| `dbc4056bf467` | Batch resident Mistral MTP embedding, dense and MoE projections across draft sessions with independent attention caches | `0035-mistral-full-mtp-predictor-batch.patch` |
| `8b15c7bc9f40` | Reuse routed expert weights across resident Mistral target and MTP draft batches using compact grouped expert dispatch | `0036-mistral-small-batch-grouped-experts.patch` |
| `a232e2ddc24a` | Batch the accepted Mistral draft cache updates across resident sessions | `0037-mistral-batched-mtp-cache-advance.patch` |
| `42d077a29cdd` | Batch DSA index key and query projections across Mistral target verification rows | `0038-mistral-batch-dsa-projections.patch` |
| `556a2b1fb4de` | Vectorize vocabulary maximum search on ARM and inline finite-value tests in CPU sampling | `0039-vectorized-vocabulary-sampling.patch` |
| `e71b6787e774` | Correct V4.1 decode Engram buffer binding and streaming command cadence; report the failed layer stage | `0001.38-pr1041-queued-v41-decode.patch` |
| `382c22725821` | Restore host-compatible V4.1 Metal top-k merge and radix kernels after PR #1060 shader replacement | `0001.04-pr1060-radix-topk.patch` |
| `5c51d49d1b50` | Adapt Mistral batch MTP to measured per-width throughput while preserving draft cache on plain cycles | `0040-mistral-adaptive-batch-mtp.patch` |
| `0facfb3204ef` | Reuse MXFP4 decoded expert weights for pairs of routes without padding small route groups to eight rows | `0041-mistral-mxfp4-paired-routes.patch` |
| `ff7b45e73d88` | Use M5 TensorOps Q8 matrix tiles for small Mistral batches when padded activation storage is available | `0042-mistral-padded-q8-tensorops.patch` |
| `bbd7ae777107` | Load MXFP4 expert weights directly into SIMD matrix fragments and use 24- and 48-route tiles during M5 Nano prefill | `0052-mistral-mxfp4-direct-prefill.patch` |
| `72a5e5f1333c` | Retain the already verified Mistral closing EOS instead of replaying the complete recurrent prefix at speculative stop | `0053-mistral-retain-committed-stop-eos.patch` |
| `0a27a26ea7bb` | Accelerate Mistral snapshot conversion with NEON and direct shared Metal spans | `0055-mistral-neon-snapshot-conversion.patch` |
| `35c8407d136e` | Allocate full threadgroup staging for non-packed routed MPP kernels | `0057-metal-mpp-threadgroup-scratch.patch` |
| `f2001b8c33ee` | Pack independent short resident Mistral prefill prompts before first decode turn | `0058-mistral-native-initial-burst-prefill.patch` |
| `125e562dcde4` | Overlap independent padded Q8 QKV projections in resident M5 batches | `0064-mistral-batch-qkv-overlap.patch` |
| `79f8cfcafbf1` | Guard 64-row Mistral expert kernel staging with trellis-aware m5_stage8 for TQ2/TQ2_5 calibrated blocks | `0033-pr1435-mistral-prefill-kernels.patch` |
| `9f61e244e73a` | Measure PP progress over elapsed intervals, clear stale live dashboard rates and remove combined throughput | `0026.19-dashboard-interval-rates.patch` |
| `0b5c06b43aaa` | Build current route-job descriptors for each Nano short expert projection, including Q2_K down after MXFP4 route-pair up | `0026.20-mistral-short-expert-jobs.patch` |
| `fbab9c7ea659` | Keep the latest measured per-slot PP rate visible and compute averages at measured progress boundaries | `0026.21-dashboard-prefill-current-rate.patch` |
| `81bf05336095` | Retain strict lifetime prefill admission across scheduler turns and native Mistral batches | `0015-rotate-prefill-turns.patch`, `0016-prefill-chunk-defaults.patch`, `0026.01-edge-integration.patch` |
| `822ce826` | Validate rendered-token disk candidates before counting hits and continue to alternative raw or rendered checkpoints | `0026.22-pr1281-deeper-disk-cache.patch` |
