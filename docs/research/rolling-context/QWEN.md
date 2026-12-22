# Rolling the Swift context without replay

*DS4 implementation proposal and experimental design · 3 December 2026*

[MIT CSAIL talk](sources/MIT-CSAIL-TALK.md) · [StreamingLLM](sources/STREAMINGLLM.md) · [DuoAttention](sources/DUOATTENTION.md) · [Applicability to other models](OTHER-MODELS.md)

## Abstract

Swift 1.5 / Qwen3.8 Flash Next can plausibly continue an append-only conversation while recycling old attention keys and values. The proposed execution keeps the recurrent state live, retains a small set of initial attention blocks, and reuses a fixed number of physical rows for recent tokens. Incoming tokens are evaluated once. A rollover evaluates zero old tokens. This changes attention visibility and preserves past influence through Gated DeltaNet and surviving activations, so it is an approximate continuation. We propose a Metal quality experiment before implementing a bounded cache. A second experiment tests whether keeping older rows available to selected KV groups recovers the long-range recall lost by a uniform rolling window. The memory figures below are allocator estimates. Model quality and latency remain unmeasured.

## 1. Semantics and baseline

Consider a session with pinned system text followed by old turns and a recent tail. On rollover the engine removes some middle rows from direct attention, leaves the tail and recurrent state in place, and processes the next input. Every emitted token remains part of the original causal stream. The session may still be influenced by a discarded turn. A clean run of the shortened transcript uses different intermediate activations and is a separate baseline that requires a fresh prefill or a compatible checkpoint. Replaying a different screenshot, changing tools or instructions, and rolling back an already accepted turn are history edits and continue through the current exact-prefix path. [Recurrent update](../../../metal/qwen4.metal#L797) · [Prefix checks and reset](../../../ds4.c#L79523) · [Image history rewrite](../../../ds4_server.c#L4025)

Swift's Qwen shape has 48 trunk layers. Each set of four contains three Gated DeltaNet layers and one gated attention layer. The extra MTP block also uses attention. Each attention layer has 24 query heads and two shared KV heads. At long contexts, a learned index scores pooled four-token blocks and the attention kernels receive one selected list per query row, shared by both KV groups. The budget is 512 complete blocks (2,048 tokens) plus a possible incomplete causal tail. The dense warm-up path precedes this sparse path. [Model shape](../../../ds4.c#L803) · [Layer layout](../../../ds4.c#L1013) · [Sparse selection](../../../ds4.c#L61182) · [Selected-row attention](../../../metal/qwen4.metal#L2347)

Current Qwen storage uses `g->pos` as the write position and the length of a contiguous cache prefix. Inference rejects rows beyond `ctx_cap`. The HTTP request and decode budget also use a context limit. The model's graph position must match the checkpoint token length for reuse and serialization. Removing tokens from an HTTP prompt or the checkpoint token vector therefore cannot implement rollover. The logical stream, while valid as an append-only lineage, needs a separate cache geometry. This audit used tree `a535870d` with the local scheduler and image disk-cache changes from recipe steps 0010–0011. [Graph guard](../../../ds4.c#L61749) · [HTTP admission](../../../ds4_server.c#L17674) · [Decode budget](../../../ds4_server.c#L15914) · [Payload save checks](../../../ds4.c#L66066) · [Patch recipe](../../../tp-patches/series.json)

## 2. Test the attention policy in existing storage

Start with one Metal session, text input, MTP off, fixed model weights and RoPE configuration, and a teacher-forced continuation. A practical starting case uses a 16,384-token allocation, a 12,288-token prompt, and a recent window of 8,192 tokens. Enable the experimental policy on a chosen forward row within that range. Keep the underlying graph layout and all recurrent state. A policy applied to a query row governs the logit distribution produced by that row. A logit vector already computed before the switch belongs to the old policy. [Metal generation harness](../../../tests/test_qwen4_generation.c#L84)

| Run | Eligible history | Position treatment |
| --- | --- | --- |
| Swift baseline | Existing all-history sparse attention | Existing positions |
| Recent only | Recent complete blocks and the causal tail | Existing positions |
| Streaming control | Pinned prefix and recent blocks | Existing positions |
| StreamingLLM-style | Same retained blocks as the control | Window-relative scoring |
| Clean replay reference | Freshly evaluated pinned prefix and retained transcript | Native positions for the rebuilt transcript |

Use the same forced tokens for all runs and log the exact first row where each policy applies. Keep the sparse budget fixed for the rolling variants and reserve initial blocks within it. Four initial tokens fit one Swift index block and are an experimental starting point. A separate sweep can pin the blocks containing actual system instructions. A short attention sink and the system message serve different purposes. [StreamingLLM ablations](https://arxiv.org/html/2309.17453v4#S4.SS4) · [Swift dense-to-sparse dispatch](../../../ds4.c#L1032)

### Selection and kernel integration

For each query row, align the recent start down to a block boundary, keeping at most three additional old tokens. Merge any overlap with the pinned prefix. Score only complete eligible recent blocks, retain the model's top-k rule for that range, and expand selected block IDs into physical token rows. Add the forced pinned IDs once and keep the native causal incomplete tail. When fewer blocks are eligible than the budget, select only valid blocks. The initial experiment starts beyond the dense crossover with a large enough recent window to exercise sparse attention throughout. Production must handle the small-window and warm-up cases too. [Score and selection call sites](../../../ds4.c#L61210) · [Block expansion and tail](../../../metal/qwen4.metal#L2185)

A view starting at the recent block boundary is a useful first implementation for a single decode row. The scorer sees local block numbering and a query position adjusted by the view offset for causality. Expansion maps the chosen block IDs back to physical rows, and attention dispatch receives the original graph position. This preserves the selector's work ordering without scanning evicted blocks. Merely writing negative scores for evicted rows is insufficient because the radix path maps nonpositive values to the same key. The vector path supplies tile maxima that also need to agree with the candidate range. Validate the scalar and vector paths and their dispatch thresholds before extending the policy to multi-row prefill. [Score kernels](../../../metal/qwen4.metal#L1679) · [Radix selector](../../../metal/qwen4.metal#L1899) · [Metal dispatch](../../../ds4_metal.m#L52266)

### Window-relative RoPE without rewriting the tail

StreamingLLM puts the retained tokens into contiguous positional order and applies RoPE to unrotated keys on read. Swift's Metal cache stores rotated FP16 attention keys. Its raw FP32 indexer keys are pooled, normalized, and rotated at each block's first token before the pooled key is stored as FP16. Both scoring stages matter when changing positions. [StreamingLLM positioning](https://arxiv.org/html/2309.17453v4#S3.SS2) · [K cache write](../../../metal/qwen4.metal#L1424) · [Pooled key write](../../../metal/qwen4.metal#L1604)

For text with a pinned prefix and one contiguous tail, define `d_g` as the number of positions removed before a key group `g`. Let `p` be a key's stored positional coordinate, `t'` the desired window-relative query coordinate, and `R(x)` the rotary transform at position `x` on its rotated dimensions. Per group, use the query rotated at `t' + d_g` against the stored key at `p`. The relative phase is then `p - d_g - t'`, the same as rotating the key at its compacted position. With pinned and recent rows, `d_g` is zero for the pins and the dropped length for the tail. Thus recent keys can use the original-position query, while pinned keys use the compacted-position query. The untouched dimensions are shared. [NeoX rotation](../../../metal/qwen4.metal#L1354)

Produce the two variants from the same normalized query using the configured frequencies and magnitude scale. A phase-only delta rotation on an already rotated query uses unit magnitude, including when YaRN changed the original scale. FP16 cache rounding and kernel-specific query conversions mean the implementation should use a tolerance against an oracle on the same dequantized keys. Generate indexer query variants as well if the pins are ranked. Forced pins need no indexer score. The attention path must apply one softmax across both row groups, or merge unnormalized softmax partials before applying the output gate. Two separately normalized outputs cannot be added to reproduce that operation. [YaRN](../../../ds4.c#L7135) · [Decode accumulation](../../../metal/qwen4.metal#L2280) · [Attention merge](../../../metal/qwen4.metal#L2400)

A host calculation checked this identity over 64 synthetic dot products with 64 rotated dimensions, total widths of 128 and 256, half-rounded stored keys, offsets up to 196,608, and a fixed scaled-frequency case. The maximum absolute difference from explicitly rephasing the dequantized keys in double precision was about `1.6e-11`. This checks the phase algebra. Kernel rounding, sparse selection, and generation quality need their own tests.

Treat this as a text-only positional experiment within Swift's native 262,144-token range. A physically bounded cache and a bounded range of positional encodings are distinct. Running beyond the native range calls for separate tests of phase precision and extrapolation. Qwen images use three rotary coordinates on each image grid and adjust the running position offset. Keep image spans whole, include their wrappers and fingerprints in session state, and verify their geometry before extending any rebasing scheme to vision. [Model native context](https://huggingface.co/Qwen/Qwen3.8-Flash-Next/blob/main/config.json) · [Multimodal positions](../../../ds4.c#L60211)

## 3. Bound physical storage

Use explicit fields for the logical next token, the oldest surviving tail token, the pinned row count, the physical row mapping, and the position regime. The live token IDs and image metadata need only describe resident spans plus the bounded information used for append validation. Applications may separately retain their transcript. Keep the logical counter wide enough for many rollovers and check conversions into existing kernel and HTTP types.

A first storage prototype can compact surviving rows at controlled four-token boundaries. For each attention layer, move K, V, raw indexer keys, pooled indexer keys, and their positions together. Keep the recurrent and short-history tensors continuous. Retaining original phases during a compaction is compatible with the two-query test. Layout must preserve complete four-token pools and a coherent partial block. This route can reuse most of the current contiguous kernels and exposes the cost of moving the surviving tensors.

A production ring would reserve fixed slots for the pinned rows and recycle recent rows by logical block number. Preparation, index pooling, scoring, expansion, and attention must agree on the mapping from logical to physical rows. A block may be recycled only once no query or uncommitted speculative branch still needs it. Current Qwen prefill writes a chunk's caches before querying them. A wrapped write could overwrite keys required by an earlier query in the same chunk. Options include staging new rows until attention finishes, allocating sufficient temporary headroom, or splitting work at the boundary. Measure rollover latency for the staging or copy path. DeepSeek's raw cache and Laguna commits `b388b8cc` and `b9d8e7fc` provide references for physical wrap and staged commit. [Existing Qwen cache preparation](../../../ds4.c#L61226) · [DeepSeek raw-ring mapping](../../../ds4.c#L21955)

### State and publication

| State | Required behavior |
| --- | --- |
| Gated DeltaNet and convolution | Carry the current matrices and short convolution history forward across the slide. Reset them only when starting an independent history. |
| PLE | Retain the recent token IDs and convolution buffer needed by the n-gram embeddings. |
| K, V and index | Keep causality and the four-token block layout consistent for each layer. Publish the new mapping and eligible ranges together. |
| Position state | Preserve the distinction between a logical token ID, a physical cache row, and the coordinates used for RoPE. |
| Logits and token acceptance | Publish logits only with the frontier and attention policy that produced them. A cancelled or failed roll must leave the last committed frontier reusable or invalidate it explicitly. |
| MTP | Start with ordinary target decode. Later, keep predictor KV, lookahead, verify snapshots, and accepted/rejected rows consistent with wrap. Stage or protect eviction targets until acceptance is known. |

The constant-size recurrent state is part of the reason rolling is plausible. It is also the reason removing explicit keys cannot guarantee that old material is forgotten. Existing speculative rewind stores only a few recent frontier snapshots. It is useful for bounded rollback, and a separate mechanism from discarding the front of a live stream. [Graph reset](../../../ds4.c#L60867) · [Predictor boundaries](../../../ds4.c#L62260) · [Rewind](../../../ds4.c#L90343)

## 4. Keep older recall with selected KV groups

Port the DuoAttention decision to the entire KV group. For a streaming group, use the pinned and rolling policy. For a retrieval group, keep Swift's existing all-history **sparse** selection over the retained retrieval horizon. Swift shares indexer keys and token selection between groups today. Different policies need separate eligible and selected rows per group, plus independent K/V retention. Include the shared long index and its score cost in the retrieval budget. [DuoAttention group calibration](https://arxiv.org/html/2410.10819v1#S2.SS2) · [Swift grouped kernel](../../../metal/qwen4.metal#L2280)

Run group ablations after the uniform rolling controls. There are 24 trunk KV groups across 12 attention layers. Start by restricting one group at a time on the same forced stream, measuring response deviation and exact retrieval from several distances. Then test combined choices on separate prompts, because independently low-impact restrictions can interact. If a simple ablation is inadequate, fit per-group gates with frozen weights using the DuoAttention technique, distilling against Swift's own unmodified sparse path. Calibrate against tool results, code references, and instruction following as well as synthetic passkeys. Record the model digest, quantization, RoPE policy, window, and selected groups. [DuoAttention method and ablations](https://arxiv.org/html/2410.10819v1#S2)

A retrieval group that can see every past token still grows with the conversation. A fixed resident budget therefore needs a finite retrieval horizon or a separate paging design. The two policies answer different user workloads. Uniform rolling targets bounded memory and uninterrupted recent-context chat. A split policy spends more memory to preserve a route to older facts.

## 5. Memory estimate

Let `C` be total physical rows per slot and `A` the number of allocated attention layers. DS4 currently uses two FP16 K/V heads of width 256, FP32 raw index rows of width 128, FP16 pooled keys, and 16 bytes of position data per row. The resulting core allocation is

```text
B(C, A) = A × [2,560 C + 256 (floor(C / 4) + 1)] + 16 C bytes
```

The allocation loop uses all 13 attention layers in the inspected Swift GGUF, including the embedded predictor block even with runtime MTP off. The 12-layer row shows the estimate if the predictor's cache allocation is removed independently. `65,536` denotes physical capacity here. A pinned prefix and any resident wrap headroom must fit within that capacity, or be budgeted separately. [Memory estimator](../../../ds4.c#L1059) · [Attention allocation](../../../ds4.c#L60738)

| Cache configuration | 204,000 rows | 65,536 rows | Difference per slot |
| --- | ---: | ---: | ---: |
| Current Swift allocation, 13 layers | 6.484 GiB | 2.083 GiB | 4.401 GiB |
| Trunk allocations only, 12 layers | 5.985 GiB | 1.923 GiB | 4.063 GiB |

The 13-layer difference is about **17.60 GiB at four slots** or **26.41 GiB at six** in these buffers. A split retaining one KV group's full 204,000 rows and rolling the other at 65,536 rows saves about **1.58 GiB per slot across the 12 trunk attention layers**, assuming the original shared index remains resident. Rolling a group in the predictor layer as well would raise the arithmetic estimate to about **1.72 GiB**. Those figures assume separate physical allocations for the two groups.

The estimates exclude model weights, recurrent state, prediction snapshots, cache staging, and allocator behavior. The mask experiment uses the original allocation. Actual reductions require smaller buffers and may reduce index-score scratch as well. Measure shared Metal arenas separately from per-slot state and record both the high-water mark and steady-state process memory. [Score scratch](../../../ds4.c#L60695) · [Resident Metal arena policy](../../../ds4.c#L77020)

## 6. Server and disk integration

1. **Bind continuation to an explicit conversation.** Preserve an append-only lineage with a server-issued handle and expected frontier or revision. Verify that the request extends that state and reject stale or edited deltas from the rolling path. Current slot routing ranks live prefix matches and staleness, and current Responses handling lacks a durable continuation object. The safer initial entry point is a dedicated experimental runtime path with a single resident conversation. [Slot scoring](../../../ds4_server.c#L17096) · [Responses parsing](../../../ds4_server.c#L6083)
2. **Give each limit one meaning.** Separate the maximum new prompt or chunk, physical cache capacity, retrieval horizon if present, output budget, and supported logical position range. The slot owner should perform roll and append under the same inference ownership. Prefill for new inputs remains scheduler work. Record newly evaluated prompt rows, replayed rows, evicted rows, and rollover or restore time so a continuation can be observed directly.
3. **Use a dedicated checkpoint format for rolling state.** Persist the logical frontier, window and group policy, cache layout and position regime, recurrent and PLE state, the resident rows and partial index blocks, compatible model and projector identity, and the owning conversation revision. Persist only committed frontiers. Restore into an eligible slot after validation, and publish the restored state only on success. The current exact-prefix image format stores image identities and the contiguous graph payload. A rolling snapshot belongs to its original conversation lineage even if its visible suffix matches another prompt. [Existing Qwen payload](../../../ds4.c#L66066) · [Image-aware disk restore](../../../ds4_server.c#L12785)
4. **Extend beyond the first experiment in order.** Validate wrap and continued prefill with plain text. Add two interleaved sessions and evict/restore before enabling batched decode. Then add MTP rollback and vision with complete image spans, consistent MRoPE coordinates, and mismatched-image rejection. The rolling path may reclaim a group's old image rows within an append-only lineage. A request that replaces a historical image with an omission notice takes the existing history-edit path.

## 7. Validation and decision points

| Question | Test and evidence |
| --- | --- |
| Does the selection implement the intended window? | Unit-test eligible four-token blocks, budget clamp, prefix overlap, incomplete causal tails, ties, dense crossover, and scalar/vector/matrix dispatch. Assert that selected IDs are causal, unique, and resident. |
| Does the two-query position strategy match the intended geometry? | Compare with a high-precision oracle that rotates dequantized keys at their explicit window positions. Include zero and nonzero shift, the partial RoPE dimensions, fixed YaRN, and token and index scores. Check top-k IDs separately from numeric tolerance. |
| Can Swift continue usefully? | Compare the runs in §2 with identical forced tokens. Report loss and top-k agreement near and long after each slide. Ask about recent values, pinned instructions, and exact old tool results placed at multiple depths. Repeat with held-out streams and natural chat turns. |
| Does the implementation actually skip replay? | Instrument evaluated logical ranges. Require zero old-token evaluations at a committed rollover, including new inputs that cross wrap in a multi-token chunk. Test rollback before and during rollover and check that resumed state corresponds to the accepted frontier. |
| Does it serve the intended number of conversations? | Repeat alternating-turn and eviction workloads at four slots. Report active decode t/s, time to first token, rollover and disk I/O latency, and peak and steady-state memory. Track any fallback prefills separately. |
| Should retrieval groups be added? | Repeat the old-result tests at matched resident budgets and report whether the split recovers meaningful recall. Bound the retrieval horizon in advance and include the shared index in sizing. |

Existing starting points are the [Metal kernel oracles](../../../tests/test_qwen4_kernels.c#L1292), the [teacher-forced generation harness](../../../tests/test_qwen4_generation.c#L84), and the [server cache-replay fixture](../../../tests/test_qwen4_checkpoint_replay.py). Keep an unmodified full-history reference in every quality run. If the attention-mask test fails on recent recall or system behavior, use those results to tune or reject the policy before investing in a ring. A passing quality test establishes a candidate policy. A separate multi-roll and memory test establishes whether the physical implementation delivers the serving benefit.
