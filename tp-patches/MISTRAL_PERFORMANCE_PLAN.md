# Mistral Nano performance execution plan

**Target:** Apple M5 Max, 128 GiB, resident NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4, DS4 Metal, adaptive MTP and 12 concurrent sessions. Optimize prompt processing (PP), token generation (TG), long-context latency, and memory at the same model quality.

**Starting Edge:** `548eb532`, 106 recipe steps, upstream base `dd23541a2df7`. The [performance and PR ledger](ACTIVE_PR_AUDIT.md) is the source of measured results, upstream review decisions and evidence. Update the starting reference if Edge advances before testing. Keep this plan's status table and next action current on every completed experiment.

## Execution contract

- Execute every phase in the table. Use implementation and measured tests to establish whether each avenue is worthwhile. A rejected experiment, unavailable PR, or completed first patch does not complete the plan.
- Use independent agents for profiling, kernel work, code review and upstream review in separate worktrees. Keep real GPU benchmarks serialized and integrate centrally. Investigate local correctness and performance bugs as well as upstream PRs.
- Use fresh isolated caches, identical model/quantization, seeds, prompts, output limits, context, sampling, session limits and hardware settings for each control/candidate pair. Log server output with `tee` and save AIPerf output and configuration. Preserve the user's working disk cache. Coordinate use of the server/GPU with existing workloads; return the server to its original operational state after testing.
- Use actual model shapes, resident and progressive KV settings, and the normal server entry point. Synthetic kernel benchmarks are screening and parity evidence. Retain an optimization based on model-backed measurements or a demonstrated correctness fix.
- Run the affected benchmark in both A/B and B/A order, repeating when variance obscures the result. Compare active TG, end-to-end TG, per-user TG, TTFT, active PP, request errors, emitted tokens, MTP acceptance, batch widths and stage timings. For long contexts also record peak and initial memory, KV growth and cache hit/replay latency. Use identical workloads and explain changes in output length or acceptance. Treat noise as inconclusive; collect additional paired evidence before retaining a default.
- For a relevant path regression, inspect the profile and attempt a materially different implementation or fix the diagnosed cause. Record candidates and outcomes in the audit. A phase is complete when the required experiments have been implemented and tested, with either a retained gain or concrete evidence explaining why further variants of the tested approach are unproductive or infeasible. A technical blocker requires the exact failure, attempted recovery and outstanding work; continue independent phases.
- Require correctness parity appropriate to every changed kernel. Keep exact token boundaries, independent recurrent/KV/predictor state, FP16/FP32 disk-cache compatibility, tool continuation, cancellation, vision, and SSD/TP/fallback behavior. Compare exact values where operations preserve ordering. For reordered floating-point operations, quantify numerical error and verify logits, decode results and model behavior against the reference. Never trade correctness for speed.
- Apply each verified gain immediately to the canonical recipe, rebuild, and use that Edge as the next control. Keep the previous control accessible. Follow [AGENTS.md](AGENTS.md) and preserve source history: a named PR commit for each retained upstream PR, a named patch commit for a standalone local change, and corrections or extensions to existing local patches folded into their owner. Maintain hashes, intermediate trees, final source tree, live PR refs and retained-fix records. No nested fix patches for our own patches.
- On each iteration, update the phase status, current action, measured-result reference, source commit and recipe step or rejection in the audit. Commit the plan progress with recipe metadata. Maintain the running list of pending upstream optimizations, comparing historical versus current PR heads before importing. Do not change upstream PR state.

## Benchmark protocol

Use `CONCURRENT=12` explicitly on both server and AIPerf. The baseline short mixed workload is the user's command, with the seed fixed for comparable experiments.

```bash
export CONCURRENT=12
./init.d/mistral5-nano.sh --mtp --mtp-timing
```

In a separate terminal:

```bash
export CONCURRENT=12
docker run --rm --entrypoint aiperf \
  nvcr.io/nvidia/ai-dynamo/aiperf:0.13.0 profile \
  --model mistral-5-nano --tokenizer builtin \
  --url http://host.docker.internal:8000 --endpoint-type chat --streaming \
  --concurrency "$CONCURRENT" --request-count "$CONCURRENT" \
  --isl 1000 --isl-stddev 0 --osl 1024 --osl-stddev 0 \
  --prompt-corpus coding --random-seed 42 --extra-inputs seed:42
```

The server command above describes the normal entry point. For automated trials use an isolated cache directory and per-trial logs; never pass `--wipe` against the shared user cache. If the launcher cannot override the cache directory, use an isolated launcher/worktree or direct binary with the same arguments and environment. Stop only benchmark-owned servers on exit. A pre-existing server must not be interrupted mid-request.

| Workload | Context and requests | Measurement |
|---|---|---|
| Short mixed | 1,000 input / 1,024 max output; 1, 6, 12 concurrent | Active/E2E TG, PP, TTFT, MTP and full-width target latency |
| Short PP | 1,000 and 4,096 input / 1 output; 12 concurrent | PP throughput, TTFT, kernel stages |
| Medium PP | 16K and 32K input / 1 output; 1 and 12 concurrent when feasible | PP and memory scaling |
| Long-context | 64K, 128K, and near 256K input (leave output room); first 1 session, then 2/6/12 as memory and runtime permit | Cold PP, cached incremental PP, TG, DSA timings, KV growth |
| Live continuation | 50K–64K prefix with multiple tool turns; later 128K–256K | Accepted EOS boundary, exact cached prefix, continuation latency, zero full-prefix replay for a valid closing EOS |
| Mixed arrival | 12 requests with staggered short/long PP and ongoing TG | Scheduler fairness, decode pauses, prompt latency, memory |

Use 262,144 configured context for long-context trials. Measure actual token counts after rendering and leave space for requested output. Estimate memory before increasing concurrency. If a workload cannot fit safely, record the measured memory limit and test the highest feasible concurrency; do not substitute an untested claim. Profile stage timings separately from the ordinary performance run if logging affects throughput. Establish fresh controls rather than treating historical peaks as repeatable baselines.

## Work queue

| Phase | Required implementation and tests | Status |
|---|---|---|
| 0. Establish controls and verify EOS fix | Confirm main/PR refs and Edge replay; reproducible 1K/1024 and 4K/1 controls; real model accepted EOS with long prefix and subsequent tool/user continuation. Verify no 40–50-second prefix replay and correct output accounting. Build reusable benchmark runner and saved logs if necessary. | Complete: initial fresh 12cc controls and 28 live EOS turns; final actual 167K and 35K tool continuation retained EOS, 9 new PP tokens, all 73 live refs current, 126-step replay exact. See audit. |
| 1. MXFP4 expert PP/TG kernels | Profile up/down and route distributions (Nano 512 experts, 768/4096 expert dimensions). Implement TensorOps block/tile variant for actual MXFP4, preserving reference quantization, and a distinct low-row/route-reuse or weight-decode staging variant. Sweep actual 1–24 TG rows and 64–2048 PP rows; verify parity of up/down/squared ReLU/reduction. Run mixed and PP model A/B; fold accepted changes into 0041/0052 where appropriate. Previously compact indirect dispatch and triple routes regressed; only revisit with a new mechanism. | Complete: TensorOps single and double-buffer variants pass parity, regress real PP both orders (double 1208→1050 and 1256→1072), rejected. Route8 exact parity passed, mixed A/B neutral and rejected. Bulk encoding exact, real 4K PP −9%; reverse mixed TG +4.7%. Resident-only refinement `2031bbfc` also neutral/slightly slower (200.92→199.28 TG), rejected. Existing direct SIMD expert implementation remains best measured. |
| 2. Long-context DSA | Profile index score, top-k, attention and scratch traffic at 16K–256K. Implement and evaluate tiled/streamed score and exact selection/reduction improvements, including reuse across queries and typed F16 paths; test boundary 8K growth, 64K, 128K, 256K, index selection/ties and causal masks. Run long-context PP and cached TG A/B. Evaluate live upstream DSA PRs and new local changes. | Complete: profiler `0e07bb79`, exact tiled selector `390ddfac`, shared-score threshold `01c42316` ready; actual Nano widths F16 exact at 64K/262K, tiled selector 20–30% faster in warmed micro. Query-first H4/T128 exact. Actual 66K tiled/query-first PP and cached TG neutral, 16K stage profile shows sparse attention dominates PP; test near-256K cached decode and 8-head attention reuse `5da04617` numerical bounds pass, actual 66K incremental PP 44.14→51.57s; rejected. Near-240K same-binary actual exact replays: control TG82.11/82.06, tiled79.48/79.62, shared80.40, query82.17; suffix PP and E2E neutral, reject all three. Final high-context stage profile shows score60.9% of measured DSA prefill stage wall at192–240K; query-first longer A/B neutral, distinct Q64 tile exact fixture/model A/B passed all hashes and usage but 240K PP104.821→105.852s, rejected. #1444/#1466 updates retained in owning steps. |
| 3. GDP recurrent scan | Profile normalization, gate preparation, convolution, recurrent dependency and occupancy. Implement a materially different parallel/block scan or tiled recurrence using valid mathematical composition; compare output, state and snapshots, including single-row and long sequence continuations. Also test a fused or memory-local preparation/scan approach if parallel scan is not viable. The prior two-dispatch preparation was bit-exact but regressed real PP; do not repeat unchanged. Run PP and TG A/B. | Complete: both tiled and fused-local recurrence variants `9d5b96b1` and `3d7c4496` exact, slower in both model orders; rejected. See audit. |
| 4. MTP predictor and verification efficiency | Profile draft, verify, sampling, advance, acceptance and policy across 1/6/12 sessions and long context. Implement a predictor/advance reuse or consecutive-step batching change with correct independent state and a separate policy/verification traffic improvement. Preserve exact sampling contracts and RNG independence. Exercise accepted/rejected drafts, EOS, cancellation and resumed tools; run MTP on/off control and candidate mixed benchmarks. | Complete: generic batch argmax `a4b383ad` model neutral/rejected; direct two-pass `159ffd31`/`ff5705df` and context-aware policy `bbeaa473` exact direct argmax parity, 1.30–1.55→0.17–0.18 ms; 12cc and 6cc neutral; sequential 1cc gains 2.1% and 0.7% in both orders, scoped candidate `04957ead` passes exact GPU fixture but integrated single active TG regresses both comparisons (85.93→78.54, 76.28→75.48), rejected. History lookup `aca64f20` exact real repeated 1/4cc, single +9.3%, 4cc neutral; generic 2×16K exact hash/usage but 2.7–3.5% slower cached TG; retained as 0067, opt-in only; integrated CPU/GPU/server tests pass; real repeated 1cc exact and +9.0% again. Context-aware MTP policy neutral in reverse 2×16K, rejected; standard adaptive MTP remains enabled. |
| 5. Fusion and command scheduling | Profile small kernels, dispatch barriers and model-memory reads. Implement at least one targeted normalization/projection/activation fusion and one command-encoding or overlap improvement justified by measured hotspots. Test packed and sequential paths, aliasing and Metal synchronization. Measure PP/TG and reject mixed workload regressions. | Complete: batch paired normalization exact but mixed E2E lower, rejected. QKV overlap retained 0064 with 3.2–4.7% active TG gains both orders and reverse E2E +3.4%. Final integrated clean12 mixed active TG mean202.19→205.57 (+1.7%), earlier order variance recorded; individual QKV A/B gains retained. |
| 6. Native multi-session prefill | Revisit the isolated native packed graph only after measuring why short suffix PP gains hurt full TG and long PP. Implement a bounded short-suffix pack/active scheduling or scratch-reuse policy that preserves independent histories and polite scheduling; compare with sequential 2048 chunk and full mixed workload. Require short/long PP, active TG under staggered arrival, cancellation and fairness. | Complete: initial-only/no-active-TG refinement rebased on 0054, `a181206a` scratch-bounded opt-in budget; synthetic normal and quality parity passed. First-group packing gives slight 1K PP gain but mixed regresses; initial-burst guard `02ec6c58` server tests pass and model improves short PP 1201→1319, full mixed PP 1119→1253 and TTFT 10.43→9.29s. Retained as 0058: 4K PP within 1.3% of control and staggered 24 requests wall 70.47→67.90s, all succeeded. Actual short 12cc cancellation: ten exact requests and exact follow-up, both cancellation stages pass. 1K packed and scalar cancellation both produce the same two text variants; uninterrupted burst also varies, all canonical counts/finish correct and identical scalar/native follow-up. Cancellation lifecycle passes, strict cross-slot exact variation is documented. Final integrated 25/1025-token cancellation reruns both passed 10/10 exact responses, both cancellation stages and exact fresh follow-up. |
| 7. KV growth and snapshot efficiency | Profile actual FP16 allocations, growth copy, serialization, disk IO and restore latency at 64K–256K. Implement a measured improvement in growth policy, copy/serialization or snapshot reuse, retaining compatibility with existing M5S1 snapshots and `--quality`. Check cold/continued/eviction and image/tool cache round trips, memory ceiling and TG impact. | Complete: NEON/direct snapshot retained as 0055: real 32K exact save 46→12 ms, restore 77→41 ms. Upstream #1471 retained as 0056: full 32K save 235→105 ms, 42K 321→125 ms, exact 66K continuation. Actual new #1466 shared scratch 171.56 MiB at 4096 rows, 4GiB exact real logits and 12cc mixed +4.9% active TG, retained in owning 0045 reroll. Near-240K live incremental PP +11.6%, cached TG +14.9%; actual disk restored235631 tokens in445.1ms with exact response/usage, after fixing checkpoint harness mutation. Actual image-conditioned disk restart and changed-image invalidation passed. |
| 8. Integrated verification | Repeat short mixed, PP, long-context and live continuation on final Edge and the starting control; compare cumulative changes. Validate parity and server tests, replay all recipe steps from upstream main, compare final source tree and linear history, check all tracked live PR refs and rebuild local server. Restore server operation. | Complete: 36 short/medium first/reverse and four final clean12 mixed runs passed, zero request errors. Clean12 mean active TG202.19→205.57 and per-user18.435→18.55, aggregate E2E170.095→173.67; 1K/12 and32K/1 PP gains reproduced, medium multi-session/aggregate TG variance documented. 64K12, 128K2, 240K1, exact text/image restores and live EOS/cancellation pass. All 20 final correctness/build/replay commands passed including NumPy calibration, CPU/Metal/SSD/TP and actual Nano vision, current 73 refs/126 linear source steps exact. Final actual no-think/tool continuation passed; actual launcher active port8000, 12 sessions/256K/MTP. See final audit summary. |

For phases 1–7, implement and test the distinct avenues specified where the hardware/API can support them. If one is impossible, demonstrate the technical dependency or measured reason and pursue the other avenue. A first unsuccessful variant is a reason to profile and iterate. Continue investigating new bottlenecks discovered in the preceding phase, even if they have no upstream PR. Update the work queue with concrete additional experiments as evidence identifies them.

## Completion criteria

- Every phase has an audit-backed outcome and a committed status update; no pending or unverified required work is silently dropped. Every retained change has an identified PR or local patch and applicable numerical/correctness and model tests.
- All remaining measured actionable bottlenecks have been investigated and implemented/tested through the queue. Progress continues as long as a concrete measured improvement remains to try. An isolated microbenchmark win, a theoretical design, or a list of suggestions is insufficient.
- Final integrated A/B demonstrates the retained cumulative PP/TG/latency/memory effects, including long-context behavior and the stop-boundary regression. Record actual results and any scoped limitations; do not claim unmeasured speedups or promise a numeric gain before testing.
- `python3 tp-patches/maintain.py --offline` passes; verify current remote main/PR references and update the recipe appropriately if moved. Run affected Metal/session tests, verify the full sequential apply, source tree and one named source commit per step, then rebuild root `ds4-server` with the final source and confirm the model endpoint when the server is restored.
- Report baseline and final statistics, all applied PRs and patch names/commits, rejected experiments and evidence, remaining hardware constraints, and log locations. Leave the canonical directory ready for the next upstream update.

## Edge launcher follow-up — 23 December 2026

The [launcher comparison](ACTIVE_PR_AUDIT.md#nano-launcher-comparison--23-december-2026)
records the four current-profile runs and two matched blocks on `6939364f`.
The run order changed the size of the gap. Keep full KV for predictable
boundary latency and offer progressive allocation for lower memory use.
The [performance page](../docs/MISTRAL5_PERFORMANCE.md) distinguishes the
short greedy output checks from the sampled coding workload.

The [backup comparison](validation-20261223/README.md#backup-versus-current-edge)
is complete. Both builds ran below the historical rate. Current Edge led
in both orders with matched settings, and all 12 greedy edits matched.

The [eight-run repeat](ACTIVE_PR_AUDIT.md#matched-edge-benchmark-repeat--23-december-2026)
did not reproduce that lead. Both builds exceeded 205.57 active TG t/s in
all runs, and the difference between the builds was smaller than their
run-to-run spread. Use `51390ee4` as the control for follow-up experiments.
The [real-Nano recheck](ACTIVE_PR_AUDIT.md#real-nano-prefill-recheck-on-51390ee4)
found that small packed/scalar differences in the short continuation can
change expert selection, with the first changed set at layer 19. The serial
quality cancellation comparison passes with matched chunk boundaries.
Serial remains the verified default mitigation: the matched serving
comparison measured its short-prompt PP and TTFT cost, and the greedy scalar
comparison matched all 12 responses. Extending the Q8 matvec width recovered
the packed standard fixture, but quality still failed after cancellation.
Do not retain that override.

Packed work resumed and found a width-stable fix: the exact-row/TensorOps
hybrid on `research/nano-packed-matmul` (guard commit `62433d88`). It keeps
exact-row Q8 for short chunks, uses the 128-row TensorOps tile for wide
chunks, and declines mixed-width or unpadded packs before mutating state.
All eight real-Nano fixtures pass in standard and quality with grouped
experts allowed or disabled; the 12-request matched serving comparison
measured +10.5% average active PP and -9.9% mean TTFT against ordinary
serial in the eight-trial run, and +16.3% / -14.4% in the guarded
build's four-trial shipping-environment check. It is retained as an
explicit opt-in (`DS4_M5_Q8_FIXED_ROWS=1`) for short-prompt
prefill/TTFT workloads. It is
not text-identical to ordinary serial on long histories: the matched-
arithmetic serial control showed the one observed ~32K cached-turn change
follows the new prefill arithmetic, not packing. Full evidence is in
[ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md#tensorops-128-row-candidate).

## Exact per-member dispatch (`M5_Q8_EXACT`) — 24 December 2026

The TILED (128-row) hybrid above was retired. Its wide-chunk tile used a
different Q8 GEMM schedule than the serial path. The replacement,
`M5_Q8_EXACT` (`DS4_M5_Q8_FIXED_ROWS=1`), makes the packed prefill
**bit-identical to the serial (scalar) path**. The engine switch
`DS4_M5_PREFILL_BATCH_MODE` selects the schedule: `serial` runs each member
through ordinary `ds4_session_sync`; `packed` runs
`m5_graph_forward_session_batch`, which in EXACT mode replays **each member
through the single-session forward at its own serial width**
(`m5_graph_forward_tokens_ex` with `m5_exact_n = 1`), so every kernel —
dense matmuls, MoE experts, mixer/GDP state, attention, the final single-row
logits read — sees the same row count an independent serial prefill would.
Mixed wide/short packs (a member on the ≥64-row grouped-MoE path and one on
the scalar path) are rejected before any state mutation, since the two
arithmetic policies cannot match. The dead tile machinery
(`ds4_gpu_m5_matmul_q8_0_fixed_tensor`, `ds4_gpu_m5_prefill_nax_tile`, the
fixed-tile NAX branch) was removed from `ds4_metal.m`/`ds4_gpu.h`.

### Root cause of the last residual divergence

Both modes are deterministic and bit-identical through position 31,891 of
the 32K continuation (all 155 persistent-state buffers identical at the
31,864 pre-state of the final T=28 prefill). The final T=28 prefill
diverged: 152/155 state buffers differed at 31,892, and the last 28 `kv_k`
rows differed by 1–2 f16 ulp while the earlier rows were identical — i.e.
the state **write** of the final prefill diverged from identical inputs.

Layer-level dumps of block 5 (an attention layer) in that final prefill
showed the smoking gun: the layer input `normed` differed in only 4 of 28
rows, yet `k_buf` — the plain `dense_mm(normed, W_k)` output — differed in
**all 28 rows**. A linear projection cannot amplify a 4-row input
difference into a 28-row output difference; the dense-matmul kernel itself
was mode-dependent at T=28.

The mode dependence was a **silent kernel switch in the padded Q8 tile**.
For 12 ≤ T < 32, `m5_graph_dense_mm_rows` dispatches Q8_0 weights through
`ds4_gpu_m5_matmul_q8_0_padded_tensor`, whose guard requires the input
buffer to hold at least 32 rows:

```c
ds4_gpu_tensor_bytes(x) < 32u * in_dim * sizeof(float) ||
ds4_gpu_tensor_bytes(out) < 32u * out_dim * sizeof(float)) return 0;
```

- **Serial** passes the original graph buffers (`g->normed`, `g->k_buf`,
  …), allocated at full capacity (≥32 rows) → guard passes → the padded
  32-row-tile TensorOps kernel (`kernel_mul_mm_q8_0_f32_nax_direct_rhs`).
- **Packed EXACT** passed a per-member `ds4_gpu_tensor_view` sized to
  exactly 28 rows → guard fails → fall-through to the generic
  `ds4_gpu_qwen4_matmul_q8_0_tensor` kernel.

Two different kernels, same inputs, different bits. The switch only bites
when 12 ≤ T < 32 **and** the member width < 32 rows — which in the 32K
continuation is exactly the final 28-row prefill (the 1024-phase and
growth-prefill widths are all ≥ 1776, where both modes take the same
non-padded path). That is why everything before position 31,892 was
bit-exact and only the final phase diverged.

**Fix.** In `m5_graph_dense_mm`, when the EXACT dispatch covers a single
member (`m5_exact_n == 1`, the per-member replay), pass the original
full-capacity tensors to `m5_graph_dense_mm_rows` instead of a width-sized
view. The view is at offset 0 — the original buffer's first rows — so the
result is the same data through the same padded-kernel dispatch as serial.

### Earlier hypotheses, ruled out

- **1024-phase batched-vs-scalar decode.** The packed trial's 1024-phase
  token is decoded batched (count=2) while the serial trial decodes it
  scalar (count=1), and a T=2 Q8 schedule is not bit-identical to two T=1
  schedules. But the 32K-phase and final-phase MTP decodes are batched in
  **both** modes, and the divergence signature (identical state through
  31,891, MTP input tokens identical through ≥31,975) shows the trajectory
  stayed aligned across those decodes; the first divergence is the 31,893
  state **write** of the final prefill. A server-side forced-scalar first
  decode was tried and does not remove the divergence; it is not part of
  the fix.
- **Growth-prefill ordering.** Growth prefills (frontier > 0) now batch in
  both the server and the fixture; the 31,864 pre-state is identical, so
  growth-prefill scheduling is not the source.
- **Batched-MTP slot/member order.** The `--mistral5-decode-order` fixture
  (four identically serial-prefilled sessions decoded in two member orders)
  gives `worst=0` and identical accepted tokens.
- **On-disk KV cache.** A no-`--kv-disk-dir` run reproduced the same
  divergence; the persisted cache is not involved.

### Post-fix evidence (real Nano, `NemoChonk-Nano-95B-A7B-Preview-Q8_0-
MXFP4.gguf`, packed EXACT vs serial)

- **Layer dumps, final T=28 prefill, block 5:** all nine tensors
  (`normed`, `idx_ki_raw`, `k_buf`, `idx_qin`, `idx_qi`, `idx_wi`,
  `idx_sel`, `o_buf`, `R`) byte-identical serial/packed.
- **Persistent state at 31,892:** 155/155 buffers identical (was 152/155
  differing); 31,849 and the 31,864 pre-state also identical.
- **MTP trunk readout:** 138/138 per-position `mtp_h` files identical.
- **32K continuation, matched prompts:** all six response+reasoning SHA-256
  hashes identical per worker and phase — 1024 `dac13b08`/1 tok, 32K
  `6fdb916b`/14 tok, cached-generation w0 `f1a4e6aa`/110 tok, w1
  `f2c14fcf`/113 tok (previously packed w1 was `5584c7d1`/110).
- **Fixtures:** all eight standard combinations (standard + quality,
  grouped experts on/off, short + wide prompts) `max_diff=0` — 112
  assertions, zero non-zero.

The in-process fixtures (`--mistral5-native-prefill[-quality]`,
`--mistral5-decode-order`, `--mistral5-decode-batch-vs-scalar`) and the
`bench-mistral-continuation-same.py` same-prompt driver are retained as
regression evidence; the `batch-vs-scalar` fixture documents that the
batched T=2 decode is intentionally not bit-exact with the scalar T=1
decode at the engine level (a different Q8 schedule) — that gap is outside
the prefill bit-exactness guarantee.

**Serving cost.** In the 12-concurrent x 1,000-token workload (8-trial
alternating serial/packed, full details in
[ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md#exact-per-member-dispatch-m5_q8_exact--24-december-2026)),
packed EXACT is -4.36% active prefill throughput, -0.71% active decode,
+0.87% request latency. That is the price of per-member serial replay: the
lockstep budget runs ~341-row forwards per member per round where serial
runs one 1,000-row forward, and the TILED variant's batched-GEMM gain is
exactly what bit-exactness gives up. In the 2-session 32K continuation the
member widths are wide enough that the replay costs nothing. Use
`DS4_M5_PREFILL_BATCH_MODE=packed DS4_M5_Q8_FIXED_ROWS=1` where
long-history text identity is a requirement and
`DS4_M5_PREFILL_BATCH_MODE=serial` when raw short-prompt prefill
throughput matters more.

## Follow-up: Nano GDP decode overlap

The target profiler put 96–97% of measured target time in the trunk at
12 and 24 rows. The opt-in gate overlap improved mean active TG by about
1% in the 12-session workload while preserving exact logits and accepted
tokens in the in-process fixture. The separate GDP state-overlap candidate
matched logits and rejected-draft rollback on Edge but lost 4.1% active TG
against gate overlap alone, with a slowdown in both run orders. Step
0026.09 removed the state-overlap path. See the
[GDP audit entry](ACTIVE_PR_AUDIT.md#nano-gdp-decode-overlap--24-december-2026).
Fusing the grouped routed-expert sum and RMSNorm also passed exact
decode parity but lost 3.9% active TG in both run orders. The experiment
was removed; see the [MoE audit entry](ACTIVE_PR_AUDIT.md#nano-routed-expert-reduction-plus-rmsnorm--24-december-2026).

## Final state of the original optimization work

**Complete.** Final local Edge source tree `b984cbc304d7142def1b3f14c39ea5f49bcc3c1a`, 126 pinned steps and 73 current upstream PR refs. All phase gates have evidence in [ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md), including complete first/reverse mixed and medium A/B, final clean mixed12 comparison, long-context capacity and exact disk restore, live tool/EOS and cancellation, real image migration and parity, full synthetic model/Metal/CPU/SSD/TP tests, and full maintenance replay/history verification. No further measured optimization variant justified retention after the tested alternatives; the final parser partial PR leaves broader renderer/agent semantics for separate dedicated reference/cache review. M5 Ultra performance remains unmeasured on this M5 Max. The default cache disk budget limits larger simultaneous long-context workloads, so validated capacity is 12×64K, 2×128K and 1×240K (all at 262144 configured context).

### Final evidence and operational state

- Canonical exact step/file/head/commit list and detailed performance comparisons are in the final section of `ACTIVE_PR_AUDIT.md`. The recipe added 20 steps (0054–0073) and updated existing owning #1444/#1466/#1156 steps with dependent patch rerolls, keeping one named source commit per PR or local patch.
- Short/medium matrix and four clean mixed12 runs, all zero request errors. Clean12 final mean active TG205.57, active TG/user18.55, aggregate E2E173.67, active PP1158.21, mean TTFT10.055s. Starting source means202.19,18.435,170.095,1128.035 and10.359s respectively. Earlier run-order variance is documented; no broad TG gain is claimed from the full mixed matrix.
- At the 22 December checkpoint, all final tests have `plan-final-check-*.log` under `/tmp/ds4-bench-logs`, including full `maintain.py --offline` with exact 126-step history and source tree. Live upstream main and all73 tracked heads match, no moved/missing refs (66 open, six closed, one merged).
- At the time of that 22 December check, `CONCURRENT=12 ./init.d/mistral5-nano.sh --mtp --mtp-timing` started the final root Metal server with the existing user cache (no wipe). `/v1/models` returned `mistral-5-nano` at 262144 context with text/image support. The server was left running on port8000 as PID44543; its later state is unknown, so check before reusing the port. Log `/tmp/ds4-bench-logs/mistral5-nano-20261222-033836-44543.log`.
- User-local untracked `init.d/` and pre-existing archive retained. No branch pushed. Previous source histories are available as local backup branches from the owning-patch rerolls.

## 25 December follow-up

The 8K sparse decode selector in step 0026.13 is an opt-in win:
`DS4_M5_DSA_WIDE_DECODE=1` improved mean active TG by 1.99% and
p50 by 2.17% at 12 sessions. Step 0026.14 extends the same opt-in
across the split threshold; at 17K, every variant exceeded every
control, including the confirmation pair on the final shared switch
(+1.15% mean). The latest
resident Q8 TG and routed MXFP4 TG/PP experiments did not warrant
promotion; see the [Nano audit](ACTIVE_PR_AUDIT.md).

The F32 router reduction and Q8 wide-prefix candidates improved
isolated pass timings but did not show repeatable serving wins.
Step 0026.15 retains `DS4_M5_PP_QKV_OVERLAP=1` after exact real-Nano
parity and +3.94% active PP at 12 sessions / 4K. Its 8K adaptive
serving check was a loss (−1.08% TG, −0.99% PP), the same profile
sensitivity as the wide TG selector, so both stay explicit opt-ins
while the launcher defaults are unchanged. The 4K pass breakdown
puts the expert MXFP4 pass at 2,991 ms of 6,586 ms (45%). The
128-route tile lost (−9.12% PP) because 32 KB threadgroup memory
halves per-core occupancy. The 8K decode breakdown puts the Q8 nax
projection at 26.8 ms and the MXFP4 route-pair expert pass at 15.3 ms
of a 66.5 ms step; the wide route-pair tile (4x fewer launches) lost
(−0.87% TG), confirming the expert pass is work-bound. The 17K
prefill breakdown puts the expert MXFP4 pass at 6,057 ms of 11,720 ms
(52%), Q8 nax at 2,426 ms (21%), the F32 router at 849 ms (7%), and
the attention quad at 748 ms (6%). The 32-row expert tile (two 32-row
threadgroups) lost (−5.72% PP): it keeps total weight reads identical
but doubles the activation device re-reads, so activation traffic
(rows×n×cols/R) is the bottleneck and is already minimized at the
maximum R=64 that fits the 16 KB occupancy budget. The expert pass is
at its tiling optimum; weight-staging cannot help either. The
remaining PP passes are at their tile ceilings (nax n128, attention
capped by top_k 2048 with max 4-head reuse) or already rejected
(router). The PP is at its optimization floor for the current kernel
structure.

The 8K decode breakdown reaches the same floor: the Q8 nax projection
(267 ms, 40%) is at its 64-row/48-TG 2-stage optimum and the MXFP4
route-pair expert pass (153 ms, 23%) is work-bound (wide tile lost).
The Q8 nax PP tile (n128) uses a fixed 8 KB threadgroup buffer, so it
is not occupancy-limited and is a deliberate GEMM tile, not a
suboptimal default. The `gdp_scan_simd` pass (4% of both profiles,
32 GDP blocks) is a sequential gated delta-product recurrence over
tokens; parallelizing it would re-associate the float recurrence and
break byte-exact parity, and widening its column-per-simdgroup tiling
halves threadgroups (the pattern that lost for the wide route-pair).
No measured actionable kernel improvement remains for TG or PP on the
current structure; the remaining passes are small, capped, sequential,
or already rejected.

The follow-up [Nano audit](ACTIVE_PR_AUDIT.md) records two more exact
prefill experiments: wide residual read/RMSNorm (−0.56% PP at 17K/1)
and an 8 KiB, 16-SIMDgroup expert tile covering 128 weight rows
(+0.52% PP in serving, but +8.11% expert time in the parity trace).
Neither was retained. `DS4_METAL_V41_DECODE_FLUSH_LAYERS` is
DeepSeek41-only. Mistral5 resident eager single-token decode already
encodes its layers and output head in one command buffer, so the
V41 flush-interval sweep does not apply to Nano.

**Goal command:**

```text
/goal Execute tp-patches/MISTRAL_PERFORMANCE_PLAN.md end to end on Apple M5 Max. Take ownership of every phase, implement and benchmark each feasible avenue (including local bugs and new upstream PRs), iterate after regressions, apply and commit every validated improvement immediately using the canonical TP-patches recipe, and update the plan and audit as you go. Use Luna agents whenever available for parallel investigation and implementation; serialize GPU benchmarks. Do not stop at a plan, code review, partial phase, failed experiment, permission request for routine work, or microbenchmark alone. Continue while measured actionable improvements remain. Complete only when every phase has an evidence-backed outcome, integrated 12-concurrency and long-context benchmarks and correctness tests pass, all patches replay on current main with verified tree/history and PR refs, and the final binary is rebuilt with results and patch/PR provenance recorded. Follow the plan's explicit feasibility and blocker rules.
```

## Status — 27 December 2026

**Current action:** Independent edge-vs-upstream concurrency benchmark completed (8 cells, c1 and c4, A/B+B/A order). Results recorded in [ACTIVE_PR_AUDIT.md](ACTIVE_PR_AUDIT.md) under "Mistral 5 Nano (27 December 2026)" and in `PR-TEST-RESULTS.txt`.

**Key findings:**
- Edge c1: ~25% lower TTFT (795–917 ms vs 1063–1114 ms), ~10% higher output throughput (49–53 tok/s vs 47–48 tok/s) over upstream.
- Edge c4: all 16 requests complete at 76 tok/s aggregate; upstream c4 fails 15/16 requests (only 1 completes at ~10 tok/s). The upstream tree's c4 batched-session path is broken for this model.
- No c4 ctx fallback (2048) was triggered; all cells ran at ctx 4096.

**Resume:** The edge-vs-upstream baseline is now established. Next: investigate the upstream c4 failure mode (15/16 request failures) to determine whether it is a batched-session configuration issue, a model-specific scheduling bug, or a resource limitation. Continue phase work per the execution contract.

## Status — 1 January 2027

The upstream refresh targets `18495dccf94a`. The matched Mistral Nano concurrency run is complete in A/B+B/A order. Edge completed 8/8 c1 and 32/32 c4 requests, averaging 53.73 and 91.84 output tok/s. Current upstream completed 8/8 c1 and 1/32 c4 requests. See the [1 January audit](ACTIVE_PR_AUDIT.md) for the exact measurements, PR revisions and verification gates. The local correctness checks, recipe history, CI and Metal gates passed. The final image-cache identity v2 regression passed. Delivery review remains pending the unavailable-backend approval.

The follow-up 12-request steady-state diagnosis measured 220.19 aggregate
tok/s (18.35 per slot) with adaptive MTP, 217.29 with MTP disabled and
157.65 with TG concurrency capped at four. Three retained decode switches
improved the matched short-context run to 231.78 aggregate tok/s. Disabling
route pairing or grouped experts regressed both paired comparisons. The
separate Nano Q2_K short expert routing regression was corrected in 0026.20;
focused regression, GPU session state, Metal vision and SSD expert suite
passed. The [ceiling audit](ACTIVE_PR_AUDIT.md#twelve-request-steady-decode-ceiling--1-january-2027)
records the method, results and remaining workload sensitivity.
