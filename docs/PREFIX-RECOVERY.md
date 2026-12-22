# Prefix recovery after history rewrites

Clients may replace old image results with omission notices. This changes
historical tokens and image identities, so the latest live checkpoint cannot
serve as a prefix of the next request. DeepSeek compressor state cannot be
rewound to an arbitrary common prefix by truncating the token list.

The server automatically retains one text session snapshot per slot. For long
text requests it saves the first 8,192 tokens. For image requests it saves up to
8,192 tokens before the first image, provided at least 512 text tokens precede
that image. The existing `--image-prefix-snapshot` option retains its larger
chat-anchor snapshot behavior.

Both slot routing and execution recognize this snapshot when its token prefix
matches the incoming prompt and no incoming image starts inside that prefix.
Restoration validates the loaded frontier and confirms it contains no vision
state. A restore failure invalidates the session and falls back to normal
prefill. Successful recovery reports `cache_source: prefix-snapshot` in traces
and includes the restored tokens in cache-read usage.

This avoids rebuilding the saved text prefix; changed history and the suffix
still require prefill. It does not preserve the entire common prefix through
earlier images. Snapshot storage consumes additional memory per slot and is
unsupported for distributed sessions by the current snapshot API. A running
server must be restarted with the rebuilt executable to use this behavior.
