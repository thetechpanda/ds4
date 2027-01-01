// These functions run with model_mu held.
static uint64_t dashboard_rate_tick(double now) {
    return (uint64_t)(now * DASHBOARD_RATE_BINS);
}

static dashboard_rate_bin *dashboard_rate_bin_at(server *s, uint64_t tick) {
    dashboard_rate_bin *bin = &s->dashboard_rate[tick % DASHBOARD_RATE_BINS];
    if (bin->tick > tick) return NULL;
    if (bin->tick != tick) *bin = (dashboard_rate_bin){.tick = tick};
    return bin;
}

/* Prefill reports completed chunks, sometimes after several seconds. Spread
 * the measured progress over its elapsed interval so a single callback cannot
 * make an entire chunk appear to have been processed in one second. Retain
 * only the bins that still contribute to the trailing window. */
static void dashboard_record_prefill_rate(server *s, double started, double now,
                                          int tokens) {
    if (tokens <= 0 || now <= started) return;
    const double elapsed = now - started;
    const uint64_t last = dashboard_rate_tick(now);
    uint64_t first = dashboard_rate_tick(started);
    if (last - first >= DASHBOARD_RATE_BINS)
        first = last - DASHBOARD_RATE_BINS + 1;

    for (uint64_t tick = first; tick <= last; tick++) {
        const double lo = fmax(started, (double)tick / DASHBOARD_RATE_BINS);
        const double hi = fmin(now, (double)(tick + 1) / DASHBOARD_RATE_BINS);
        if (hi <= lo) continue;
        const uint64_t before = (uint64_t)(tokens * (lo - started) / elapsed + 0.5);
        const uint64_t after = (uint64_t)(tokens * (hi - started) / elapsed + 0.5);
        dashboard_rate_bin *bin = dashboard_rate_bin_at(s, tick);
        if (bin) bin->pp += after - before;
    }
}

static dashboard_rate_bin dashboard_rate_now(const server *s, double now) {
    const uint64_t tick = dashboard_rate_tick(now);
    dashboard_rate_bin totals = {0};
    for (int i = 0; i < DASHBOARD_RATE_BINS; i++) {
        const dashboard_rate_bin *bin = &s->dashboard_rate[i];
        if (bin->tick <= tick && tick - bin->tick < DASHBOARD_RATE_BINS) {
            totals.pp += bin->pp;
            totals.tg += bin->tg;
        }
    }
    return totals;
}

// Close intervals when progress reaches a second, then include the remainder
// at phase completion. The mean weights each observed rate by elapsed time.
static void dashboard_request_sample(dashboard_request_rate *rate, int tokens,
                                     double elapsed, bool finished) {
    const double duration = elapsed - rate->elapsed;
    if (duration <= 0 || (!finished && duration < 1.0)) return;
    const double value = (tokens - rate->tokens) / duration;
    dashboard_summary *summary = &rate->summary;
    if (!summary->duration || value < summary->minimum) summary->minimum = value;
    if (!summary->duration || value > summary->maximum) summary->maximum = value;
    summary->mean = tokens / elapsed;
    summary->duration = elapsed;
    rate->elapsed = elapsed;
    rate->tokens = tokens;
}

static void dashboard_finish(server *s, server_slot *slot, const job *j) {
    dashboard_slot_metrics *m = &slot->dashboard;
    if (!m->pp_end && !m->tg_tokens) return;
    if (m->tg_tokens)
        dashboard_request_sample(&m->tg_rate, m->tg_tokens, m->tg_elapsed, true);
    s->dashboard_history[s->dashboard_history_next] = (dashboard_completed){
        .request = j->id, .slot = slot->id, .finished = time(NULL),
        .pp = m->pp_rate.summary, .tg = m->tg_rate.summary,
        .ttft_ms = m->ttft * 1000, .has_ttft = m->tg_tokens > 0,
        /* Real queue-to-finish wall time (now_sec is monotonic); the gate's
         * Retry-After mean is computed over these, so it must be a
         * measurement, not a fabricated constant. */
        .duration = now_sec() - j->dashboard_queued,
    };
    s->dashboard_history_next = (s->dashboard_history_next + 1) % DASHBOARD_COMPLETED_LIMIT;
    if (s->dashboard_history_count < DASHBOARD_COMPLETED_LIMIT)
        s->dashboard_history_count++;
}

// Per-request fields and cumulative counters are guarded by model_mu.
static void dashboard_prefill(server *s, server_slot *slot, int tokens, int target,
                              double started, double now, bool finished) {
    pthread_mutex_lock(&s->model_mu);
    dashboard_slot_metrics *m = &slot->dashboard;
    m->pp_start = started;
    m->pp_target = target;
    if (tokens > target) tokens = target;
    if (tokens > m->pp_tokens) {
        const int delta = tokens - m->pp_tokens;
        const double previous = m->pp_last ? m->pp_last : started;
        const double elapsed = now - previous;
        m->pp_now = elapsed > 0 ? delta / elapsed : 0;
        m->pp_last = now;
        m->pp_total += (uint64_t)delta;
        dashboard_record_prefill_rate(s, previous, now, delta);
        m->pp_tokens = tokens;
    }
    if (m->pp_tokens)
        dashboard_request_sample(&m->pp_rate, m->pp_tokens, now - started, finished);
    if (finished) m->pp_end = now;
    pthread_mutex_unlock(&s->model_mu);
}

static void dashboard_token(server *s, server_slot *slot, const job *j,
                            double decode_started) {
    pthread_mutex_lock(&s->model_mu);
    dashboard_slot_metrics *m = &slot->dashboard;
    const double now = now_sec();
    if (!m->tg_tokens) m->ttft = now - j->dashboard_queued;
    m->tg_elapsed = now - decode_started;
    m->tg_tokens++;
    dashboard_request_sample(&m->tg_rate, m->tg_tokens, m->tg_elapsed, false);
    m->tg_total++;
    dashboard_rate_bin *bin = dashboard_rate_bin_at(s, dashboard_rate_tick(now));
    if (bin) bin->tg++;
    pthread_mutex_unlock(&s->model_mu);
}

static void dashboard_number(buf *b, const char *key, double value, bool valid) {
    buf_printf(b, ",\"%s\":", key);
    if (valid) buf_printf(b, "%.3f", value);
    else buf_puts(b, "null");
}

static void dashboard_write_summary(buf *b, const char *name, dashboard_summary summary) {
    buf_printf(b, ",\"%s\":", name);
    if (summary.duration > 0)
        buf_printf(b, "{\"min\":%.3f,\"mean\":%.3f,\"max\":%.3f}",
                   summary.minimum, summary.mean, summary.maximum);
    else
        buf_puts(b, "null");
}
