#ifndef DS4_DASHBOARD_METRICS_H
#define DS4_DASHBOARD_METRICS_H

// 100 ten-millisecond bins form the trailing one-second measurement.
#define DASHBOARD_RATE_BINS 100
#define DASHBOARD_COMPLETED_LIMIT 64

typedef struct {
    uint64_t tick;
    uint64_t pp;
    uint64_t tg;
} dashboard_rate_bin;

typedef struct {
    double minimum;
    double mean;
    double maximum;
    double duration;
} dashboard_summary;

typedef struct {
    dashboard_summary summary;
    double elapsed;
    int tokens;
} dashboard_request_rate;

typedef struct {
    uint64_t request;
    int slot;
    time_t finished;
    dashboard_summary pp;
    dashboard_summary tg;
    double ttft_ms;
    bool has_ttft;
    double duration; /* Queue-to-finish wall time in seconds; measured, not derived. */
} dashboard_completed;

typedef struct {
    dashboard_request_rate pp_rate;
    dashboard_request_rate tg_rate;
    uint64_t pp_total;
    uint64_t tg_total;
    int pp_tokens;
    int pp_target;
    int tg_tokens;
    double pp_start;
    double pp_end;
    double pp_last;
    double pp_now;
    double tg_elapsed;
    double ttft;
} dashboard_slot_metrics;

#endif
