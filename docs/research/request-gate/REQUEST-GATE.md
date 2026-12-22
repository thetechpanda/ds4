# Request admission gate for the DS4 HTTP server

*Development guideline and builder brief · 9 December 2026*

[Multiple sessions](../../SERVER.md#multiple-sessions) ·
[`struct server`](../../../ds4_server.c#L10971) ·
[`enqueue`](../../../ds4_server.c#L17560) ·
[`client_main`](../../../ds4_server.c#L17956) ·
[scheduler group `ds4-server-scheduler:2345fa`](../../../minispec/changes/2345fa_ds4-server-scheduler/index.md)

## 0. Mission

Add one server-side admission gate that measures live in-flight request
occupancy and stops admitting new generation requests past a configured bound.
The bound is configured by `DS4_MAX_REQUEST_GATE`, the reaction by
`DS4_MAX_REQUEST_GATE_POLICY` (`reject`, `delay`, `silent`). The gate is
entirely inside `ds4_server.c`: no engine, Metal, CUDA, ROCm, SSD-streaming,
distributed, scheduler, KV-cache, or checkpoint code changes. A request occupies
the gate from the moment it passes HTTP and JSON validation until its turn ends
(prompt processing → token generation → the final token and the response body
is fully written).

The gate is an admission control, not a scheduler. The scheduler decides *which*
resident slot runs *what* and in what phase. The gate decides *whether a request
may enter the building at all*. Keep those two concepts separate in code, in
naming, and in logs. Do not touch `max_decode_sessions`,
`max_prefill_sessions`, `dispatch_jobs_locked`, or the prefill-phase machinery.

Occupancy is **observed live**, never estimated: the counter is the number of
admitted-and-not-yet-released requests, mutated under one mutex at two points
(admission, release). No sampling, no timers, no background thread.

## 1. Naming and configuration contract

| Variable | Values | Default | Meaning |
| --- | --- | --- | --- |
| `DS4_MAX_REQUEST_GATE` | integer `1..slot_count` | unset = gate disabled | Maximum simultaneously admitted generation requests. |
| `DS4_MAX_REQUEST_GATE_POLICY` | `reject` \| `delay` \| `silent` | `delay` | What happens to a request that arrives at the bound. |

Rules, following the existing server-environment conventions:

- **Read once at startup**, in the block that already reads
  [`DS4_CONCURRENT_TG` / `DS4_CONCURRENT_PP`](../../../ds4_server.c#L18609).
  Store the parsed value and the parsed policy on `struct server`. Never call
  `getenv()` on the request path.
- **Clamp the bound** with
  [`server_bounded_env(value, fallback, cfg.batched_sessions)`](../../../ds4_server.c#L13970)
  exactly like the two concurrency caps: values below 1 become 1, values above
  the resident session count clamp to it. Document in `docs/SERVER.md` that the
  gate is silently clamped to one through the resident session count, which is
  the same contract the docs already state for both concurrency caps.
- **Unset or empty means disabled**, not "1". A disabled gate must cost one
  atomic load on the request path and nothing else. Do not make `0` mean
  disabled: `server_bounded_env` floors at 1, so use a separate
  `gate_enabled` flag derived from "the variable was present and non-empty".
- **Invalid policy is a startup failure**, not a silent fallback. Follow
  [`DS4_EMBEDDING_INPUT_CAP`](../../../ds4_server.c#L18618): log
  `ds4-server: DS4_MAX_REQUEST_GATE_POLICY must be reject, delay, or silent`
  with `DS4_LOG_ERROR` and return `2` from `main`. A typo that silently
  turns a rejecting gate into a hanging one is the failure mode to prevent.
  This deliberately differs from
  [`server_scheduler_from_env`](../../../ds4_server.c#L13983), which falls back
  silently: a scheduler typo degrades speed, a gate typo changes availability
  semantics.
- **Keep the parsers outside `main`.** `main` and its `getenv` block sit behind
  [`#ifndef DS4_SERVER_TEST`](../../../ds4_server.c#L18570), so anything declared
  there is invisible to `./ds4_test --server`. Write the bound parser and the
  policy parser as pure functions above that guard, and let `main` only map
  their failure to `exit(2)`. This is what makes §5's configuration rows
  unit-testable at all.
- **Invalid bound is also a startup failure** when the value is present and is
  not a valid integer (`DS4_MAX_REQUEST_GATE=abc` must not read as "disabled").
  `server_bounded_env` silently ignores unparseable input, so gate parsing must
  validate first and clamp second.
- **The gate is active in non-batched mode too**, where `slot_count == 1`
  clamps the bound to 1 and the gate serializes requests at the HTTP boundary.
  This is a feature (one request at a time, second client gets `429`), and it
  must be tested, not assumed.
- **Startup log**, in the
  [batched-mode summary](../../../ds4_server.c#L18786) and in an equivalent
  non-batched line: `ds4-server: request gate limit=%d policy=%s
  resident_sessions=%d`. Log it whenever the gate is enabled, batched mode or
  not.

## 2. Definitions (the parts the brief left open)

**Counts as a gated request.** `POST` to `/v1/chat/completions`,
`/v1/responses`, `/v1/completions`, `/v1/messages` — the four generation
endpoints — after JSON parsing and after the
[`request_exceeds_context`](../../../ds4_server.c#L18048) check. A malformed
request, an over-context request, an unknown endpoint, `OPTIONS`, `GET
/v1/models*`, and every `/dashboard*` route consume no gate slot: they answer
directly in `client_main` and never become a job. Gating them would let a
dashboard poll starve a generation request.

**Does not count.** `/v1/embeddings` (`REQ_EMBEDDING`). Embeddings do not
allocate a resident KV session and are bounded by
`DS4_EMBEDDING_MAX_BATCH` and their own
[metrics thread](../../../ds4_server.c#L11101). Gate them in a later change if
real deployments show embedding traffic starving generation; for now the
non-goal is explicit and stated in `docs/SERVER.md`.

**Occupancy window.** Admission is the instant the gate grants the request,
immediately before [`enqueue`](../../../ds4_server.c#L18061). Release is the
instant the job is completed — the same point as
[`job_complete`](../../../ds4_server.c#L11220), which is reached after the
response body is fully written and the turn is over. Both the prefill phase and
the decode phase are inside the window. The window also covers a request parked
in the resident-slot queue: a job in `s->head` is admitted and occupies a slot.

**Release is exactly-once.** `job_complete` has four call sites —
[`worker_main`](../../../ds4_server.c#L17604),
[`slot_worker_main`](../../../ds4_server.c#L17634),
[`server_cancel_job`](../../../ds4_server.c#L17936), and a
[test site](../../../ds4_server.c#L26606). A release that runs twice leaks the
bound downward and, once the counter underflows, the gate silently stops
blocking forever. Guard release with an `admitted` flag owned by the job and
set at admission: release only when the flag flips true→false under `j->mu`,
and have the gate accounting happen inside that flip. Do not scatter
`gate_release()` calls at the four sites; make `job_complete` (or a wrapper it
calls) the single owner.

**Release ordering vs. slot release.** `slot_worker_main` marks the job done
*before* it clears `slot->busy` and calls `dispatch_jobs_locked`. Releasing the
gate at `job_complete` therefore admits one request that will briefly queue on a
slot that is still marked busy. That is correct and intended: the gate bounds
*requests in the building*, the slot router bounds *work per GPU turn*. Do not
"fix" this by moving the release after `slot->busy = false` — that path is
inside `s->mu` and puts a second condition variable in the slot rotation loop.

## 3. Policy semantics

| Policy | At the bound | Client-visible | Server-visible |
| --- | --- | --- | --- |
| `reject` | Answer immediately, no queueing, no occupancy. | `429` + `Retry-After` + JSON error. | One `DS4_LOG_WARNING` line. |
| `delay` (default) | Wait for a release, then admit. | Queue progress text while waiting (streaming only, see below). | One `DS4_LOG_PREFILL` line on entry to the queue, one per progress step, one on admission. |
| `silent` | Wait for a release, then admit. | Nothing at all until the real response. | Same log lines as `delay`. |

`delay` and `silent` are the same kernel — a bounded, interruptible wait for a
release — with one difference: `delay` talks, `silent` does not. Implement them
as one code path and one boolean, not two loops.

### 3.1 `reject` → 429

- Add `429` to the reason map in
  [`http_response`](../../../ds4_server.c#L7656). It has no entry today, so a
  raw `429` currently renders as `HTTP/1.1 429 Error`.
- `http_error` hardcodes `"type":"invalid_request_error"`, which is wrong for a
  429. Add a sibling helper that emits
  `{"error":{"message":...,"type":"rate_limit_error","code":"request_gate_full"}}`
  for OpenAI-shaped requests and
  `{"type":"error","error":{"type":"rate_limit_error","message":...}}` for
  `API_ANTHROPIC`, mirroring the API-aware split already in
  [`sse_error_event`](../../../ds4_server.c#L7756). The gate runs after parsing,
  so `req.api` is known; use it.
- Message text names the bound and the live occupancy, e.g.
  `server is at the request limit (4/4 in flight); retry later`. No client
  identifiers, no prompt content.
- Send `Retry-After: N` seconds. Derive `N` from the dashboard's own
  completed-request history (the same `dashboard_completed` ring that
  [`/dashboard/stats`](../../../dashboard/routes.inc#L12) reads) as
  `ceil(queue_depth × mean_request_seconds)`, clamped to `1..60`, with a
  documented fallback of `5` when history is empty. A fabricated constant is
  acceptable; a fabricated measurement is not.
- A rejected request must leave **zero** trace in occupancy. Assert this in a
  unit test.

### 3.2 `delay` → talk while waiting

The server already has the exact precedent: the prefill
[keepalive](../../../ds4_server.c#L14494) writes SSE headers ahead of generation
and then emits a `:` comment line every 5 seconds, which SSE clients ignore.
Reuse that shape; do not invent a new framing.

- **Streaming requests (`stream: true`).** At the moment the gate decides to
  queue, send `sse_headers()` from the client thread, then emit a comment line
  on entry and on every state change:
  `: ds4-server queued req=N position=P running=R limit=L\n\n`, then
  `: ds4-server advancing req=N position=P-1\n\n` as the queue drains, then
  `: ds4-server running req=N\n\n` at admission. Emit at most one line per
  second, and at least one every 5 seconds while parked, on the same cadence as
  the prefill keepalive.
  **This is the one place the patch must touch the generation path.** The
  worker writes SSE headers at
  [line 16185](../../../ds4_server.c#L16185) only when
  `progress.headers_sent` is false. If the gate already sent them, the worker
  must not send them again — that is a duplicate status line, and every client
  sees a corrupt stream. Carry a `gate_headers_sent` flag on `job` and seed
  `progress.headers_sent` from it at the single point where `progress` is
  initialized. Keep the flag on the job, not on the request, because the request
  struct is freed by the client thread and copied into the job.
- **Non-streaming requests.** There is no legal way to send progress text inside
  a response that has not started: partial body bytes before `Content-Length`
  break the protocol, and a chunked response changes the response shape for
  clients that did not ask for a stream. So `delay` on a non-streaming request
  is server-log-only, plus a `X-Ds4-Queue-Wait-Ms: N` response header on the
  eventual response. State this in `docs/SERVER.md` in one sentence: with
  `delay`, queue progress is visible to streaming clients and to the server
  log; non-streaming clients see only the final response plus the header.
  Do not "improve" this by inventing a partial-write hack.
- **Queue position** is the count of jobs ahead of this request in admission
  order, computed under `s->mu` at emit time. The gate queue is admission-ordered
  and the slot router is affinity-ordered
  ([`dispatch_jobs_locked`](../../../ds4_server.c#L17496) picks by KV-reuse
  score, FIFO only among jobs that can run now), so position is an estimate and
  must be logged as a position, never as a time. Never promise an ETA to a
  client.

### 3.3 `silent` → hang

- No bytes at all: no headers, no body, no comment lines. The connection is
  simply not answered until a slot frees.
- The socket is already nonblocking at
  [`set_client_socket_nonblocking`](../../../ds4_server.c#L18052); keep it that
  way, and make sure the gate does not install a send timeout on the waiting
  path.
- `silent` is the policy that hides outages. Document it as an operator tool
  for burst smoothing, not a default, and note that clients with an idle
  timeout will see a connection failure rather than a queue.

### 3.4 The wait loop (all three policies share this)

The wait must be interruptible by all four of these, and each has a distinct
outcome:

| Trigger | Outcome |
| --- | --- |
| A slot releases | Admit: take occupancy, enqueue, continue as today. |
| Client disconnects | Close the connection, emit nothing, occupancy unchanged. |
| Server shutdown (`s->stopping` / `g_stop_requested`) | `503 "server shutting down"`, matching the existing [`enqueue` failure path](../../../ds4_server.c#L18061). |
| `delay` SSE write fails | Treat as disconnect: drop the request, occupancy unchanged. |

Use the existing disconnect primitive
[`client_socket_disconnected`](../../../ds4_server.c#L17867) with the same
100 ms `pthread_cond_timedwait` cadence as
[`wait_for_job_or_disconnect`](../../../ds4_server.c#L17939). A gated request is
**not yet a job**, so `server_cancel_job` does not apply and cannot be reused:
the gate loop owns its own disconnect polling. A client that disconnects while
gated must leave zero occupancy — test it.

Do not hold a mutex across the wait. The gate's condition variable must be its
own (`gate_cv` on `struct server`), not `s->cv`: `s->cv` is the worker/slot job
availability signal, and broadcasting it on every release would wake every slot
worker for a request that is not enqueued yet. Lock order to enforce and
comment: `mu → gate_mu`, never `gate_mu → mu`, and never take `gate_mu` while
holding `model_mu`, `inference_mu`, `tool_mu`, `kv_mu`, or a job's `j->mu`.
Release broadcasts happen on the release path already taken under `s->mu`
(in `slot_worker_main` / `worker_main`), so reuse that critical section — do not
add a third mutex to the decode loop.

## 4. Shape of the implementation

Target: one small self-contained section in `ds4_server.c`, roughly 120–200
added lines plus tests. Concretely:

1. `typedef enum { GATE_REJECT, GATE_DELAY, GATE_SILENT } server_gate_policy;`
   and a strict parser returning a sentinel for invalid input. Both parsers
   (bound and policy) live **above** the
   [`#ifndef DS4_SERVER_TEST`](../../../ds4_server.c#L18570) guard so the
   `--server` test build can call them directly.
2. Fields on [`struct server`](../../../ds4_server.c#L10971), all protected by
   the existing `s->mu`: `bool gate_enabled; int gate_limit; int
   gate_in_flight; server_gate_policy gate_policy;` plus
   `pthread_cond_t gate_cv;` and counters `gate_rejected`, `gate_waited`,
   `gate_max_wait_ms` for the dashboard.
3. `static bool gate_admit(server *s, job *j, int fd, const request *req)` —
   returns true when occupancy was taken. Under `s->mu`: disabled → true.
   `gate_in_flight < gate_limit` → take and return true. `reject` → return
   false. `delay`/`silent` → timed-wait loop on the table in §3.4.
4. `static void gate_release(server *s)` — decrement under `s->mu`, broadcast
   `gate_cv`. Called from the single guarded flip described in §2.
5. One call site for admission: in
   [`client_main`](../../../ds4_server.c#L17956), after the context check and
   before `enqueue`. The existing `503` on `enqueue` failure must release the
   occupancy it just took — this is the leak most likely to be missed.
6. One dashboard addition in
   [`/dashboard/stats`](../../../dashboard/routes.inc#L12): `gate_limit`,
   `gate_in_flight`, `gate_waiting`, `gate_rejected`, `gate_max_wait_ms`,
   using the same `dashboard_number` helper and the same mutex discipline
   already in that route.

Non-goals for this patch, stated so nobody adds them: priority classes,
per-API-key or per-IP fairness, request preemption, a wait timeout that turns
`delay` into a 429, a queue-size cap, gate-aware prefill/slot scheduling,
gating embeddings, gating `/dashboard`, dynamic reconfiguration via SIGHUP,
per-endpoint bounds.

## 5. Edge cases to resolve in code and prove in tests

| Case | Required behaviour |
| --- | --- |
| Gate disabled | One atomic check on the path; byte-identical responses to today. |
| `slot_count == 1`, gate `1` | Second concurrent request gets the policy outcome. |
| Client disconnects while gated | No occupancy, no response bytes, socket closed. |
| Client disconnects after admission | Existing cancellation path; occupancy released exactly once. |
| Shutdown while gated | `503`, and the gate loop wakes on `stopping` (broadcast `gate_cv` in the shutdown sequence next to the existing [`clients_cv` broadcast](../../../ds4_server.c#L18908)). |
| `enqueue` fails after admission | Release, then `503`. |
| `reject` under a burst | Zero occupancy change, and the 429 body parses as JSON for both API shapes. |
| SSE headers already sent by the gate | Worker must not send headers again. |
| `delay` streaming, queue drains | At least one comment line per state change, ≤1/s, plus admission line. |
| Two releases wake two waiters | Both admit and both take occupancy; no lost wakeup, no double-take. |
| Counter underflow | Impossible by construction; assert `gate_in_flight >= 0` on every release. |
| Malformed/over-context request at a full gate | Answers 400 / context-length error, no occupancy. |
| `DS4_MAX_REQUEST_GATE=0` / negative / huge | 1, 1, `slot_count` (clamped, logged). |
| `DS4_MAX_REQUEST_GATE=abc`, `..._POLICY=hungry` | Startup fails with exit 2 and a clear message. |

## 6. Verification

All of §5 that can be unit-tested must be a `DS4_SERVER_TEST` test in
`ds4_server.c`, using the local [`TEST_ASSERT`](../../../ds4_server.c#L18958)
macro and the existing socketpair-based harness pattern used by the
[context-length error test](../../../ds4_server.c#L21005). Register nothing new
in `tests/ds4_test.c`: `--server` already runs
[`test_server_unit_group`](../../../tests/ds4_test.c#L7385).

```sh
make clean && tests/ci_gate.sh          # PR gate: warning-free build + --server
./ds4_test --server                     # the fast loop for this change
```

Then live checks against a real server, with the model and backend recorded in
the notes (the gate is server-only, so a small GGUF and any backend is enough;
the CI gate needs no model at all):

```sh
# reject: gate 1, two concurrent requests, expect one 200 and one 429
DS4_MAX_REQUEST_GATE=1 DS4_MAX_REQUEST_GATE_POLICY=reject \
  ./ds4-server -m ds4flash.gguf --ctx 4096 --batched-session 2 &
for i in 1 2; do
  curl -s -D - -o /dev/null -w 'code=%{http_code}\n' \
    -X POST localhost:8000/v1/chat/completions \
    -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"count to 200"}]}' &
done; wait
```

Capture raw bytes for the streaming checks (`curl --no-buffer ... > capture.txt`)
so the header and event framing can be grepped, not inferred from a client SDK.

- `reject`: the 429 carries `Retry-After`, a JSON body with
  `type: rate_limit_error`, and the startup log shows the gate line.
- `delay` + `stream: true`: the stream begins with `:` comment lines, contains
  exactly one `HTTP/1.1 200 OK` status line, and ends with exactly one
  `data: [DONE]`. Grep the raw capture for a second status line — that is the
  regression this patch is most likely to create.
- `delay` + non-streaming: response is byte-identical to the ungated server
  apart from `X-Ds4-Queue-Wait-Ms`.
- `silent`: no bytes until release, then a normal response; `curl` disconnect
  mid-wait leaves occupancy at 0 on `/dashboard/stats`.
- Gate disabled: `/dashboard/stats` reports no gate fields and responses match
  the pre-patch baseline.

Speed and backend non-regression, per [`AGENT.md`](../../../AGENT.md) and
[`CONTRIBUTING.md`](../../../CONTRIBUTING.md): the gate adds no work to the
decode loop, so prove it. Run one before/after
`ds4-bench` CSV pair on the same machine and quant and compare `prefill_tps`
and `gen_tps` with the gate **disabled**; a delta beyond noise means the
accounting leaked into the hot path. Confirm the SSD-streaming, CUDA, and
distributed paths are untouched by inspection (`git diff --stat` must show
`ds4_server.c`, `dashboard/routes.inc`, `docs/SERVER.md`, and tests only), and
ask the user before running anything on the CUDA machine.

## 7. Documentation

- `docs/SERVER.md`, inside
  [Multiple sessions](../../SERVER.md#multiple-sessions): the two variables,
  the clamp rule, the three policies, the streaming-vs-non-streaming
  visibility rule, the embeddings exemption, `silent` as an operator tool, and
  the `429`/`Retry-After` shape. Match the existing terse voice.
- `ds4-server --help`: add the two variables where the server options are
  listed ([`ds4_help.c:355`](../../../ds4_help.c#L355)).
- `QA_BEFORE_RELEASES.md`: add a short live-server section for the three
  policies if that file has a server-concurrency section at the time of the
  change; it does not today, so add it under the closest server heading.
- `docs/SERVER.md` line 154–170 currently explains both concurrency caps; the
  gate paragraph goes right after it so the three knobs read together.

## 8. Definition of done

1. `make clean && tests/ci_gate.sh` passes: warning-free build on macOS, and
   `./ds4_test --server` green with the new tests.
2. Every row of §5 has a test or a documented live transcript.
3. `git diff --stat` touches `ds4_server.c`, `dashboard/routes.inc`,
   `docs/SERVER.md`, `ds4_help.c`, and tests. Nothing under `metal/`, `rocm/`,
   `cuda/`, `ds4.c`, `ds4_distributed.c`, `ds4_tp.c`.
4. `ds4-bench` before/after with the gate disabled shows no `prefill_tps` or
   `gen_tps` regression beyond run-to-run noise.
5. `docs/SERVER.md` and `--help` describe the gate as implemented, including
   the non-streaming `delay` limitation and the embeddings exemption.
6. Comments sit beside the implementation (occupancy window, lock order,
   exactly-once release, the `gate_headers_sent` handshake with the worker) per
   `AGENT.md`; no separate design document is added beyond this file.

## 9. Ledger mapping

Track this as change `09` of the existing group
[`ds4-server-scheduler:2345fa`](../../../minispec/changes/2345fa_ds4-server-scheduler/index.md)
(01–08 are archived). Scenarios, each with a `WHEN`/`THEN` pair:

1. *Bound reached, reject* — 429 with `Retry-After` and no occupancy change.
2. *Bound reached, delay, streaming* — comment lines while queued, one status
   line, one `[DONE]`.
3. *Bound reached, silent* — no bytes until a release, then a normal response.
4. *Client leaves while queued* — no occupancy, no response.
5. *Gate unset* — behaviour and bytes unchanged from the pre-patch server.
6. *Invalid configuration* — startup fails with exit 2 and a precise message.

Tasks, each with outcome / implementation / verification:

1. Parse and validate both variables at startup; fields on `struct server`;
   startup log line. Verification: unit tests for clamping and both invalid
   forms, exit 2.
2. Occupancy counter with admit/release under `s->mu`, exactly-once release via
   the guarded job flag, `gate_cv`. Verification: unit tests for admit, release,
   underflow assertion, enqueue-failure release.
3. `reject` path: 429 reason mapping, API-aware error body, `Retry-After`,
   `http_error` sibling. Verification: socketpair tests for both API shapes.
4. `delay`/`silent` wait loop with disconnect, shutdown, and SSE-write
   failure outcomes; `gate_headers_sent` handshake with the worker's
   header check. Verification: streaming capture test asserting one status
   line and the comment sequence.
5. Dashboard fields and docs/`--help`/QA updates. Verification: `/dashboard/stats`
   JSON shape test, docs reviewed against behaviour.

## 10. Decisions that need a human, with recommended defaults

These are the places the original brief is genuinely open. Proceed with the
recommendation and record the choice in the change notes; do not block on them.

1. **Embeddings exempt?** Recommended: yes, exempt in this patch.
2. **Gate active in non-batched mode?** Recommended: yes; `slot_count == 1`
   clamps to 1 and serializes.
3. **Invalid policy: fail startup or fall back to `delay`?** Recommended: fail
   with exit 2.
4. **`Retry-After` derivation:** estimate from completed-request history,
   clamped `1..60`, fallback 5. Recommended over a fixed constant.
5. **`delay` progress for non-streaming clients:** log-only plus
   `X-Ds4-Queue-Wait-Ms`. Recommended, because there is no protocol-legal way
   to stream progress into a non-streaming response.
6. **Should `delay` gain a max-wait that degrades to 429?** Recommended: not in
   this patch; it is a second policy knob and belongs in its own change if
   operators ask for it.
