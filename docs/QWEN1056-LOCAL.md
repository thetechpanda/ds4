# Local PR #1056 Update

Source: https://github.com/antirez/ds4/pull/1056

This update imports the remaining production changes through PR head
`37f66ba3`, building on the earlier local integration `45201051`.
The incremental source baseline is `0024ca08`, whose Qwen implementation
matches that earlier integration. Research captures and benchmark archives
are excluded. This is an update to #1056, not an integration of #1179.

## Changes and Rationale

- Separate resident and SSD prefill projection policies. Resident inference
  keeps the upstream small-batch FP32 and split-K arithmetic; SSD prefill
  keeps its half/unsplit reference, including internal attention partitions.
  This prevents the SSD policy from changing resident prompt state.
- Pin F16 hyper-connection arithmetic across normal and safe Metal math.
- Add optional cold MTP prompt-cache preparation. The default remains `on`;
  `off` and `auto` can reduce prompt work but may change draft acceptance.
- Use one complete SSD memory budget, preserve admitted static weights,
  and account for optional half-operand scratch.
- Import Q4/MXFP4 staging and row-reuse improvements, K32 prefill tiles,
  scratch-lifetime fixes and broader device tuning, with existing fallbacks.
- Include the PR's shared M5/M6 device helper changes. Local M5-only GLM
  and resident MoE specializations retain their original device guards.

## Local Reconciliation

The existing PLE background prefetch is retained. Its already-staged forward
now explicitly selects the prefill projection phase, while predictor steps
and speculative verification select decode. The old M5-only device helper
is retained alongside the new helper for locally tuned callers.

Both the local GLM KDA Q8 shader and the PR's four-row Qwen shader are kept.
The #1149 tensor-unit attention implementation and #1177 GLM router are
preserved, as are the server, vision, prefix-recovery and GGUF tools.

Regression utilities are adapted to the combined shader: compact-dispatch
checks recognize the K32/K64 template parameter, shader extraction searches
for its end anchor after its start, and arithmetic tests use the runtime's
actual `DS4_METAL_UNRETAINED_COMMAND_BUFFERS` setting.

## Validation

Validated locally on Apple M5 Max with 128 GiB RAM:

- All application targets and the affected regression binaries build.
- Qwen memory, 64-case MTP policy and device-policy tests pass.
- The full Qwen kernel suite and synthetic SSD parity/recovery suite pass.
- Resident/SSD arithmetic passes normal/safe math with retained/unretained
  command buffers and Metal API validation.
- The Q8 GEMV oracle passes 1,024 fixtures with zero bit differences.
- Half/K32 MoE, MXFP4 staging and Q8 scratch-growth tests pass.
- Compact dispatch passes ASan/UBSan, including 29 negative controls.
- GLM attention and the local M5 Q8/Q2 decode-shape checks pass.

Real-model MTP validation was attempted with the existing Qwen Q4 GGUF,
but ds4's process lock refused startup because another ds4 process was
running. That process was left running. Real-model MTP, PLE cancellation
and checkpoint tests, long-context replay, CUDA execution, and performance
comparisons remain pending; synthetic parity does not establish a speedup.
