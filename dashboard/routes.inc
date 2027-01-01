// Included in client_main after parsing the request.
    if (!strcmp(hr.method, "GET") && !strcmp(hr.path, "/dashboard")) {
        static const char page[] =
#include "performance.inc"
        ;
        http_response(fd, s->enable_cors, 200, "text/html; charset=utf-8", page);
        http_request_free(&hr);
        goto done;
    }

    if (!strcmp(hr.method, "GET") && !strcmp(hr.path, "/dashboard/stats")) {
        int running = 0;
        unsigned long long waiting = 0;
        bool gate_enabled = false;
        int gate_limit = 0, gate_in_flight = 0, gate_waiting = 0;
        int gate_rejected = 0, gate_max_wait_ms = 0;
        pthread_mutex_lock(&s->mu);
        for (const job *j = s->head; j; j = j->next) waiting++;
        if (s->batched_mode) {
            for (int i = 0; i < s->slot_count; i++) running += s->slots[i].busy;
        }
        const unsigned long long submitted = s->request_seq;
        gate_enabled = s->gate_enabled;
        gate_limit = s->gate_limit;
        gate_in_flight = s->gate_in_flight;
        gate_waiting = s->gate_waiting;
        gate_rejected = s->gate_rejected;
        gate_max_wait_ms = s->gate_max_wait_ms;
        pthread_mutex_unlock(&s->mu);

        buf stats = {0}, slots = {0};
        dashboard_completed completed[DASHBOARD_COMPLETED_LIMIT];
        uint64_t pp_total = 0, tg_total = 0;
        pthread_mutex_lock(&s->model_mu);
        if (!s->batched_mode) running = s->slots[0].running != NULL;
        const int decoding = s->active_generations;
        const double sampled_at = now_sec();
        const dashboard_rate_bin now = dashboard_rate_now(s, sampled_at);
        for (int i = 0; i < s->slot_count; i++) {
            const server_slot *slot = &s->slots[i];
            const dashboard_slot_metrics *m = &slot->dashboard;
            const job *j = slot->running;
            const double pp_time = (m->pp_end ? m->pp_end : m->pp_last) - m->pp_start;
            pp_total += m->pp_total;
            tg_total += m->tg_total;
            buf_printf(&slots, "%s{\"slot\":%d,\"request\":",
                       i ? "," : "", i);
            if (j) buf_printf(&slots, "%llu", (unsigned long long)j->id);
            else buf_puts(&slots, "null");
            buf_printf(&slots, ",\"pp_tokens\":%d,\"tg_tokens\":%d",
                       j ? m->pp_tokens : 0, j ? m->tg_tokens : 0);
            const bool waiting_prefill = s->batched_mode && !m->pp_end &&
                                         slot->prefill_waiting && !slot->prefill_admitted;
            const char *phase = !j ? "Idle" : j->req.kind == REQ_EMBEDDING ? "Embedding" :
                                m->tg_tokens ? "Generating" : m->pp_end ? "Starting generation" :
                                waiting_prefill ? "Waiting for prefill" :
                                m->pp_start ? "Prefill" : "Preparing";
            buf_printf(&slots, ",\"phase\":\"%s\"", phase);
            const bool prefilling = j && m->pp_start > 0 && !m->pp_end &&
                                    m->pp_target > 0 && !waiting_prefill;
            const double progress = prefilling ? 100.0 * m->pp_tokens / m->pp_target : 0;
            dashboard_number(&slots, "pp_progress_pct", progress, prefilling);
            /* Progress callbacks can be several seconds apart, or finish
             * the entire prompt between polls. Keep the latest measured
             * interval visible for the current request. */
            dashboard_number(&slots, "pp_now_tps", m->pp_now, j && m->pp_now > 0);
            dashboard_number(&slots, "pp_tps", pp_time > 0 ? m->pp_tokens / pp_time : 0,
                             j && m->pp_tokens > 0);
            dashboard_number(&slots, "tg_tps", m->tg_elapsed > 0 ? m->tg_tokens / m->tg_elapsed : 0,
                             j && m->tg_tokens > 0);
            dashboard_number(&slots, "ttft_ms", m->ttft * 1000,
                             j && m->tg_tokens > 0);
            buf_putc(&slots, '}');
        }
        const unsigned count = s->dashboard_history_count;
        for (unsigned i = 0; i < count; i++) {
            const unsigned index = (s->dashboard_history_next + DASHBOARD_COMPLETED_LIMIT - 1 - i)
                                   % DASHBOARD_COMPLETED_LIMIT;
            completed[i] = s->dashboard_history[index];
        }
        pthread_mutex_unlock(&s->model_mu);

        bool kv_enabled = false;
        const char *kv_dir = NULL;
        uint64_t kv_budget = 0, kv_files = 0, kv_bytes_used = 0;
        uint64_t kv_stores = 0, kv_bytes_written = 0, kv_hits = 0, kv_bytes_read = 0;
        uint64_t kv_misses = 0, kv_evictions = 0, kv_errors = 0;
        /* Third sequential lock section. kv_mu is a leaf lock, never nested
         * with s->mu, s->model_mu, or the gate: it is taken only after both
         * sections above have released. The snapshot copies plain scalars; the
         * in-memory index is rebuilt only on lookup/eviction, so kv_files and
         * kv_bytes_used reflect the last refresh scan. kv_dir points into the
         * store's stable allocation, safe to read after unlock. */
        pthread_mutex_lock(&s->kv_mu);
        kv_enabled = s->kv.enabled;
        if (kv_enabled) {
            kv_dir = s->kv.dir;
            kv_budget = s->kv.budget_bytes;
            kv_files = (uint64_t)s->kv.len;
            for (int i = 0; i < s->kv.len; i++)
                kv_bytes_used += s->kv.entry[i].file_size;
            kv_stores = s->kv.stores;
            kv_bytes_written = s->kv.bytes_written;
            kv_hits = s->kv.hits;
            kv_bytes_read = s->kv.bytes_read;
            kv_misses = s->kv.misses;
            kv_evictions = s->kv.evictions;
            kv_errors = s->kv.errors;
        }
        pthread_mutex_unlock(&s->kv_mu);

        buf_puts(&stats, "{\"model\":");
        json_escape(&stats, server_model_id_from_engine(s->engine));
        buf_printf(&stats,
                   ",\"sessions\":%d,\"running\":%d,\"available\":%d,"
                   "\"waiting\":%llu,\"submitted\":%llu,\"decoding\":%d,"
                   "\"batched\":%s,\"sampled_at\":%.6f,\"pp_tokens\":%llu,"
                   "\"tg_tokens\":%llu,\"pp_now\":%llu,\"tg_now\":%llu",
                   s->slot_count, running, s->slot_count - running,
                   waiting, submitted, decoding, s->batched_mode ? "true" : "false",
                   sampled_at, (unsigned long long)pp_total, (unsigned long long)tg_total,
                   (unsigned long long)now.pp, (unsigned long long)now.tg);
        /* Gate counters are live fields only while the gate is enabled; when
         * disabled the keys are absent, not zero. */
        if (gate_enabled) {
            dashboard_number(&stats, "gate_limit", gate_limit, true);
            dashboard_number(&stats, "gate_in_flight", gate_in_flight, true);
            dashboard_number(&stats, "gate_waiting", gate_waiting, true);
            dashboard_number(&stats, "gate_rejected", gate_rejected, true);
            dashboard_number(&stats, "gate_max_wait_ms", gate_max_wait_ms, true);
        }
        /* KV storage: the store path, budget, in-memory index snapshot, and
         * cumulative activity counters. When the store is unconfigured only
         * kv_enabled:false is emitted (the other keys are absent, not zero,
         * matching the gate-fields convention). The client derives rates from
         * the cumulative counters; there is no server-side rate math. */
        if (kv_enabled) {
            buf_puts(&stats, ",\"kv_enabled\":true");
            buf_puts(&stats, ",\"kv_dir\":");
            json_escape(&stats, kv_dir);
            dashboard_number(&stats, "kv_budget_bytes", (double)kv_budget, true);
            dashboard_number(&stats, "kv_files", (double)kv_files, true);
            dashboard_number(&stats, "kv_bytes_used", (double)kv_bytes_used, true);
            dashboard_number(&stats, "kv_stores", (double)kv_stores, true);
            dashboard_number(&stats, "kv_bytes_written", (double)kv_bytes_written, true);
            dashboard_number(&stats, "kv_hits", (double)kv_hits, true);
            dashboard_number(&stats, "kv_bytes_read", (double)kv_bytes_read, true);
            dashboard_number(&stats, "kv_misses", (double)kv_misses, true);
            dashboard_number(&stats, "kv_evictions", (double)kv_evictions, true);
            dashboard_number(&stats, "kv_errors", (double)kv_errors, true);
        } else {
            buf_puts(&stats, ",\"kv_enabled\":false");
        }
        /* The opener carries its own leading comma: every field above (KV,
         * gate, or none) emits one, so the preceding field (kv_errors, or
         * gate_max_wait_ms / tg_now when KV is off) never does. */
        buf_puts(&stats, ",\"slots\":[");
        if (slots.ptr) buf_append(&stats, slots.ptr, slots.len);
        buf_puts(&stats, "],\"completed\":[");
        for (unsigned i = 0; i < count; i++) {
            const dashboard_completed *r = &completed[i];
            buf_printf(&stats, "%s{\"request\":%llu,\"slot\":%d,\"finished_at\":%lld",
                       i ? "," : "", (unsigned long long)r->request, r->slot,
                       (long long)r->finished);
            dashboard_write_summary(&stats, "pp", r->pp);
            dashboard_write_summary(&stats, "tg", r->tg);
            dashboard_number(&stats, "ttft_ms", r->ttft_ms, r->has_ttft);
            buf_putc(&stats, '}');
        }
        buf_puts(&stats, "]}\n");
        buf_free(&slots);
        http_response(fd, s->enable_cors, 200, "application/json", stats.ptr);
        buf_free(&stats);
        http_request_free(&hr);
        goto done;
    }
