# Serving Models

[README](../README.md) | [Client setup](CLIENTS.md)

## Start locally

```sh
./ds4-server --ctx 32768
```

The default address is `http://127.0.0.1:8000`. Use `--host 0.0.0.0` to listen
on other interfaces. Restrict access to trusted clients; for an Internet-facing
deployment, put authentication and TLS in front of the server.

`--cors` enables browser cross-origin headers. It does not change the listening
address or provide access control.

The selected build chooses the backend. Pass `-m FILE` for an explicit model.
Use `--chdir /path/to/ds4` when starting outside the project directory so
relative runtime files such as Metal kernels can be found.

## APIs

| Endpoint | Use |
| --- | --- |
| `GET /v1/models` | Loaded model information |
| `POST /v1/chat/completions` | OpenAI-style chat |
| `POST /v1/responses` | Responses-style requests and continuations |
| `POST /v1/completions` | Text completions |
| `POST /v1/embeddings` | Native token-mean vectors for cosine retrieval |
| `POST /v1/messages` | Anthropic-style messages |

The Flash and PRO names accepted by the model endpoints are compatibility
aliases, not separate loaded models. The GGUF passed at startup selects the model.

### Embeddings

`/v1/embeddings` accepts a nonempty string or an array of up to 64 nonempty
strings in `input`. It returns float vectors in the OpenAI embedding response
shape, with an index for each input and prompt-token usage. Use the embedding
model ID returned by `GET /v1/models` as `model` (or omit `model`); generation
model aliases are not accepted for this endpoint. `encoding_format` can be
`float` (the default; `data[i].embedding` is a JSON array of numbers) or
`base64` (`data[i].embedding` is the vector as base64-encoded little-endian
float32 bytes, the form the official OpenAI SDK requests by default);
`dimensions` cannot be changed. Each input is limited to **8192 tokens** by
default and must also fit the server context. Set `DS4_EMBEDDING_INPUT_CAP`
before starting the server to override the per-input cap (positive integer;
invalid values fail startup). The effective limit is the smaller of this cap
and the server context. Oversized inputs return HTTP 400 without truncation;
the cap applies separately to each input in a batch.

The vector is the L2-normalized mean of the model's input token embedding rows.
Its dimension is `ds4_engine_embd_dim` for the loaded GGUF. It is a deterministic
lexical retrieval baseline, not a sentence encoder trained to align questions
and passages. Measure retrieval quality on your corpus before relying on it for
semantic search. Use cosine similarity and the same embedding model ID when
indexing documents and embedding queries. All input tokens contribute to the
mean; vector width is not an input-token cutoff. Longer inputs can dilute a
short passage's contribution, so the token cap does not guarantee retrieval
quality. At 2560 dimensions, each vector uses 10,240 bytes as float32 or 13,656
bytes as base64, excluding JSON overhead, regardless of input length.
See [the embedding evaluation protocol](EMBEDDING_EVALUATION.md) for cap-boundary,
tail-contribution and retrieval-quality tests before selecting a chunk size.

The ID is `ds4-token-mean-v1-<SHA-256 of the complete model GGUF>_<mode>_<vision>`.
Mode is `base`, `mtp`, or `spark_specN`; vision is `vision` or `novision`.
The server reads the complete model file in a background thread after it starts
listening. Chat requests can run while this scan proceeds; the embedding model
appears in `GET /v1/models` when the hash is ready. Until then,
`POST /v1/embeddings` returns HTTP 503. The scan uses a 1 MiB buffer, not a
whole-file memory allocation. Set `DS4_DISABLE_EMBEDDINGS=1` before starting
the server to skip this scan, omit the embedding model from `/v1/models`,
and disable `/v1/embeddings` (HTTP 404). Embedding requests use the normal job
queue and available session workers, including `--batched-session` concurrency. They do
not modify a slot's KV checkpoint. The server logs embedding throughput once
per active second: completed requests, vectors, tokens, active jobs, and rates
per second. It does not log every embedding request separately.

```sh
curl http://127.0.0.1:8000/v1/embeddings \
  -H 'Content-Type: application/json' \
  -d '{"input":["document text","query text"]}'
```

```sh
curl http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"Explain Redis streams."}],"stream":true}'
```

Chat, Responses, and Anthropic support tools and SSE streaming. Reasoning is
returned separately from visible text in each API's native form. Standard
sampling and output-budget fields are supported; explicit request parameters
take precedence over defaults.

With DeepSeek, `/v1/responses` streams function arguments as the model
writes them. A client can show a long file write immediately by appending
each `response.function_call_arguments.delta` to the item with the matching
`output_index`. Wait for a completed `response.output_item.done` before
running the tool. A truncated call can have deltas and never finish.
The server also sends an SSE comment every five seconds during quiet
stretches of generation, for instance when reasoning is hidden.

DeepSeek and Mistral 5 default to temperature 1 and top-p 1. The default
`min_p` is 0.05 for DeepSeek and 0.005 for Mistral 5.
For DeepSeek, thinking is on by default. `reasoning_effort=max` selects Think
Max only with sufficient context; otherwise it falls back to normal thinking.
`xhigh` maps to normal thinking, not Think Max. Use `think:false`, a disabled
thinking object, or a non-thinking model alias for direct answers.

## Multiple sessions

```sh
./ds4-server --ctx 4096 --batched-session 4
```

Without `--batched-session`, there is one resident session. With it, the server
preallocates independent KV states and queues requests when all slots are busy.
Choose context and slot count together: a context that fits once may not fit
four times. Idle slots can be cached before reuse; active requests are not evicted.

Where the model supports it, the slots share one prefill workspace instead of
each keeping its own, so an extra slot costs only its caches. That matters most
for Qwen3.8 Flash Next, whose transients are sized by the prefill chunk rather
than by the context: at the default chunk they run to several GiB per session.
The startup line reports both figures.

| Backend/model | Decode execution |
| --- | --- |
| Metal, resident Flash | Native shared-expert/QKV batching where supported |
| Metal, resident V4.1 Flash | Native decoding for 2-8 sessions |
| Metal RDMA TP, V4.1 Flash | Native decoding for 3-8 sessions; ordered fallback for two |
| Metal SSD streaming, V4.1 Flash | Ordered fallback |
| Metal, GLM 5.2 | Ordered fallback |
| Metal, GLM 5.3 | Native batching through 2051 visible tokens; ordered fallback afterward |
| Metal, Qwen3.8 Flash Next with resident weights | Native batching of the shared work; recurrent state, caches and PLE history stay per session |
| CUDA, supported multi-GPU Flash TP layout | Native grouped decode and mixed prefill/decode |
| Metal, Qwen3.8 Flash Next with SSD expert streaming | Ordered fallback with per-session streaming workspaces |
| Single-GPU CUDA, including Spark | Ordered fallback |

Fallback executes the rows separately. It provides concurrency and scheduling
fairness, not the aggregate speedup of native batching. Native grouping may
change floating-point reduction order slightly. V4.1 sessions containing images
use the ordered fallback.

Long prefills yield to active decoders in bounded intervals, normally 128
tokens. `--mixed-prefill-quantum N` changes that interval for testing. While
nothing is decoding, a V4.1 slot prefills in the engine's own chunk.

Set `DS4_SCHEDULER=exclusive` with `--batched-session` to experiment with
separate decode and prefill phases. Requests in the active phase share model
turns, and prefills use the idle prefill quantum. Set
`DS4_SCHDULER_EXCLUSIVE_MS` to configure how long prefill can wait behind
decode. The default is 1500 milliseconds. A value of 0 gives prefill priority
immediately. When the wait expires, the scheduler finishes the current decode
batch and lets prefill take over. Exclusive lets decode run during gaps
when no prefill is ready, and the next ready slice keeps its priority.
Set `DS4_SCHEDULER=polite` to give a waiting
prefill priority as soon as the current decode batch finishes. Decode
resumes once the prefill group drains. While decodes are active, the
prefill quantum is capped by `DS4_ACTIVE_DECODE_PREFILL_QUANTUM`
(default 1024, accepted 256-4096), and each prefill chunk yields the
model to the decode worker for `DS4_PREFILL_DECODE_GRACE_MS` (default
250, accepted 0-1000; 0 disables the yield), released early if every
active decode finishes. With no active decodes the engine's own prefill
cap applies. Long prefills can create bounded gaps in a token stream.
Decode progress and batch-summary tokens-per-second figures are
wall-clock: they include prefill pauses. Every `decode batches` line
reports the in-window prefill-pause seconds as `paused_s`; while decode
is parked for a prefill phase the summary emits a zero-batch line
(`decode batches requests=[] batches=0 paused_s=X.XXX`) at most once per
second covering the parked interval. Prefill progress lines are emitted
during long chunks at regular intervals, at most one per 512 tokens, not
only at chunk completion.

With `--batched-session`, `DS4_CONCURRENT_TG` defaults to four sessions
per decode batch. When the cap is below the resident slot count,
the scheduler keeps the selected group for up to four decode steps and then
rotates to the next ready slots. Set `DS4_TG_CHUNK_STEPS` to a positive number
to change the chunk size. A value of `1` rotates after every batch. A group
yields early if all its sessions are unready after the decode coalescing wait.
An MTP step can accept more than one token. The scheduler still checks for
prefill at every batch boundary.

`DS4_CONCURRENT_PP` defaults to four admitted prompts. Each prompt retains
its admission through all prefill chunks until it enters generation or exits.
Waiting prompts become eligible when an admission is released. With a limit of
`1`, one prompt is prefilled to completion before another can proceed.
`DS4_PP_CHUNK_STEPS=4` (the default) controls rotation of GPU turns among the
admitted prompts; `1` rotates after every turn. These settings apply in all
scheduler modes.

Both concurrency caps are silently clamped from one through the resident
slot count. Both chunk sizes are silently clamped from one through one
less than the resident slot count, with a minimum of one. Resident KV
memory is sized by `--batched-session` and `--ctx`.

`DS4_MAX_REQUEST_GATE=N` caps concurrent in-flight generation requests
(chat, responses, completions, and messages; `/v1/embeddings` is exempt)
and is clamped from one to the resident slot count. An invalid value
fails startup with exit code 2. `DS4_MAX_REQUEST_GATE_POLICY` selects
what a request at the cap does: `reject` (the default), `delay`, or
`silent`. With `reject` the request gets `429 Too Many Requests` with a
`Retry-After` derived from recent completed-request durations and an
API-aware JSON body (`rate_limit_error`, code `request_gate_full` for
OpenAI and the mirrored shape for Anthropic). With `delay`, a streaming
request is answered with the SSE `200` headers and `:` comment
keepalives, including an estimated queue position, while it waits, and
a non-streaming request waits server-side; the wait shows in the server
log and the dashboard only, with no queue-wait response header. With
`silent`, the request sends no client-visible bytes until a slot frees.
`/dashboard/stats` reports the gate counters while the gate is enabled
and omits them when it is not.

Batched server logs use `req=N` for the request and `slot=N` for its
resident session. The request ID also identifies the request in `--trace`.
Queue messages show whether it is waiting for a slot or a prefill turn.
Set `DS4_SERVER_BATCH_LOG=1` for a once-per-second decode summary with
request IDs, batch count, maximum batch size, average batch time, and the
in-window prefill-pause seconds (`paused_s`).
An unset or empty value disables batch logging. When enabled, failed
batches are logged immediately.

When prefills contend in either mode, the scheduler divides the turn budget
among ready requests and rotates through them. With Qwen's prefill chunk set
to 1024, four waiting text prefills each advance by up to 256 tokens per turn.
A lone request gets its full turn. Shared turns usually have a floor of 256
tokens (1024 for GLM 5.3) and may run longer to process an image whole. Smaller
turns make progress steadier and can cost aggregate prefill throughput.

Session-batched serving uses ordinary target decoding, except Qwen3.8 on
Metal, where `--mtp` also batches speculative decoding with resident weights
and uses ordered speculative cycles with SSD expert streaming. Its
`--mtp-exact-sampling` mode uses ordinary batches for nonzero-temperature
requests. Other models do not use MTP/DSpark while session batching is active.
For the eight-L40S example, see [CUDA GPUs](CUDA_MULTI_GPU.md#serve-multiple-users).

## Images

For Qwen4-35B-A3B, start `ds4-server` with either the Q4 or the BF16 GGUF.
The server loads the built-in encoder at startup. For models with a
separate encoder, pass the matching `--vision FILE` as described in the
[model guide](MODELS.md#vision).

OpenAI chat and Responses accept inline PNG/JPEG data URIs. Anthropic accepts
base64 image sources. Remote URLs and server-side file paths are rejected.
Image blocks preserve their order. A request can contain up to 256 images
and the HTTP body can be at most 64 MiB, including base64 overhead.

With DeepSeek V4.1 you can keep sending the complete conversation after
each tool call. If the text and images match a live prefix, the server skips
the vision encoder for those images. On two Macs it also skips copying their
rows to the second Mac. Changing an earlier image, even to another of the
same size, invalidates that prefix.

For replays the server also keeps a separate cache of image embeddings.
It grows on demand up to 1/128 of physical memory, with a minimum budget
of 128 MiB and a maximum of 1 GiB. Live prefix reuse still works if images
fall out of this cache. For streaming V4.1 requests the server sends
keepalives between images during long encoding runs.

Requests over the image limit fail by default; agent loops that accumulate
a screenshot per tool round can instead set the environment variable
`DS4_VISION_KEEP_IMAGES=N` (1 <= N <= 1024) to opt into
auto-reduction: the server keeps the last N images of the history and serves
the request, replacing each dropped image sentinel in the transcript with a
fixed text note.

## Disk KV cache

Disk caching saves useful prefixes across slot reuse and server restarts:

```sh
./ds4-server --ctx 100000 \
  --kv-disk-dir /tmp/ds4-kv --kv-disk-space-mb 8192
```

Clients can resend complete conversation histories. The server first tries
the live token prefix, then compatible rendered-text prefixes from disk, and
prefills the new suffix. With multiple slots, disk snapshots survive eviction
from the resident sessions.

Image checkpoints include the identities of the images they cover. On a live
miss, the server checks disk for a matching image checkpoint before it tries
the in-memory text prefix. A successful load logs `kv cache hit vision`.
Changing an image or dropping it from the retained history limits reuse to
checkpoints before that change. Existing text-only checkpoints still work.
Keep the same model and vision projector when reusing an image cache.

For Mistral 5 on Metal, `--mistral5-live-checkpoints` lets edited OpenAI
Chat and Completions prompts reuse the first or last full prefill chunk.
The server keeps both points in memory while their token prefixes remain
live. Flash uses about 64 MiB per point. The option is off by default.
It requires one resident session without disk KV, SSD streaming, batching
or distributed inference. Image requests cannot reuse these checkpoints.

TP cache loading rebuilds the saved token prefix on both ranks. It is not an
instantaneous restoration of both GPUs. Pipeline loading redistributes the
saved layer state over its route. TP and pipeline sessions support text-only
disk checkpoints.

Defaults are intended to avoid saving fragile token boundaries. For unusual
workloads, the controls are `--kv-cache-min-tokens`,
`--kv-cache-cold-max-tokens`, `--kv-cache-continued-interval-tokens`,
`--kv-cache-boundary-trim-tokens`, and `--kv-cache-boundary-align-tokens`.
Check `./ds4-server --help` for their defaults.

Marker strings such as `<｜User｜>`, `<|user|>` or `<think>` that appear inside
message content are tokenized as ordinary text. Internally the rendered prompt
carries a `0x01` byte in front of such a string; the tokenizer drops it, and
cache keys derived from tokens carry it too, so prompt text and cache keys
stay byte-identical. Set `DS4_SERVER_KV_DEBUG=1` to log disk cache lookups
that find no matching prefix.

Quantization variants may share compatible prefixes. Add
`--kv-cache-reject-different-quant` for same-quant reuse only.
Cache files contain prompt text and model state: treat the directory as
private. It is disposable; stop the server before clearing it.

The dashboard's `/dashboard/stats` exposes the disk store's live state when
`--kv-disk-dir` is set: `kv_enabled`, the store path (`kv_dir`), the budget
(`kv_budget_bytes`), the in-memory index snapshot (`kv_files`, `kv_bytes_used`),
and seven cumulative activity counters (`kv_stores`, `kv_bytes_written`,
`kv_hits`, `kv_bytes_read`, `kv_misses`, `kv_evictions`, `kv_errors`). With no
store configured, only `kv_enabled:false` is emitted and the other keys are
absent, not zero. The counters are cumulative, so the client derives activity
rates from them; `kv_files` and `kv_bytes_used` reflect the last index refresh,
which happens on lookup and eviction, not on every request.

## Tool history and debugging

For DeepSeek, the server preserves sampled DSML tool blocks and assigns
unguessable tool IDs. Replaying those IDs avoids retokenizing a differently
formatted JSON history. The bounded replay map can be stored in cache files.
When exact replay is unavailable, canonical rendering may require rebuilding
part of the prefix.

`--tool-memory-max-ids` bounds this map.
`--disable-exact-dsml-tool-replay` disables it for diagnostic comparisons.
Use `--trace /tmp/ds4-trace.txt` to record prompt rendering, cache decisions,
generated text, and tool-parser events. Traces can contain sensitive content.

Cache formats are implementation details. The current header and extension
definitions are in [ds4_kvstore.h](../ds4_kvstore.h) and
[ds4_kvstore.c](../ds4_kvstore.c); model-specific payload handling is in
[ds4.c](../ds4.c).
