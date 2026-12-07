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
        pthread_mutex_lock(&s->mu);
        for (const job *j = s->head; j; j = j->next) waiting++;
        if (s->batched_mode) {
            for (int i = 0; i < s->slot_count; i++) running += s->slots[i].busy;
        }
        const unsigned long long submitted = s->request_seq;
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
            const char *phase = !j ? "Idle" : j->req.kind == REQ_EMBEDDING ? "Embedding" :
                                m->tg_tokens ? "Generating" : m->pp_end ? "Starting generation" :
                                m->pp_start ? "Prefill" : "Preparing";
            buf_printf(&slots, ",\"phase\":\"%s\"", phase);
            const bool prefilling = j && m->pp_start > 0 && !m->pp_end && m->pp_target > 0;
            const double progress = prefilling ? 100.0 * m->pp_tokens / m->pp_target : 0;
            dashboard_number(&slots, "pp_progress_pct", progress, prefilling);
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

        buf_puts(&stats, "{\"model\":");
        json_escape(&stats, server_model_id_from_engine(s->engine));
        buf_printf(&stats,
                   ",\"sessions\":%d,\"running\":%d,\"available\":%d,"
                   "\"waiting\":%llu,\"submitted\":%llu,\"decoding\":%d,"
                   "\"batched\":%s,\"sampled_at\":%.6f,\"pp_tokens\":%llu,"
                   "\"tg_tokens\":%llu,\"pp_now\":%llu,\"tg_now\":%llu,\"slots\":[",
                   s->slot_count, running, s->slot_count - running,
                   waiting, submitted, decoding, s->batched_mode ? "true" : "false",
                   sampled_at, (unsigned long long)pp_total, (unsigned long long)tg_total,
                   (unsigned long long)now.pp, (unsigned long long)now.tg);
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
