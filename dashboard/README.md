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
run `make -W ds4_server.c ds4-server` to rebuild the embedded page.

PP is prompt processing and TG is token generation. Server-wide averages use cumulative token deltas over wall time, including
idle time. “Now” holds the last positive count from a trailing one-second
server window and briefly changes color on fresh samples. Total combines PP
and TG from the same second. Window averages appear after the page has sampled for
the full window. Per-slot PP and TG averages cover the current request. Per-slot Now values
hold the last positive rate for that request. PP Now updates from backend
prefill progress, and TG Now uses token deltas between browser polls. Cells briefly
change color when their displayed measurements change.
TTFT is measured from server queue admission to the first generated token.
It includes queue time and excludes delivery over the network. Idle slots and
metrics awaiting their first measurement show a dash.

The Request column shows prefill progress as a percentage of uncached prompt
tokens while the slot is prefilling.

Completed Sessions retains the 64 most recent finished requests with prefill
or generation measurements in server memory. PP and TG minima and maxima are
based on progress intervals of about a second plus the final remainder. The
means are total phase tokens divided by elapsed phase time. Fully cached
prefills and requests with no generated tokens show a dash for the
corresponding measurements.
