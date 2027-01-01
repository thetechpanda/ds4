# Bug report — aggregate dashboard PP Now underreports long prefills

**Status:** Open  
**Reported:** 2027-01-01, Australia/Sydney  
**Affected Edge:** `7425039a`, recipe steps `0026.19-dashboard-interval-rates.patch` and `0026.21-dashboard-prefill-current-rate.patch`  
**Impact:** High for performance diagnosis. The dashboard can show near-zero prompt processing while the GPU is processing more than 1,000 prompt tokens per second.

## Symptoms and evidence

On an Apple M5 Max with 128 GiB RAM, running resident Mistral 5 Nano Q8_0/MXFP4, the server was restarted with a 32,768-token continued KV checkpoint interval. The 262,144-token configured context, 12 resident/TG sessions, four PP sessions, 4,096-token graph and active-decode prefill quanta, and polite scheduling were configured.

Several long, initially uncached prompts began prefilling concurrently. Per-request PP averaged roughly 175–190 tok/s because each request shared the available GPU work with other requests and its elapsed time included scheduler waits. Aggregate PP appeared to collapse in the dashboard even while the engine continued processing normally.

The following was measured from 20 read-only requests to `/dashboard/stats` at approximately one-second intervals during continuous prefill on the running server:

| Measurement | Result |
| --- | ---: |
| Elapsed measurement interval | 19.1 s |
| Increase in cumulative `pp_tokens` | 22,528 tokens |
| Actual aggregate PP, counter delta / elapsed time | **1,179.62 tok/s** |
| Dashboard `pp_now`, minimum | 0 tok/s |
| Dashboard `pp_now`, median | **64 tok/s** |
| Dashboard `pp_now`, maximum | 983 tok/s |
| Concurrent requests in the Prefill phase | 4–5 |
| Dashboard `tg_now` throughout this sample | 0 tok/s |

The dashboard's 20 `pp_now` samples in chronological order were:

```text
0, 0, 330, 0, 0, 0, 139, 636, 192, 0,
31, 122, 430, 0, 43, 85, 0, 979, 983, 114
```

An independent 60-second reconstruction from server progress logs measured 1,046.8 aggregate PP tok/s earlier in the same run. Native packed prefill batches measured a median of 1,200.09 tok/s (55 batches; range 1,049.47–1,273.89). The 32K checkpoint interval is functioning, and the observed dashboard values do not establish an inference-kernel throughput regression.

Evidence resides in the local tee log `/private/tmp/ds4-bench-logs/mistral5-nano-20270101-161647-18586.log`, particularly the continuous prefill interval around 16:26 local time. The preceding single-prompt baseline is in `mistral5-nano-20270101-145214-9103.log`. The logs contain request text and should be handled as private data.

## Root cause

- [`dashboard/metrics.h`](../dashboard/metrics.h) defines a 100-bin, 10 ms per bin rolling history covering one second.
- [`dashboard/metrics.inc`](../dashboard/metrics.inc), `dashboard_record_prefill_rate()`, records newly completed progress by spreading a token delta over the elapsed time since the previous progress callback. The distribution is written retrospectively and clipped to the trailing one-second window.
- `dashboard_rate_now()` reads only bins in that trailing one-second window. During a chunk lasting several seconds, the prior measurements expire before the next callback reports progress. A poll taken while the GPU is still computing may therefore observe zero. Once the callback arrives, the earlier browser polls cannot recover their missing samples.
- [`dashboard/routes.inc`](../dashboard/routes.inc) exposes this value as `pp_now`; [`dashboard/performance.inc`](../dashboard/performance.inc) displays it directly in the aggregate tile, throughput table and chart. The cumulative counter `pp_tokens` records real processed tokens and remains useful for elapsed-time comparisons.

This is a regression from the aggregate rate treatment in step 0026.19. Its original goal was valid: a 2,041-token chunk completed in 1.5 seconds must not appear to have processed all 2,041 tokens within one second. The follow-up step 0026.21 restored per-slot measurement visibility. The aggregate sampling gap remains unresolved.

## Expected behavior

- **Aggregate PP Now** should represent a recent measured aggregate rate that remains meaningful during continuous prefill when callbacks are several seconds apart. Once prefill progress has been measured, the display should not drop to zero merely because an active chunk has yet to report its completion.
- Recent rates must use measured elapsed time and actual token progress. During a genuine prefill pause or when PP finishes, the live aggregate should eventually decay to zero on the documented measurement timescale. Before the first measurement, the UI may indicate that the rate is awaiting progress.
- The global total must count each actual uncached token once, including packed multi-session prefill. It must account for shared GPU work and scheduler gaps. Concurrent requests' stale per-slot PP Now values must not be added together to infer live aggregate throughput.
- Preserve distinct per-slot **PP Now** (latest measured progress interval for the current request) and **PP Avg** (uncached tokens divided by elapsed prefill time). Global 5/10/15-minute averages must continue to use cumulative counters over wall time, including idle time. TG measurement must retain its existing semantics.

## Reproduce without model inference

Extend `test_dashboard_rate_windows()` in `ds4_server.c` with simulated continuous prefill: one completed 4,096-token chunk every 3.6 seconds, for several chunks, with dashboard samples every second. Its true average is approximately 1,138 tok/s. Polling two or more seconds after a progress callback currently returns zero PP despite the next chunk being in flight. A test should cover several sampling offsets, not only sampling at callback completion.

The existing one-chunk 2,041-token / 1.5-second test must continue to pass its underlying rate-accuracy requirement. Include packed batches and independently scheduled requests, duplicate-position display/chunk callbacks, request completion, cancellation, and idle periods.

## Proposed correction and validation

Investigate separating the aggregate PP measurement from the existing one-second TG bins. Candidates include a recent elapsed-time PP window long enough to encompass multi-second prefill progress and a measurement of completed prefill work intervals at the scheduler's scalar/native batch boundaries. The latter can distinguish GPU prefill activity from slot waiting. Use actual completed-token counts and elapsed interval duration, maintain freshness, and avoid overcounting overlapping slot intervals or extrapolating unmeasured tokens.

Acceptance criteria:

1. Under simulated continuous 3.6-second chunks, the steady aggregate PP display tracks the known rate across polling offsets, without repeated zero readings or artificial completion spikes. For a fully observed measurement window, aggregate token totals divided by elapsed time agree with ground truth within rounding error.
2. Under a real Nano workload matching the observed long concurrent prefills, use at least a 20-second steady sample and compare the displayed average of PP Now against cumulative counter delta / elapsed time. Target reasonable agreement (within approximately 10% over a sustained window) and eliminate the callback-induced zero/low-rate pattern; record the duration and number of active prefills.
3. Verify accurate idle decay, PP/TG mixed scheduling, cancellation, short and fully cached prompts, and no duplicate token accounting. The current per-slot PP Now/Avg and global TG behavior are retained.
4. Pass the model-free `./ds4_test --server`, dashboard JavaScript syntax checks and `make ds4-server`. Validate the live dashboard on a controlled workload with approval before changing the running server. Package the fix as an individually labeled `tp-patches` step, update its tree/hash pins and pass `python3 tp-patches/maintain.py --offline`.

## Read-only live verification command

Run against a server already serving continuous prefill. It retrieves metrics without submitting inference requests.

```python
import json
import statistics
import time
import urllib.request

samples = []
for _ in range(20):
    with urllib.request.urlopen(
        "http://127.0.0.1:8000/dashboard/stats", timeout=3
    ) as response:
        sample = json.load(response)
    samples.append((sample["sampled_at"], sample["pp_tokens"], sample["pp_now"]))
    time.sleep(1)

elapsed = samples[-1][0] - samples[0][0]
tokens = samples[-1][1] - samples[0][1]
rates = [sample[2] for sample in samples]
print("Elapsed seconds:", round(elapsed, 2))
print("Aggregate PP from counters:", round(tokens / elapsed, 2))
print("PP Now min/median/max:", min(rates), statistics.median(rates), max(rates))
print("PP Now samples:", rates)
```
