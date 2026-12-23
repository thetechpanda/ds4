# Validation plan for antirez/ds4

**Metal runs completed on 23 December, with a serial-policy follow-up.** See
the [results and coverage gaps](validation-20261223/README.md). Serial mode
reduces the measured packed-width drift, but packed parity remains unresolved;
quality-mode cancellation parity also remains open.

Use isolated clean checkouts of
`dd23541a` (A) and `66eef824` (B). Reconfirm the remote base before measuring.
Keep raw output outside both checkouts. Never reuse an Edge binary or cache.

## Correctness

Record the commit, hardware, memory, OS, compiler, Metal version, power
mode, model path and SHA-256, quantization, MTP weights and environment
overrides. Use the same inputs on both sides. In each disposable checkout
build the default targets and the bench, then run the upstream suite.

```sh
make clean
make
make ds4-bench ds4-server ds4_test
make test
./ds4_test --server
./ds4_test --metal-kernels
make test-mistral5
make test-mxfp4-metal
make test-glm53-kda
make test-session-state
```

Use the matching DeepSeek model and reference assets for upstream vector,
long-context and tool-quality checks. Keep those results separate from
Nano. On B also run the new Metal attention and embedding checks.

```sh
make test-mistral5-vision-metal tests/test_mistral5_vision
./tests/test_mistral5_vision "$VISION"
./ds4_test --mistral5-native-prefill "$MODEL"
./ds4_test --mistral5-native-prefill-quality "$MODEL"
DS4_M5_PREFILL_BATCH=1 DS4_M5_PREFILL_BATCH_MODE=serial \
  ./ds4_test --mistral5-native-prefill "$MODEL"
DS4_M5_PREFILL_BATCH=1 DS4_M5_PREFILL_BATCH_MODE=serial \
  ./ds4_test --mistral5-native-prefill-quality "$MODEL"
```

Use a compatible BF16 vision GGUF for VISION and the same Nano GGUF for MODEL.
Check server log evidence that MTP and batching ran. Exercise independent
sessions, heterogeneous sampler seeds and limits, rollback, ignore-EOS,
cancellation, context bounds, retained vs newly sampled EOS, failed EOS
writes, and restart from disk. Compare literal controls, malformed calls,
SSE vs buffered replies and visible tool continuation. Repeat an image
and change its pixels at fixed geometry. Verify a miss on the changed input.
Upstream skips multimodal disk writes.

For equivalent paths compare tokens, finish reasons and checkpoint positions.
For changed precision record max absolute and RMS errors and top-token
agreement against the fixture thresholds. Separate intentional corrections
from drift. Reproduce failures on A. Exercise writing into a full cache,
short writes and rename failures. Check for partial files and unexpected
evictions. Measure the memory impact of the older #1457 workspace policy.

Build CPU separately with `make cpu`. Follow the upstream warning about
CPU execution on Metal hosts. Inspect CPU-running cases before launching
the full suite there. Run `make cuda-regression` on CUDA hardware and
check the ROCm build on its own host. Document any unavailable coverage.
Build each review commit from a clean disposable checkout before submission.

## Speed

Use the same dedicated M5 Max and resident Nano Q8_0/MXFP4 model for both
revisions. Save raw CSV, server output, exit status, errors and system
memory readings per run. Run one warm-up followed by three AB/BA pairs,
one process at a time. Restore the same thermal and load conditions. Use
unique output directories for every repetition. Set OUT to a fresh
directory and MODEL to an absolute path.

```sh
./ds4-bench --metal -m "$MODEL" \
  --prompt-file speed-bench/promessi_sposi.txt \
  --ctx-start 2048 --ctx-max 65536 --step-incr 2048 \
  --gen-tokens 128 --csv "$OUT/speed.csv"
```

Compare only matching frontiers and token counts. Report median and range
for prefill_tps, gen_tps, gen_first_ms, gen_steady_tps and kvcache_bytes.
Compute paired throughput changes as 100 × (B/A − 1). For latency and
memory report the raw change and label its direction.

For server trials set N to 1, 6 and 12. Use a new empty cache each time.
Start without MTP, then repeat with `--mtp` on both revisions. If the base
cannot serve a configuration, report the failure instead of a speed ratio.

```sh
./ds4-server --metal -m "$MODEL" --ctx 8192 --host 127.0.0.1 --port 8000 \
  --batched-session "$N" --kv-disk-dir "$OUT/cache"
```

Use a host-side AIPerf 0.13.0 client in another terminal.

```sh
aiperf profile --model mistral-5-nano --tokenizer builtin \
  --url http://127.0.0.1:8000 --endpoint-type chat --streaming \
  --concurrency "$N" --request-count "$N" --isl 1000 --isl-stddev 0 \
  --osl 1024 --osl-stddev 0 --prompt-corpus coding --random-seed 42 \
  --extra-inputs seed:42
```

Capture actual input/output lengths, active and end-to-end throughput,
per-user throughput, TTFT, MTP acceptance and failures. Pool request
latencies across repetitions and show sample counts. Omit p95 for small
samples. Repeat prefill with 4096 input and one output token. For longer
contexts scale the server context and concurrency to available memory.
Keep SSD, vision and resident runs separate. For image timing use the same
image set and matching encoder harness on both revisions. Avoid attributing
packed API results to automatic server prompt scheduling.

## Publication gate

Replace pending cells in MISTRAL_PR.md with measured values and attach raw
CSVs and commands. Document exceptions, regressions and missing hardware.
Revisit #1457 and any newly merged upstream work. Keep the comparison on
one tested revision. Publish the reviewed revision and open one PR only
after the evidence is complete.
