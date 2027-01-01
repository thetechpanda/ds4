# DS4 performance dashboard

Build and start DS4 as usual, then open `http://localhost:8000/dashboard` on
the server's configured host and port. The page fetches `GET /dashboard/stats`
once a second. Select a metric tile and a time range to view up to 15 minutes
of samples collected since the page opened.

Session capacity is the number of scheduler slots. A batched slot counts as
active from assignment until it returns to the scheduler. In single-session
mode the active count follows the worker's running job. Available slots are
capacity minus active slots. Queued requests are accepted jobs awaiting
assignment. Submitted requests are counted since server startup. The decoding
tile uses the batched scheduler's generation count.

The page and its assets are embedded in the binary. After editing this folder,
run `make ds4-server` to rebuild the embedded page.

PP is prompt processing and TG is token generation. Server-wide averages use
cumulative token deltas over wall time, including idle time. “Now” shows the
trailing one-second rate, including zero during idle periods. Prefill progress
is distributed over the measured interval of each reported chunk, and TG
counts actual generated tokens. PP and TG are displayed separately.
Window averages appear after the page has sampled for the full window.
Per-slot PP and TG averages cover the current request. PP Now shows the
latest measured prefill progress rate, updated at each progress callback and
held until the request ends so short prompts and long prefill chunks are
visible between browser polls. PP Avg divides the measured uncached tokens by
the elapsed prefill time at the latest progress callback, or at completion.
TG Now uses token deltas between browser polls and shows zero during a
generation pause. Cells briefly change color when their measurements change.
TTFT is measured from server queue admission to the first generated token.
It includes queue time and excludes delivery over the network. Idle slots and
metrics awaiting their first measurement show a dash.

The Request column shows prefill progress as a percentage of uncached prompt
tokens while the slot is prefilling. A request queued for prefill admission
shows "Waiting for prefill" until its slot is admitted.

Completed Sessions retains the 64 most recent finished requests with prefill
or generation measurements in server memory. PP and TG minima and maxima are
based on progress intervals of about a second plus the final remainder. The
means are total phase tokens divided by elapsed phase time. Fully cached
prefills and requests with no generated tokens show a dash for the
corresponding measurements.
