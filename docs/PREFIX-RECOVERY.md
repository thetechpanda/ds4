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
For text requests, execution first checks for a compatible disk checkpoint
that covers more tokens than the in-memory snapshot.
For image requests with disk caching enabled, execution first looks for a
compatible image-conditioned disk checkpoint. That path reports
`cache_source: disk-vision` and can reuse the history through earlier images.
Restoration validates the loaded frontier and confirms it contains no vision
state. A restore failure invalidates the session and falls back to normal
prefill. Successful recovery reports `cache_source: prefix-snapshot` in traces
and includes the restored tokens in cache-read usage.

The in-memory snapshot avoids rebuilding the saved text prefix. The suffix
after the selected checkpoint still requires prefill. In-memory snapshot
storage consumes additional memory per slot and is unsupported for
distributed sessions.
