/* Mistral 5 (Nano / Flash / Mini) Metal compute kernels.
 *
 * Implements wide residual reader/writer, clamped Squared ReLU, Gated
 * DeltaProduct (causal depthwise conv1d + n_h=3 Householder recurrence +
 * Mamba2 grouped gated RMSNorm), NoPE MQA + optional DSA indexer, and
 * Latent Shortcut MoE (router + multi-quant experts via qwen4_row_dot).
 * Math mirrors the mistral5_ref_* scalar reference in ds4.c.
 */

static inline float m5_sigmoid(float x) {
    if (x >= 0.0f) {
        const float e = exp(-x);
        return 1.0f / (1.0f + e);
    }
    const float e = exp(x);
    return e / (1.0f + e);
}

static inline float m5_silu(float x) {
    return x * m5_sigmoid(x);
}

static inline float m5_softplus(float x) {
    if (x > 20.0f) return x;
    if (x < -20.0f) return exp(x);
    return log(1.0f + exp(x));
}

static inline float m5_logsigmoid(float x) {
    if (x >= 0.0f) return -log(1.0f + exp(-x));
    return x - log(1.0f + exp(x));
}

static inline float m5_sqrelu_val(float v, float clamp_scale) {
    v = select(0.0f, v, v > 0.0f);
    if (clamp_scale > 0.0f) {
        // Float tanh rounds to 1 by 10. Metal's fast tanh can overflow above 42.
        const float x = min(v / clamp_scale, 10.0f);
        v = clamp_scale * min(tanh(x), 1.0f);
    }
    return v * v;
}

static inline float m5_dequant_elem(device const char *row, uint weight_type, uint idx) {
    if (weight_type == 0) {
        return ((device const float *)row)[idx];
    } else if (weight_type == 1) {
        return (float)((device const half *)row)[idx];
    } else if (weight_type == 30) {
        return as_type<float>(uint(((device const ushort *)row)[idx]) << 16);
    } else if (weight_type == 8) {
        device const char *b = row + (idx >> 5) * 34;
        return (float)(*(device const half *)b) * (float)b[2 + (idx & 31u)];
    } else if (weight_type == 39) {
        device const uchar *b = (device const uchar *)(row + (idx >> 5) * 17);
        const float d = ds4_metal_e8m0_to_f32(b[0]);
        const uint j = idx & 31u;
        const uchar q = b[1 + (j & 15u)];
        return d * ds4_metal_mxfp4_values[j < 16u ? (q & 0xfu) : (q >> 4)];
    } else if (weight_type == 2) {
        device const uchar *b = (device const uchar *)(row + (idx >> 5) * 18);
        const float d = (float)(*(device const half *)b);
        const uint j = idx & 31u;
        const uchar q = b[2 + (j & 15u)];
        return d * ((float)(j < 16u ? (q & 0xfu) : (q >> 4)) - 8.0f);
    } else if (weight_type == 12) {
        device const uchar *blk = (device const uchar *)(row + (idx >> 8) * 144);
        const float d = (float)(*(device const half *)blk);
        const float dmin = (float)(*(device const half *)(blk + 2));
        const uint k = idx & 255u;
        const uint g = k >> 5;
        device const uchar *sc = blk + 4;
        uint s, mn;
        if (g < 4u) { s = sc[g] & 63u; mn = sc[g + 4u] & 63u; }
        else { s = (sc[g + 4u] & 0xFu) | ((sc[g - 4u] & 0xC0u) >> 2); mn = (sc[g + 4u] >> 4) | ((sc[g] & 0xC0u) >> 2); }
        const uchar q = blk[16 + (g >> 1) * 32 + (k & 31u)];
        return (d * (float)s) * (float)((q >> ((g & 1u) * 4u)) & 0xFu) - (dmin * (float)mn);
    }
    return 0.0f;
}

/* --- 1. Embedding lookup + wide-residual replication -------------------- */

struct ds4_metal_args_m5_embed {
    uint32_t n_tokens;
    uint32_t n_embd;
    uint32_t n_wr;
    uint32_t weight_type;
    uint64_t row_bytes;
};

kernel void kernel_m5_embed_replicate(
        constant ds4_metal_args_m5_embed & args,
        device const int32_t *token_ids,
        device const char    *embd_table,
        device float         *R_out,    /* [T][n_wr][E] */
        uint2 gid [[thread_position_in_grid]]) {
    const uint d = gid.x;
    const uint t = gid.y;
    if (d >= args.n_embd || t >= args.n_tokens) return;
    const uint tok = (uint)token_ids[t];
    device const char *row = embd_table + (uint64_t)tok * args.row_bytes;
    const float v = m5_dequant_elem(row, args.weight_type, d);
    const uint64_t base = (uint64_t)t * args.n_wr * args.n_embd;
    for (uint k = 0; k < args.n_wr; k++) {
        R_out[base + (uint64_t)k * args.n_embd + d] = v;
    }
}

/* --- 2. Fused Wide Residual Reader + RMSNorm ---------------------------- */

struct ds4_metal_args_m5_wr_read_rms {
    uint32_t n_tokens;
    uint32_t n_embd;
    uint32_t n_wr;
    float    eps;
};

kernel void kernel_m5_wr_read_rms(
        constant ds4_metal_args_m5_wr_read_rms & args,
        device const float *R,           /* [T][n_wr][E] */
        device const float *read_logits, /* [n_wr] */
        device const float *norm_w,      /* [E] */
        device float       *out,         /* [T][E] */
        uint tgpig [[threadgroup_position_in_grid]],
        uint tid   [[thread_index_in_threadgroup]],
        uint tg_sz [[threads_per_threadgroup]]) {
    const uint t = tgpig;
    if (t >= args.n_tokens) return;

    const uint E = args.n_embd;
    const uint WR = args.n_wr;
    device const float *Rt = R + (uint64_t)t * WR * E;
    device float *ot = out + (uint64_t)t * E;

    float partial = 0.0f;
    if (WR == 3u) {
        const float a = m5_sigmoid(read_logits[0]);
        const float b = m5_sigmoid(read_logits[1]);
        const float c = m5_sigmoid(read_logits[2]);
        for (uint d = tid; d < E; d += tg_sz) {
            float acc = a * Rt[d];
            acc += b * Rt[E + d];
            acc += c * Rt[2u * E + d];
            ot[d] = acc;
            partial += acc * acc;
        }
    } else {
        float w[8];
        for (uint k = 0; k < WR; k++) w[k] = m5_sigmoid(read_logits[k]);
        for (uint d = tid; d < E; d += tg_sz) {
            float acc = 0.0f;
            for (uint k = 0; k < WR; k++) acc += w[k] * Rt[(uint64_t)k * E + d];
            ot[d] = acc;
            partial += acc * acc;
        }
    }

    threadgroup float smem[256];
    smem[tid] = partial;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint stride = tg_sz >> 1; stride > 0; stride >>= 1) {
        if (tid < stride) smem[tid] += smem[tid + stride];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }

    const float inv = rsqrt(smem[0] / (float)E + args.eps);
    for (uint d = tid; d < E; d += tg_sz) {
        ot[d] = ot[d] * inv * norm_w[d];
    }
}

/* The three-stream read for one or two decode rows with 1024 threads. The
 * first 256 threads add the squares in the order of kernel_m5_wr_read_rms
 * with 256 threads, so the result is identical. Rows up to 6144 wide. */
kernel void kernel_m5_wr_read_rms3_wide(
        constant ds4_metal_args_m5_wr_read_rms & args,
        device const float *R,
        device const float *read_logits,
        device const float *norm_w,
        device float       *out,
        uint t   [[threadgroup_position_in_grid]],
        uint tid [[thread_index_in_threadgroup]]) {
    const uint E = args.n_embd;
    device const float *Rt = R + (uint64_t)t * 3u * E;
    device float *ot = out + (uint64_t)t * E;
    const float a = m5_sigmoid(read_logits[0]);
    const float b = m5_sigmoid(read_logits[1]);
    const float c = m5_sigmoid(read_logits[2]);
    threadgroup float row[6144];
    threadgroup float smem[256];
    for (uint d = tid; d < E; d += 1024u) {
        float acc = a * Rt[d];
        acc += b * Rt[E + d];
        acc += c * Rt[2u * E + d];
        row[d] = acc;
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if (tid < 256u) {
        float partial = 0.0f;
        for (uint d = tid; d < E; d += 256u) partial += row[d] * row[d];
        smem[tid] = partial;
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint stride = 128u; stride > 0; stride >>= 1) {
        if (tid < stride) smem[tid] += smem[tid + stride];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    const float inv = rsqrt(smem[0] / (float)E + args.eps);
    for (uint d = tid; d < E; d += 1024u) ot[d] = row[d] * inv * norm_w[d];
}

/* --- 3. Wide Residual Writer (with optional fused u0 + u1 add) ---------- */

struct ds4_metal_args_m5_wr_write {
    uint32_t n_tokens;
    uint32_t n_embd;
    uint32_t n_wr;
    uint32_t has_add;
    float    max_forget;
};

kernel void kernel_m5_wr_write(
        constant ds4_metal_args_m5_wr_write & args,
        device float       *R,            /* [T][n_wr][E] */
        device const float *u,            /* [T][E] */
        device const float *u_add,        /* [T][E] (optional) */
        device const float *write_logits, /* [n_wr] */
        device const float *retain_logits,/* [n_wr] */
        uint2 gid [[thread_position_in_grid]]) {
    const uint d = gid.x;
    const uint t = gid.y;
    if (d >= args.n_embd || t >= args.n_tokens) return;

    const uint E = args.n_embd;
    const uint WR = args.n_wr;
    float uv = u[(uint64_t)t * E + d];
    if (args.has_add) uv += u_add[(uint64_t)t * E + d];

    device float *Rt = R + (uint64_t)t * WR * E;
    for (uint k = 0; k < WR; k++) {
        const float gamma = 1.0f - args.max_forget * m5_sigmoid(-retain_logits[k]);
        const float wr = 2.0f * m5_sigmoid(write_logits[k]);
        const uint64_t idx = (uint64_t)k * E + d;
        Rt[idx] = gamma * Rt[idx] + wr * uv;
    }
}

/* --- 4. RMSNorm & LayerNorm & Clamped Squared ReLU ---------------------- */

struct ds4_metal_args_m5_norm {
    uint32_t n_tokens;
    uint32_t dim;
    uint32_t dst_row_offset;
    float    eps;
};

kernel void kernel_m5_rmsnorm(
        constant ds4_metal_args_m5_norm & args,
        device const float *x,
        device const float *g,
        device float       *out,
        uint tgpig [[threadgroup_position_in_grid]],
        uint tid   [[thread_index_in_threadgroup]],
        uint tg_sz [[threads_per_threadgroup]]) {
    const uint t = tgpig;
    if (t >= args.n_tokens) return;
    const uint D = args.dim;
    device const float *xt = x + (uint64_t)t * D;
    device float *ot = out + (uint64_t)(args.dst_row_offset + t) * D;

    float ss = 0.0f;
    for (uint d = tid; d < D; d += tg_sz) ss += xt[d] * xt[d];
    threadgroup float smem[256];
    smem[tid] = ss;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint s = tg_sz >> 1; s > 0; s >>= 1) {
        if (tid < s) smem[tid] += smem[tid + s];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    const float inv = rsqrt(smem[0] / (float)D + args.eps);
    for (uint d = tid; d < D; d += tg_sz) ot[d] = xt[d] * inv * g[d];
}

template<typename T>
static inline T m5_cache_value(float x) {
    return sizeof(T) == sizeof(half) ? T(clamp(x, -65504.f, 65504.f)) : T(x);
}

template<typename T>
kernel void kernel_m5_layernorm(
        constant ds4_metal_args_m5_norm & args,
        device const float *x,
        device const float *g,
        device const float *b,
        device T           *out,
        uint tgpig [[threadgroup_position_in_grid]],
        uint tid   [[thread_index_in_threadgroup]],
        uint tg_sz [[threads_per_threadgroup]]) {
    const uint t = tgpig;
    if (t >= args.n_tokens) return;
    const uint D = args.dim;
    device const float *xt = x + (uint64_t)t * D;
    device T *ot = out + (uint64_t)(args.dst_row_offset + t) * D;

    threadgroup float smem[256];
    float sum = 0.0f;
    for (uint d = tid; d < D; d += tg_sz) sum += xt[d];
    smem[tid] = sum;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint s = tg_sz >> 1; s > 0; s >>= 1) {
        if (tid < s) smem[tid] += smem[tid + s];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    const float mean = smem[0] / (float)D;
    threadgroup_barrier(mem_flags::mem_threadgroup);

    float var = 0.0f;
    for (uint d = tid; d < D; d += tg_sz) {
        const float diff = xt[d] - mean;
        var += diff * diff;
    }
    smem[tid] = var;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint s = tg_sz >> 1; s > 0; s >>= 1) {
        if (tid < s) smem[tid] += smem[tid + s];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    const float inv = rsqrt(smem[0] / (float)D + args.eps);
    for (uint d = tid; d < D; d += tg_sz) ot[d] = m5_cache_value<T>((xt[d] - mean) * inv * g[d] + b[d]);
}

struct ds4_metal_args_m5_sqrelu {
    uint32_t count;
    float    clamp_scale;
};

kernel void kernel_m5_sqrelu(
        constant ds4_metal_args_m5_sqrelu & args,
        device float *x,
        uint gid [[thread_position_in_grid]]) {
    if (gid >= args.count) return;
    x[gid] = m5_sqrelu_val(x[gid], args.clamp_scale);
}

/* --- 5. Gated DeltaProduct: Causal Depthwise Conv1d + SiLU -------------- */

struct ds4_metal_args_m5_conv {
    uint32_t n_tokens;
    uint32_t channels;
    uint32_t conv_k;
    uint32_t save_t0;
};

kernel void kernel_m5_conv1d_silu(
        constant ds4_metal_args_m5_conv & args,
        device const float *x,            /* [T][C] */
        device const float *cw,           /* [C][conv_k] */
        device float       *hist,         /* [conv_k - 1][C] (updated in-place) */
        device float       *out,          /* [T][C] */
        device float       *hist_snap_t0, /* [conv_k - 1][C] (written after t==0 when save_t0!=0) */
        uint2 gid [[thread_position_in_grid]]) {
    const uint c = gid.x;
    if (c >= args.channels) return;
    const uint C = args.channels;
    const uint CK = args.conv_k;
    const uint HT = CK > 1u ? CK - 1u : 0u;
    const uint T = args.n_tokens;

    // Only the first tile reads the incoming history. Each later tile
    // gets its three preceding values directly from the input.
    if (CK == 4 && T >= 16 && !args.save_t0) {
        const uint32_t first = gid.y * 8u;
        device const float *prev = first ? x + (first - 3) * C : hist;
        float a = prev[c], b = prev[C + c], d = prev[2 * C + c];
        device const float *w = cw + c * 4;
        for (uint32_t t = first; t < T && t < first + 8; t++) {
            const float v = x[t * C + c];
            const float y = a * w[0] + b * w[1] + d * w[2] + v * w[3];
            out[t * C + c] = m5_silu(y);
            a = b; b = d; d = v;
        }
        if (!first) {
            for (uint32_t j = 0; j < 3; j++) hist[j * C + c] = x[(T - 3 + j) * C + c];
        }
        return;
    }
    float hbuf[8];
    for (uint k = 0; k < HT; k++) hbuf[k] = hist[(uint64_t)k * C + c];

    device const float *wc = cw + (uint64_t)c * CK;
    for (uint t = 0; t < T; t++) {
        const float xv = x[(uint64_t)t * C + c];
        float s = 0.0f;
        for (uint k = 0; k < HT; k++) s += wc[k] * hbuf[k];
        s += wc[HT] * xv;
        out[(uint64_t)t * C + c] = m5_silu(s);
        for (uint k = 0; k + 1u < HT; k++) hbuf[k] = hbuf[k + 1u];
        if (HT > 0u) hbuf[HT - 1u] = xv;
        if (t == 0u && args.save_t0 != 0u) {
            for (uint k = 0; k < HT; k++) hist_snap_t0[(uint64_t)k * C + c] = hbuf[k];
        }
    }

    for (uint k = 0; k < HT; k++) hist[(uint64_t)k * C + c] = hbuf[k];
}

struct ds4_metal_args_m5_conv4_qkv {
    uint32_t n_tokens, channels[3], save_t0;
};

static inline void m5_conv4_channel(
        constant ds4_metal_args_m5_conv4_qkv &args, uint c, uint64_t C,
        device const float *x, device const float *cw,
        device float *hist, device float *out, device float *snap) {
    device const float *w = cw + (uint64_t)c * 4;
    float a = hist[c], b = hist[C + c], d = hist[2 * C + c];
    for (uint t = 0; t < args.n_tokens; t++) {
        const float v = x[t * C + c];
        // Separate additions match the generic loop in Metal's strict math mode.
        float y = 0.0f;
        y += w[0] * a;
        y += w[1] * b;
        y += w[2] * d;
        y += w[3] * v;
        out[t * C + c] = m5_silu(y);
        a = b; b = d; d = v;
        if (t == 0 && args.save_t0) {
            snap[c] = a; snap[C + c] = b; snap[2 * C + c] = d;
        }
    }
    hist[c] = a; hist[C + c] = b; hist[2 * C + c] = d;
}

// Short rows share a dispatch without packing the three histories.
kernel void kernel_m5_conv4_qkv(
        constant ds4_metal_args_m5_conv4_qkv &args,
        device const float *qx, device const float *qw, device float *qh, device float *qo, device float *qs,
        device const float *kx, device const float *kw, device float *kh, device float *ko, device float *ks,
        device const float *vx, device const float *vw, device float *vh, device float *vo, device float *vs,
        uint gid [[thread_position_in_grid]]) {
    const uint q = args.channels[0], k = args.channels[1], v = args.channels[2];
    if (gid < q) m5_conv4_channel(args, gid, q, qx, qw, qh, qo, qs);
    else if (gid - q < k) m5_conv4_channel(args, gid - q, k, kx, kw, kh, ko, ks);
    else if (gid - q - k < v) m5_conv4_channel(args, gid - q - k, v, vx, vw, vh, vo, vs);
}

// Session-batched conv4 (DS4_M5_GDP_SESSION_BATCH): one dispatch per q/k/v
// channel covers all independent sessions; grid.y selects the session. The
// per-session hist/snap buffers are declared kernel parameters: this driver
// only maps buffers a kernel references, and raw gpuAddress indirection
// through a table buffer is not reliable beyond a few KB. The per-channel
// math is the m5_conv4_channel body, unchanged.
struct ds4_metal_args_m5_conv4_ch_batch {
    uint32_t n_tokens, channels, save_t0, n_sessions;
};

#define DS4_M5_CONVB_H12 \
    device float *h0, device float *h1, device float *h2, device float *h3, \
    device float *h4, device float *h5, device float *h6, device float *h7, \
    device float *h8, device float *h9, device float *h10, device float *h11

#define DS4_M5_CONVB_S12 \
    device float *sn0, device float *sn1, device float *sn2, device float *sn3, \
    device float *sn4, device float *sn5, device float *sn6, device float *sn7, \
    device float *sn8, device float *sn9, device float *sn10, device float *sn11

static inline void m5_conv4_channel_b(
        constant ds4_metal_args_m5_conv4_ch_batch &args, uint c, uint64_t C,
        device const float *x, device const float *cw,
        device float *hist, device float *out, device float *snap) {
    device const float *w = cw + (uint64_t)c * 4;
    float a = hist[c], b = hist[C + c], d = hist[2 * C + c];
    for (uint t = 0; t < args.n_tokens; t++) {
        const float v = x[t * C + c];
        // Separate additions match the generic loop in Metal's strict math mode.
        float y = 0.0f;
        y += w[0] * a;
        y += w[1] * b;
        y += w[2] * d;
        y += w[3] * v;
        out[t * C + c] = m5_silu(y);
        a = b; b = d; d = v;
        if (t == 0 && args.save_t0) {
            snap[c] = a; snap[C + c] = b; snap[2 * C + c] = d;
        }
    }
    hist[c] = a; hist[C + c] = b; hist[2 * C + c] = d;
}

kernel void kernel_m5_conv4_q_batch(
        constant ds4_metal_args_m5_conv4_ch_batch &args,
        device const float *qx, device const float *qw, device float *qo,
        DS4_M5_CONVB_H12,
        DS4_M5_CONVB_S12,
        uint2 gid [[thread_position_in_grid]]) {
    const uint s = gid.y;
    if (s >= args.n_sessions || gid.x >= args.channels) return;
    device float *hist[12] = { h0, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11 };
    device float *snap[12] = { sn0, sn1, sn2, sn3, sn4, sn5, sn6, sn7, sn8, sn9, sn10, sn11 };
    const uint64_t n = (uint64_t)args.n_tokens * args.channels;
    m5_conv4_channel_b(args, gid.x, args.channels, qx + s * n, qw,
                       hist[s], qo + s * n, snap[s]);
}

kernel void kernel_m5_conv4_k_batch(
        constant ds4_metal_args_m5_conv4_ch_batch &args,
        device const float *kx, device const float *kw, device float *ko,
        DS4_M5_CONVB_H12,
        DS4_M5_CONVB_S12,
        uint2 gid [[thread_position_in_grid]]) {
    const uint s = gid.y;
    if (s >= args.n_sessions || gid.x >= args.channels) return;
    device float *hist[12] = { h0, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11 };
    device float *snap[12] = { sn0, sn1, sn2, sn3, sn4, sn5, sn6, sn7, sn8, sn9, sn10, sn11 };
    const uint64_t n = (uint64_t)args.n_tokens * args.channels;
    m5_conv4_channel_b(args, gid.x, args.channels, kx + s * n, kw,
                       hist[s], ko + s * n, snap[s]);
}

kernel void kernel_m5_conv4_v_batch(
        constant ds4_metal_args_m5_conv4_ch_batch &args,
        device const float *vx, device const float *vw, device float *vo,
        DS4_M5_CONVB_H12,
        DS4_M5_CONVB_S12,
        uint2 gid [[thread_position_in_grid]]) {
    const uint s = gid.y;
    if (s >= args.n_sessions || gid.x >= args.channels) return;
    device float *hist[12] = { h0, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11 };
    device float *snap[12] = { sn0, sn1, sn2, sn3, sn4, sn5, sn6, sn7, sn8, sn9, sn10, sn11 };
    const uint64_t n = (uint64_t)args.n_tokens * args.channels;
    m5_conv4_channel_b(args, gid.x, args.channels, vx + s * n, vw,
                       hist[s], vo + s * n, snap[s]);
}

/* --- 6. Gated DeltaProduct: Householder Recurrence Scan ----------------- */

struct ds4_metal_args_m5_gdp_scan {
    uint32_t n_tokens;
    uint32_t qk_heads;
    uint32_t v_heads;
    uint32_t qk_head_dim;
    uint32_t v_head_dim;
    uint32_t num_householder;
    float    decay_lower_bound;
    uint32_t save_t0;
};

/* Each column evolves independently. Give two columns to one SIMD
 * group and split their 128 rows across its lanes. This keeps the state
 * in registers and replaces the barriers inside every Householder step
 * with SIMD reductions. The two released models have the same layout. */
kernel void kernel_m5_gdp_scan_simd(
        constant ds4_metal_args_m5_gdp_scan & args,
        device const float4 *q, device const float4 *k, device const float2 *v,
        device const float *dec, device const float *beta,
        device const float *a_log, device const float *dt_bias,
        device float2 *state, device float2 *out, device float2 *snap,
        uint2 group [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint h = group.y, col = 4u * group.x + sg;
    const uint H = args.v_heads;
    device float2 *base = state + (h * 128u + 4u * lane) * 32u + col;
    float2 s[4];
    for (uint i = 0; i < 4; i++) s[i] = base[i * 32u];
    const float a = -exp(a_log[h]), b = dt_bias[h];
    const float lb = args.decay_lower_bound;
    for (uint t = 0; t < args.n_tokens; t++) {
        const uint row = t * H + h;
        const float ld = a * m5_softplus(dec[row] + b);
        const float decay = exp(lb < 0.0f ? max(ld, lb) : ld);
        for (uint i = 0; i < 4; i++) s[i] *= decay;
        for (uint u = 0; u < 3; u++) {
            const uint step = 3u * row + u;
            float4 key = k[step * 32u + lane];
            key *= rsqrt(simd_sum(dot(key, key)) + 1e-6f);
            float2 pred = 0;
            for (uint i = 0; i < 4; i++) pred += key[i] * s[i];
            const float2 delta = m5_sigmoid(beta[step]) * (v[step * 32u + col] - simd_sum(pred));
            for (uint i = 0; i < 4; i++) s[i] += key[i] * delta;
        }
        // Preserve the first token for a possible MTP rejection.
        if (args.save_t0 && t == 0) {
            device float2 *saved = snap + (base - state);
            for (uint i = 0; i < 4; i++) saved[i * 32u] = s[i];
        }
        float4 query = q[row * 32u + lane];
        query *= rsqrt(simd_sum(dot(query, query)) + 1e-6f) * rsqrt(128.0f);
        float2 sum = 0;
        for (uint i = 0; i < 4; i++) sum += query[i] * s[i];
        sum = simd_sum(sum);
        if (lane == 0) out[row * 32u + col] = sum;
    }
    for (uint i = 0; i < 4; i++) base[i * 32u] = s[i];
}

/* Session-batched kernel_m5_gdp_scan_simd: grid.z selects one independent
 * session; its state and MTP snapshot are declared kernel parameters
 * (selected by a local pointer array), because this driver only maps buffers
 * a kernel references. q/k/v/dec/beta/out are the packed batch slices, so
 * session s token t is row (s * n_tokens + t). a_log/dt_bias ride in the
 * setBytes args struct to stay within the 31 buffer-parameter limit. The
 * per-column recurrence is the released kernel's body, unchanged. */
struct ds4_metal_args_m5_gdp_scan_batch {
    uint32_t n_tokens;
    uint32_t qk_heads;
    uint32_t v_heads;
    uint32_t qk_head_dim;
    uint32_t v_head_dim;
    uint32_t num_householder;
    float    decay_lower_bound;
    uint32_t save_t0;
    uint32_t n_sessions;
    float    a_log[24];
    float    dt_bias[24];
};

kernel void kernel_m5_gdp_scan_simd_batch(
        constant ds4_metal_args_m5_gdp_scan_batch & args,
        device const float4 *q, device const float4 *k, device const float2 *v,
        device const float *dec, device const float *beta,
        device float2 *out,
        device float2 *st0, device float2 *st1, device float2 *st2, device float2 *st3,
        device float2 *st4, device float2 *st5, device float2 *st6, device float2 *st7,
        device float2 *st8, device float2 *st9, device float2 *st10, device float2 *st11,
        device float2 *sn0, device float2 *sn1, device float2 *sn2, device float2 *sn3,
        device float2 *sn4, device float2 *sn5, device float2 *sn6, device float2 *sn7,
        device float2 *sn8, device float2 *sn9, device float2 *sn10, device float2 *sn11,
        uint3 group [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint s = group.z;
    if (s >= args.n_sessions) return;
    device float2 *state[12] = { st0, st1, st2, st3, st4, st5, st6, st7,
                                 st8, st9, st10, st11 };
    device float2 *snap[12] = { sn0, sn1, sn2, sn3, sn4, sn5, sn6, sn7,
                                sn8, sn9, sn10, sn11 };
    const uint h = group.y, col = 4u * group.x + sg;
    const uint H = args.v_heads;
    device float2 *st = state[s];
    device float2 *base = st + (h * 128u + 4u * lane) * 32u + col;
    float2 sv[4];
    for (uint i = 0; i < 4; i++) sv[i] = base[i * 32u];
    const float a = -exp(args.a_log[h]), b = args.dt_bias[h];
    const float lb = args.decay_lower_bound;
    for (uint t = 0; t < args.n_tokens; t++) {
        const uint row = (s * args.n_tokens + t) * H + h;
        const float ld = a * m5_softplus(dec[row] + b);
        const float decay = exp(lb < 0.0f ? max(ld, lb) : ld);
        for (uint i = 0; i < 4; i++) sv[i] *= decay;
        for (uint u = 0; u < 3; u++) {
            const uint step = 3u * row + u;
            float4 key = k[step * 32u + lane];
            key *= rsqrt(simd_sum(dot(key, key)) + 1e-6f);
            float2 pred = 0;
            for (uint i = 0; i < 4; i++) pred += key[i] * sv[i];
            const float2 delta = m5_sigmoid(beta[step]) * (v[step * 32u + col] - simd_sum(pred));
            for (uint i = 0; i < 4; i++) sv[i] += key[i] * delta;
        }
        // Preserve the first token for a possible MTP rejection.
        if (args.save_t0 && t == 0) {
            device float2 *saved = snap[s] + (base - st);
            for (uint i = 0; i < 4; i++) saved[i * 32u] = sv[i];
        }
        float4 query = q[row * 32u + lane];
        query *= rsqrt(simd_sum(dot(query, query)) + 1e-6f) * rsqrt(128.0f);
        float2 sum = 0;
        for (uint i = 0; i < 4; i++) sum += query[i] * sv[i];
        sum = simd_sum(sum);
        if (lane == 0) out[row * 32u + col] = sum;
    }
    for (uint i = 0; i < 4; i++) base[i * 32u] = sv[i];
}

/* One threadgroup per V head h; threads_per_threadgroup = v_head_dim (32 or 64).
 * Thread j owns column j of S[h, 0..qk_d-1, j] in registers across all T tokens! */
kernel void kernel_m5_gdp_scan(
        constant ds4_metal_args_m5_gdp_scan & args,
        device const float *q,         /* [T][qk_h * qk_d] */
        device const float *k,         /* [T][qk_h * nh * qk_d] */
        device const float *v,         /* [T][v_h * nh * v_d] */
        device const float *dec_raw,   /* [T][v_h] */
        device const float *beta_raw,  /* [T][v_h * nh] */
        device const float *a_log,     /* [v_h] */
        device const float *dt_bias,   /* [v_h] */
        device float       *S_buf,     /* [v_h][qk_d][v_d] (updated in-place) */
        device float       *o_out,     /* [T][v_h * v_d] */
        device float       *S_snap_t0, /* [v_h][qk_d][v_d] (written after t==0 when save_t0!=0) */
        uint tgpig [[threadgroup_position_in_grid]],
        uint tid   [[thread_index_in_threadgroup]]) {
    const uint h = tgpig;
    const uint j = tid;
    const uint qk_d = args.qk_head_dim;
    const uint v_d = args.v_head_dim;
    if (h >= args.v_heads || j >= v_d) return;

    const uint group_rep = args.v_heads / args.qk_heads;
    const uint qkh = h / group_rep;
    const uint nh = args.num_householder;
    const uint qk_dim = args.qk_heads * qk_d;
    const uint v_dim = args.v_heads * v_d;
    const float q_scale = rsqrt((float)qk_d);
    const float a_exp = exp(a_log[h]);
    const float dt_b = dt_bias[h];
    const float lb = args.decay_lower_bound;

    /* Load column j of S[h] into thread-local storage (qk_d <= 128). */
    device float *Sh = S_buf + (uint64_t)h * qk_d * v_d;
    float s_col[128];
    for (uint i = 0; i < qk_d; i++) s_col[i] = Sh[i * v_d + j];

    /* Shared q/k normalized vectors for current step (qk_d <= 128). */
    threadgroup float q_norm[128];
    threadgroup float k_norm[128];
    threadgroup float red[64];

    for (uint t = 0; t < args.n_tokens; t++) {
        float ld = -a_exp * m5_softplus(dec_raw[(uint64_t)t * args.v_heads + h] + dt_b);
        if (lb < 0.0f && ld < lb) ld = lb;
        const float g_decay = exp(ld);

        /* Decay applied ONLY before u = 0 */
        for (uint i = 0; i < qk_d; i++) s_col[i] *= g_decay;

        for (uint u = 0; u < nh; u++) {
            device const float *ku = k + (uint64_t)t * nh * qk_dim + (uint64_t)(qkh * nh + u) * qk_d;
            float kss = 0.0f;
            for (uint i = j; i < qk_d; i += v_d) {
                const float kv = ku[i];
                k_norm[i] = kv;
                kss += kv * kv;
            }
            red[j] = kss;
            threadgroup_barrier(mem_flags::mem_threadgroup);
            for (uint s = v_d >> 1; s > 0; s >>= 1) {
                if (j < s) red[j] += red[j + s];
                threadgroup_barrier(mem_flags::mem_threadgroup);
            }
            const float kinv = rsqrt(red[0] + 1e-6f);
            for (uint i = j; i < qk_d; i += v_d) k_norm[i] *= kinv;
            threadgroup_barrier(mem_flags::mem_threadgroup);

            const float beta = m5_sigmoid(beta_raw[(uint64_t)t * nh * args.v_heads + h * nh + u]);
            const float vu_j = v[(uint64_t)t * nh * v_dim + (uint64_t)(h * nh + u) * v_d + j];

            float v_pred = 0.0f;
            for (uint i = 0; i < qk_d; i++) v_pred += s_col[i] * k_norm[i];
            const float diff = (vu_j - v_pred) * beta;
            for (uint i = 0; i < qk_d; i++) s_col[i] += k_norm[i] * diff;
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }

        /* L2-normalize q[t, qkh] and scale by 1/sqrt(qk_d), then readout */
        device const float *qt = q + (uint64_t)t * qk_dim + (uint64_t)qkh * qk_d;
        float qss = 0.0f;
        for (uint i = j; i < qk_d; i += v_d) {
            const float qv = qt[i];
            q_norm[i] = qv;
            qss += qv * qv;
        }
        red[j] = qss;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        for (uint s = v_d >> 1; s > 0; s >>= 1) {
            if (j < s) red[j] += red[j + s];
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
        const float qinv = rsqrt(red[0] + 1e-6f) * q_scale;
        for (uint i = j; i < qk_d; i += v_d) q_norm[i] *= qinv;
        threadgroup_barrier(mem_flags::mem_threadgroup);

        float acc = 0.0f;
        for (uint i = 0; i < qk_d; i++) acc += s_col[i] * q_norm[i];
        o_out[(uint64_t)t * v_dim + (uint64_t)h * v_d + j] = acc;
        if (t == 0u && args.save_t0 != 0u) {
            device float *Ssnap = S_snap_t0 + (uint64_t)h * qk_d * v_d;
            for (uint i = 0; i < qk_d; i++) Ssnap[i * v_d + j] = s_col[i];
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }

    for (uint i = 0; i < qk_d; i++) Sh[i * v_d + j] = s_col[i];
}

/* --- 7. Gated DeltaProduct: Mamba2 Grouped Gated RMSNorm ---------------- */

struct ds4_metal_args_m5_gdp_gnorm {
    uint32_t n_tokens;
    uint32_t n_groups;
    uint32_t group_size;
    float    eps;
};

kernel void kernel_m5_gdp_gated_rms(
        constant ds4_metal_args_m5_gdp_gnorm & args,
        device const float *o,      /* [T][v_dim] */
        device const float *gate,   /* [T][v_dim] */
        device const float *norm_w, /* [v_dim] */
        device float       *out,    /* [T][v_dim] */
        uint2 tgpig  [[threadgroup_position_in_grid]],
        uint  tid    [[thread_index_in_threadgroup]],
        uint2 tg_sz2 [[threads_per_threadgroup]]) {
    const uint tg_sz = tg_sz2.x;
    const uint g = tgpig.x;
    const uint t = tgpig.y;
    if (g >= args.n_groups || t >= args.n_tokens) return;

    const uint GS = args.group_size;
    const uint v_dim = args.n_groups * GS;
    const uint64_t base = (uint64_t)t * v_dim + (uint64_t)g * GS;

    float ss = 0.0f;
    for (uint i = tid; i < GS; i += tg_sz) {
        const float gv = o[base + i] * m5_silu(gate[base + i]);
        out[base + i] = gv;
        ss += gv * gv;
    }

    threadgroup float smem[128];
    smem[tid] = ss;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (uint s = tg_sz >> 1; s > 0; s >>= 1) {
        if (tid < s) smem[tid] += smem[tid + s];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }

    const float inv = rsqrt(smem[0] / (float)GS + args.eps);
    const uint wbase = g * GS;
    for (uint i = tid; i < GS; i += tg_sz) {
        out[base + i] = out[base + i] * inv * norm_w[wbase + i];
    }
}

/* --- 8. NoPE MQA KV Store, DSA Indexer Top-K, and Attention ------------- */

struct ds4_metal_args_m5_kv_store {
    uint32_t n_tokens;
    uint32_t kv_dim;
    uint32_t pos0;
};

template<typename T>
kernel void kernel_m5_kv_store(
        constant ds4_metal_args_m5_kv_store & args,
        device const float *k_in,
        device const float *v_in,
        device T           *kv_k,
        device T           *kv_v,
        uint2 gid [[thread_position_in_grid]]) {
    const uint d = gid.x;
    const uint t = gid.y;
    if (d >= args.kv_dim || t >= args.n_tokens) return;
    const uint64_t src = (uint64_t)t * args.kv_dim + d;
    const uint64_t dst = (uint64_t)(args.pos0 + t) * args.kv_dim + d;
    kv_k[dst] = m5_cache_value<T>(k_in[src]);
    kv_v[dst] = m5_cache_value<T>(v_in[src]);
}

struct ds4_metal_args_m5_dsa_select {
    uint32_t n_tokens;
    uint32_t pos0;
    uint32_t idx_heads;
    uint32_t idx_head_dim;
    uint32_t top_k;
};

/* Share 32 keys across Q query heads. Slide the final tile inward so every
 * matrix load stays in bounds, and store only this tile's causal scores. */
template<typename T, uint Q, bool QueryFirst = false>
kernel void kernel_m5_dsa_scores_mm(
        constant ds4_metal_args_m5_dsa_select &a,
        device const float *qi, device const float *wi,
        device const T *keys, device float *scores,
        uint2 group [[threadgroup_position_in_grid]],
        ushort tid [[thread_index_in_threadgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    if (QueryFirst) group = group.yx;
    const uint stride = a.pos0 + a.n_tokens;
    const uint nq = Q / a.idx_heads;
    const uint t0 = min(group.y * nq, a.n_tokens - nq);
    const uint j0 = min(group.x * 32u, stride - 32u);
    if (group.x * 32u >= a.pos0 + t0 + nq || a.pos0 + t0 + nq <= a.top_k) return;

    simdgroup_float8x8 acc[Q / 8];
    for (uint i = 0; i < Q / 8; i++) acc[i] = make_filled_simdgroup_matrix<float, 8, 8>(0);
    for (uint k = 0; k < 128; k += 8) {
        simdgroup_matrix<T, 8, 8> key;
        simdgroup_load(key, keys + (j0 + sg * 8) * 128 + k, 128, 0, true);
        for (uint i = 0; i < Q / 8; i++) {
            simdgroup_float8x8 q;
            simdgroup_load(q, qi + (t0 * a.idx_heads + i * 8) * 128 + k, 128, 0, false);
            simdgroup_multiply_accumulate(acc[i], q, key, acc[i]);
        }
    }
    threadgroup float partial[Q * 32];
    for (uint i = 0; i < Q / 8; i++)
        simdgroup_store(acc[i], partial + i * 256 + sg * 8, 32, 0, false);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    const uint j = j0 + tid % 32;
    if (j < group.x * 32u) return;
    for (uint r = tid / 32; r < nq; r += 4) {
        const uint t = t0 + r;
        if (t < group.y * nq || j > a.pos0 + t || a.pos0 + t < a.top_k) continue;
        float score = 0;
        for (uint h = 0; h < a.idx_heads; h++)
            score += wi[t * a.idx_heads + h] * max(0.0f, partial[(r * a.idx_heads + h) * 32 + tid % 32]);
        scores[t * stride + j] = score * rsqrt((float)(a.idx_heads * 128));
    }
}

template [[host_name("kernel_m5_dsa_scores_mm")]] kernel decltype(kernel_m5_dsa_scores_mm<float, 32>) kernel_m5_dsa_scores_mm<float, 32>;
template [[host_name("kernel_m5_dsa_scores_mm_f16")]] kernel decltype(kernel_m5_dsa_scores_mm<half, 32>) kernel_m5_dsa_scores_mm<half, 32>;
template [[host_name("kernel_m5_dsa_scores_mm128")]] kernel decltype(kernel_m5_dsa_scores_mm<float, 128>) kernel_m5_dsa_scores_mm<float, 128>;
template [[host_name("kernel_m5_dsa_scores_mm128_f16")]] kernel decltype(kernel_m5_dsa_scores_mm<half, 128>) kernel_m5_dsa_scores_mm<half, 128>;
template [[host_name("kernel_m5_dsa_scores_mm_query_first")]] kernel decltype(kernel_m5_dsa_scores_mm<float, 32, true>) kernel_m5_dsa_scores_mm<float, 32, true>;
template [[host_name("kernel_m5_dsa_scores_mm_query_first_f16")]] kernel decltype(kernel_m5_dsa_scores_mm<half, 32, true>) kernel_m5_dsa_scores_mm<half, 32, true>;

/* One SIMD group scores one key. Selection sees only the causal prefix. */
template<typename T>
kernel void kernel_m5_dsa_scores(
        constant ds4_metal_args_m5_dsa_select & args,
        device const float *qi, device const float *wi,
        device const T *idx_k, device float *scores,
        uint2 group [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint t = group.y, j = group.x * 8u + sg;
    const uint stride = args.pos0 + args.n_tokens;
    if (j > args.pos0 + t || args.pos0 + t < args.top_k) return;
    device float *row = scores + (uint64_t)t * stride;
    const uint ih = args.idx_heads, id = args.idx_head_dim;
    device const T *key = idx_k + (uint64_t)j * id;
    float score = 0.0f;
    for (uint h = 0; h < ih; h++) {
        const uint64_t qh = (uint64_t)t * ih + h;
        float sum = 0.0f;
        for (uint d = lane; d < id; d += 32u) sum += qi[qh * id + d] * float(key[d]);
        score += wi[qh] * max(0.0f, simd_sum(sum));
    }
    if (lane == 0) row[j] = score * rsqrt((float)(ih * id));
}

/* The arithmetic of kernel_m5_dsa_scores for 128-wide keys. Each lane keeps
 * its query dimensions in registers and each SIMD group walks many keys,
 * instead of reloading the query for every key. A runtime head count would
 * move the query array to stack memory. */
template<typename T, uint IH>
kernel void kernel_m5_dsa_scores_rows(
        constant ds4_metal_args_m5_dsa_select & args,
        device const float *qi, device const float *wi,
        device const T *idx_k, device float *scores,
        uint2 group [[threadgroup_position_in_grid]],
        uint2 groups [[threadgroups_per_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint t = group.y;
    if (args.pos0 + t < args.top_k) return;
    const uint stride = args.pos0 + args.n_tokens, n = args.pos0 + t + 1;
    float q[IH][4], w[IH];
    for (uint h = 0; h < IH; h++) {
        w[h] = wi[t * IH + h];
        for (uint i = 0; i < 4; i++) q[h][i] = qi[(t * IH + h) * 128u + lane + 32u * i];
    }
    const float scale = rsqrt((float)(IH * 128u));
    device float *row = scores + (uint64_t)t * stride;
    for (uint j = group.x * 8u + sg; j < n; j += groups.x * 8u) {
        device const T *key = idx_k + (uint64_t)j * 128u;
        float k[4];
        for (uint i = 0; i < 4; i++) k[i] = float(key[lane + 32u * i]);
        float score = 0.0f;
        for (uint h = 0; h < IH; h++) {
            float sum = 0.0f;
            for (uint i = 0; i < 4; i++) sum += q[h][i] * k[i];
            score += w[h] * max(0.0f, simd_sum(sum));
        }
        if (lane == 0) row[j] = score * scale;
    }
}

/* Giorgio Oppo's two-row scorer from #1465. Keep the same dot and head order. */
template<typename T, uint H>
kernel void kernel_m5_dsa_scores_decode(
        constant ds4_metal_args_m5_dsa_select &a,
        device const float *qi, device const float *wi,
        device const T *keys, device float *scores,
        uint group [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint j = group * 8u + sg;
    const uint width = a.pos0 + a.n_tokens;
    if (j >= width) return;
    float key[4];
    FOR_UNROLL (uint i = 0; i < 4; i++) key[i] = float(keys[(uint64_t)j * 128 + i * 32 + lane]);
    for (uint t = 0; t < a.n_tokens; t++) {
        if (j > a.pos0 + t) continue;
        float score = 0.0f;
        FOR_UNROLL (uint h = 0; h < H; h++) {
            const uint qh = t * H + h;
            float dot = 0.0f;
            FOR_UNROLL (uint i = 0; i < 4; i++) dot += qi[qh * 128 + i * 32 + lane] * key[i];
            score += wi[qh] * max(0.0f, simd_sum(dot));
        }
        if (!lane) scores[(uint64_t)t * width + j] = score * rsqrt((float)(a.idx_heads * a.idx_head_dim));
    }
}

template [[host_name("kernel_m5_dsa_scores_rows4")]] kernel decltype(kernel_m5_dsa_scores_rows<float, 4>) kernel_m5_dsa_scores_rows<float, 4>;
template [[host_name("kernel_m5_dsa_scores_rows4_f16")]] kernel decltype(kernel_m5_dsa_scores_rows<half, 4>) kernel_m5_dsa_scores_rows<half, 4>;
template [[host_name("kernel_m5_dsa_scores_rows8")]] kernel decltype(kernel_m5_dsa_scores_rows<float, 8>) kernel_m5_dsa_scores_rows<float, 8>;
template [[host_name("kernel_m5_dsa_scores_rows8_f16")]] kernel decltype(kernel_m5_dsa_scores_rows<half, 8>) kernel_m5_dsa_scores_rows<half, 8>;
template [[host_name("kernel_m5_dsa_scores_nano")]] kernel decltype(kernel_m5_dsa_scores_decode<float, 4>) kernel_m5_dsa_scores_decode<float, 4>;
template [[host_name("kernel_m5_dsa_scores_nano_f16")]] kernel decltype(kernel_m5_dsa_scores_decode<half, 4>) kernel_m5_dsa_scores_decode<half, 4>;
template [[host_name("kernel_m5_dsa_scores_flash")]] kernel decltype(kernel_m5_dsa_scores_decode<float, 8>) kernel_m5_dsa_scores_decode<float, 8>;
template [[host_name("kernel_m5_dsa_scores_flash_f16")]] kernel decltype(kernel_m5_dsa_scores_decode<half, 8>) kernel_m5_dsa_scores_decode<half, 8>;

/* Fast math can drop a floating-point zero check. Both signs must tie. */
static inline uint m5_score_key(float x) {
    const uint raw = as_type<uint>(x);
    const uint bits = raw == 0x80000000u ? 0u : raw;
    return bits ^ ((bits >> 31) ? ~0u : 0x80000000u);
}

template<uint Threads>
kernel void kernel_m5_dsa_select(
        constant ds4_metal_args_m5_dsa_select & args,
        device const float *scores, device int32_t *sel,
        uint t [[threadgroup_position_in_grid]],
        uint tid [[thread_index_in_threadgroup]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint n = args.pos0 + t + 1, k = args.top_k;
    if (n <= k) return;
    device const float *row = scores + (uint64_t)t * (args.pos0 + args.n_tokens);
    device int32_t *dst = sel + (uint64_t)t * k;
    /* Long rows use 12/10/10 bits. Save the first cutoff bin during the
     * second pass so the last pass can skip the full row when it fits. */
    constexpr bool wide = Threads == 1024;
    constexpr uint rounds = wide ? 3 : 4;
    constexpr uint step_bits = wide ? 10 : 8;
    constexpr uint first_bins = wide ? 4096 : 256;
    constexpr uint capacity = wide ? 3072 : 1;
    threadgroup atomic_uint bins[first_bins], cursor;
    threadgroup uint keys[capacity];
    threadgroup uint threshold, need, cutoff_count;
    if (tid == 0) {
        threshold = 0;
        need = k;
        cutoff_count = 0;
        atomic_store_explicit(&cursor, 0u, memory_order_relaxed);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    #pragma unroll
    for (uint pass = 0; pass < rounds; pass++) {
        const uint nb = pass ? (1u << step_bits) : first_bins;
        const uint shift = (rounds - 1 - pass) * step_bits;
        const uint mask = pass ? (~0u << (shift + step_bits)) : 0u;
        for (uint b = tid; b < nb; b += Threads)
            atomic_store_explicit(&bins[b], 0u, memory_order_relaxed);
        threadgroup_barrier(mem_flags::mem_threadgroup);
        const bool compact = wide && cutoff_count <= capacity;
        const bool local = compact && pass == 2;
        const uint len = local ? cutoff_count : n;
        for (uint j = tid; j < len; j += Threads) {
            const uint key = local ? keys[j] : m5_score_key(row[j]);
            if ((key & mask) != threshold) continue;
            atomic_fetch_add_explicit(&bins[(key >> shift) & (nb - 1)], 1u, memory_order_relaxed);
            if (compact && pass == 1)
                keys[atomic_fetch_add_explicit(&cursor, 1u, memory_order_relaxed)] = key;
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
        if (sg == 0) {
            uint left = need;
            for (int b = int(nb) - 1; b >= 0; b -= 32) {
                const uint value = atomic_load_explicit(&bins[b - lane], memory_order_relaxed);
                const uint prior = simd_prefix_exclusive_sum(value);
                if (prior < left && prior + value >= left) {
                    threshold |= uint(b - lane) << shift;
                    need = left - prior;
                    if (wide && pass == 0) cutoff_count = value;
                }
                const uint step = simd_sum(value);
                if (step >= left) break;
                left -= step;
            }
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    // Reserve the last 'need' slots for ties. Each SIMD group computes
    // local ranks. Prefix sums of the group counts make the ranks global.
    threadgroup uint2 counts[Threads / 32];
    uint2 base = uint2(0, k - need);
    for (uint start = 0; start < n; start += Threads) {
        const uint j = start + tid;
        const uint key = j < n ? m5_score_key(row[j]) : 0;
        const uint2 take = uint2(key > threshold, key == threshold && j < n);
        const uint2 rank = simd_prefix_exclusive_sum(take);
        const uint2 count = simd_sum(take);
        if (lane == 0) counts[sg] = count;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        uint2 pos = base + rank;
        if (Threads == 1024) {
            const uint2 c = counts[lane];
            pos += simd_shuffle(simd_prefix_exclusive_sum(c), sg);
            base += simd_sum(c);
        } else {
            for (uint i = 0; i < Threads / 32; i++) {
                if (i < sg) pos += counts[i];
                base += counts[i];
            }
        }
        if (take.x) dst[pos.x] = (int)j;
        if (take.y && pos.y < k) dst[pos.y] = (int)j;
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

template [[host_name("kernel_m5_dsa_select")]] kernel decltype(kernel_m5_dsa_select<256>) kernel_m5_dsa_select<256>;
template [[host_name("kernel_m5_dsa_select1024")]] kernel decltype(kernel_m5_dsa_select<1024>) kernel_m5_dsa_select<1024>;

/* The same selection for one or two decode rows across many threadgroups.
 * Each group owns a contiguous range of positions. Four histogram passes find
 * the same threshold, then each group writes its winners from an offset. */
struct ds4_metal_args_m5_dsa_pass {
    uint32_t n_tokens;
    uint32_t pos0;
    uint32_t idx_heads;
    uint32_t idx_head_dim;
    uint32_t top_k;
    uint32_t shift;
};

struct m5_dsa_pick_state {
    uint threshold;
    uint need;
    atomic_uint hist[256];
};

static inline uint2 m5_dsa_range(uint n, uint g, uint groups) {
    const uint len = (n + groups - 1u) / groups;
    return uint2(min(n, g * len), min(n, (g + 1u) * len));
}

kernel void kernel_m5_dsa_hist(
        constant ds4_metal_args_m5_dsa_pass & args,
        device const float *scores, device m5_dsa_pick_state *state,
        uint2 group [[threadgroup_position_in_grid]], uint2 groups [[threadgroups_per_grid]],
        uint tid [[thread_index_in_threadgroup]]) {
    const uint t = group.y, n = args.pos0 + t + 1, shift = args.shift;
    if (n <= args.top_k) return;
    device const float *row = scores + (uint64_t)t * (args.pos0 + args.n_tokens);
    threadgroup atomic_uint bins[256];
    atomic_store_explicit(&bins[tid], 0u, memory_order_relaxed);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    const uint mask = shift == 24 ? 0u : (~0u << (shift + 8));
    const uint threshold = shift == 24 ? 0u : state[t].threshold;
    const uint2 r = m5_dsa_range(n, group.x, groups.x);
    for (uint j = r.x + tid; j < r.y; j += 256) {
        const uint key = m5_score_key(row[j]);
        if ((key & mask) == threshold)
            atomic_fetch_add_explicit(&bins[(key >> shift) & 255], 1u, memory_order_relaxed);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    const uint c = atomic_load_explicit(&bins[tid], memory_order_relaxed);
    if (c) atomic_fetch_add_explicit(&state[t].hist[tid], c, memory_order_relaxed);
}

/* The bin scan of kernel_m5_dsa_select over the summed histogram. It clears
 * the histogram for the next pass. */
kernel void kernel_m5_dsa_pick(
        constant ds4_metal_args_m5_dsa_pass & args, device m5_dsa_pick_state *state,
        uint t [[threadgroup_position_in_grid]], ushort lane [[thread_index_in_simdgroup]]) {
    if (args.pos0 + t + 1 <= args.top_k) return;
    device m5_dsa_pick_state *s = state + t;
    const uint shift = args.shift;
    uint threshold = shift == 24 ? 0u : s->threshold, need = shift == 24 ? args.top_k : s->need;
    uint left = need;
    for (int b = 255; b >= 0; b -= 32) {
        const uint value = atomic_load_explicit(&s->hist[b - lane], memory_order_relaxed);
        const uint prior = simd_prefix_exclusive_sum(value);
        if (prior < left && prior + value >= left) {
            threshold |= uint(b - lane) << shift;
            need = left - prior;
        }
        const uint step = simd_sum(value);
        if (step >= left) break;
        left -= step;
    }
    threshold = simd_max(threshold);
    need = simd_min(need);
    for (uint b = lane; b < 256; b += 32) atomic_store_explicit(&s->hist[b], 0u, memory_order_relaxed);
    if (lane == 0) { s->threshold = threshold; s->need = need; }
}

kernel void kernel_m5_dsa_count(
        constant ds4_metal_args_m5_dsa_select & args,
        device const float *scores, device const m5_dsa_pick_state *state, device uint2 *counts,
        uint2 group [[threadgroup_position_in_grid]], uint2 groups [[threadgroups_per_grid]],
        uint tid [[thread_index_in_threadgroup]], ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint t = group.y, n = args.pos0 + t + 1;
    if (n <= args.top_k) return;
    device const float *row = scores + (uint64_t)t * (args.pos0 + args.n_tokens);
    const uint threshold = state[t].threshold;
    const uint2 r = m5_dsa_range(n, group.x, groups.x);
    uint2 c = 0;
    for (uint j = r.x + tid; j < r.y; j += 256) {
        const uint key = m5_score_key(row[j]);
        c += uint2(key > threshold, key == threshold);
    }
    c = simd_sum(c);
    threadgroup uint2 part[8];
    if (lane == 0) part[sg] = c;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if (tid == 0) {
        uint2 total = 0;
        for (uint i = 0; i < 8; i++) total += part[i];
        counts[t * groups.x + group.x] = total;
    }
}

/* The collection loop of kernel_m5_dsa_select, started at this group's offset. */
kernel void kernel_m5_dsa_write(
        constant ds4_metal_args_m5_dsa_select & args,
        device const float *scores, device const m5_dsa_pick_state *state,
        device const uint2 *counts, device int32_t *sel,
        uint2 group [[threadgroup_position_in_grid]], uint2 groups [[threadgroups_per_grid]],
        uint tid [[thread_index_in_threadgroup]], ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint t = group.y, n = args.pos0 + t + 1, k = args.top_k;
    if (n <= k) return;
    device const float *row = scores + (uint64_t)t * (args.pos0 + args.n_tokens);
    device int32_t *dst = sel + (uint64_t)t * k;
    const uint threshold = state[t].threshold, need = state[t].need;
    uint2 base = uint2(0, k - need);
    for (uint g = 0; g < group.x; g++) base += counts[t * groups.x + g];
    const uint2 r = m5_dsa_range(n, group.x, groups.x);
    threadgroup uint2 part[8];
    for (uint start = r.x; start < r.y; start += 256) {
        const uint j = start + tid;
        const uint key = j < r.y ? m5_score_key(row[j]) : 0;
        const uint2 take = uint2(key > threshold, key == threshold && j < r.y);
        const uint2 rank = simd_prefix_exclusive_sum(take);
        const uint2 count = simd_sum(take);
        if (lane == 0) part[sg] = count;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        uint2 pos = base + rank;
        for (uint i = 0; i < 8; i++) {
            if (i < sg) pos += part[i];
            base += part[i];
        }
        if (take.x) dst[pos.x] = (int)j;
        if (take.y && pos.y < k) dst[pos.y] = (int)j;
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

struct ds4_metal_args_m5_attn {
    uint32_t n_tokens;
    uint32_t pos0;
    uint32_t n_heads;
    uint32_t n_kv_heads;
    uint32_t head_dim;
    uint32_t dsa_top_k; /* 0 = dense causal, >0 = sparse sel */
};

/* Both models share one key and value head. Two adjacent query heads
 * use the same positions and softmax schedule, so load each K/V just once. */
template<typename T>
kernel void kernel_m5_attn_pair(
        constant ds4_metal_args_m5_attn &a,
        device const float *q, device const T *kv_k, device const T *kv_v,
        device const int *sel, device float *out,
        uint3 group [[threadgroup_position_in_grid]], uint3 grid [[threadgroups_per_grid]],
        uint tid [[thread_index_in_threadgroup]]) {
    const uint t = group.y, h = 2 * group.x;
    const uint count = a.pos0 + t + 1, lane = tid % 32, sg = tid / 32;
    const bool sparse = a.dsa_top_k && count > a.dsa_top_k;
    const uint n = sparse ? a.dsa_top_k : count;
    const uint row = (t * a.n_heads + h) * 256;
    float2 query[8], acc[8] = {};
    for (uint i = 0; i < 8; i++) {
        const uint p = row + 32 * i + lane;
        query[i] = float2(q[p], q[p+256]) * (1.0f / 16);
    }
    float2 peak = -FLT_MAX, den = 0;
    /* Match the single-head walk even when a verify pair straddles 256 keys. */
    const uint parts = n <= 256 ? 1 : grid.z;
    const uint first = group.z < parts ? group.z * 8 + sg : n;
    const uint step = 8 * parts;
    /* Hide the next index load in split decode. Prefill loses throughput with lookahead. */
    const bool lookahead = sparse && grid.z > 1;
    uint key = lookahead && first < n ? (uint)sel[t * a.dsa_top_k + first] : first;
    for (uint s = first; s < n; s += step) {
        const uint j = lookahead ? key : (sparse ? (uint)sel[t * a.dsa_top_k + s] : s);
        if (lookahead && s + step < n) key = (uint)sel[t * a.dsa_top_k + s + step];
        const uint base = j * 256 + lane;
        float2 prod = 0;
        for (uint i = 0; i < 8; i++) prod += query[i] * float(kv_k[base + 32*i]);
        const float2 score = simd_sum(prod);
        const float2 next = max(peak, score);
        const float2 alpha = exp(peak - next), beta = exp(score - next);
        for (uint i = 0; i < 8; i++) acc[i] = acc[i] * alpha + beta * float(kv_v[base + 32*i]);
        den = den * alpha + beta;
        peak = next;
    }
    threadgroup float2 part[8][256], high[8], weight[8];
    if (!lane) { high[sg] = peak; weight[sg] = den; }
    for (uint i = 0; i < 8; i++) part[sg][32*i + lane] = acc[i];
    threadgroup_barrier(mem_flags::mem_threadgroup);
    float2 m = high[0];
    for (uint i = 1; i < 8; i++) m = max(m, high[i]);
    float2 total = 0, val = 0;
    for (uint i = 0; i < 8; i++) {
        const float2 f = exp(high[i] - m);
        total += f * weight[i];
        val += f * part[i][tid];
    }
    if (grid.z > 1) {
        device float *p = out + ((t * a.n_heads + h) * grid.z + group.z) * 258;
        device float *other = p + grid.z * 258;
        p[tid] = val.x;
        other[tid] = val.y;
        if (tid == 0) {
            p[256] = m.x;     p[257] = total.x;
            other[256] = m.y; other[257] = total.y;
        }
        return;
    }
    out[row + tid] = val.x / total.x;
    out[row + 256 + tid] = val.y / total.y;
}

/* kernel_m5_attn_pair for four adjacent query heads: each K/V row is read
 * once for four heads. Every head runs the same operations in the same order
 * as in kernel_m5_attn_pair (float4 lanes instead of float2), so results are
 * identical. The partials are merged in two 16 KiB passes (heads 0-1, 2-3).
 * T follows the attention cache type: float, or half for the F16 default. */
template<typename T>
kernel void kernel_m5_attn_quad(
        constant ds4_metal_args_m5_attn &a,
        device const float *q, device const T *kv_k, device const T *kv_v,
        device const int *sel, device float *out,
        uint2 group [[threadgroup_position_in_grid]], uint tid [[thread_index_in_threadgroup]]) {
    const uint t = group.y, h = 4 * group.x;
    const uint count = a.pos0 + t + 1, lane = tid % 32, sg = tid / 32;
    const bool sparse = a.dsa_top_k && count > a.dsa_top_k;
    const uint n = sparse ? a.dsa_top_k : count;
    const uint row = (t * a.n_heads + h) * 256;
    float4 query[8], acc[8] = {};
    for (uint i = 0; i < 8; i++) {
        const uint p = row + 32 * i + lane;
        query[i] = float4(q[p], q[p+256], q[p+512], q[p+768]) * (1.0f / 16);
    }
    float4 peak = -INFINITY, den = 0;
    for (uint s = sg; s < n; s += 8) {
        const uint j = sparse ? (uint)sel[t * a.dsa_top_k + s] : s;
        const uint base = j * 256 + lane;
        float4 prod = 0;
        for (uint i = 0; i < 8; i++) prod += query[i] * float(kv_k[base + 32*i]);
        const float4 score = simd_sum(prod);
        const float4 next = max(peak, score);
        const float4 alpha = exp(peak - next), beta = exp(score - next);
        for (uint i = 0; i < 8; i++) acc[i] = acc[i] * alpha + beta * float(kv_v[base + 32*i]);
        den = den * alpha + beta;
        peak = next;
    }
    threadgroup float2 part[8][256], high[8], weight[8];
    for (uint half_ = 0; half_ < 2; half_++) {
        if (!lane) {
            high[sg] = half_ ? peak.zw : peak.xy;
            weight[sg] = half_ ? den.zw : den.xy;
        }
        for (uint i = 0; i < 8; i++) part[sg][32*i + lane] = half_ ? acc[i].zw : acc[i].xy;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        float2 m = high[0];
        for (uint i = 1; i < 8; i++) m = max(m, high[i]);
        float2 total = 0, val = 0;
        for (uint i = 0; i < 8; i++) {
            const float2 f = exp(high[i] - m);
            total += f * weight[i];
            val += f * part[i][tid];
        }
        const uint orow = row + half_ * 512;
        out[orow + tid] = val.x / total.x;
        out[orow + 256 + tid] = val.y / total.y;
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

template [[host_name("kernel_m5_attn_quad")]]
kernel decltype(kernel_m5_attn_quad<float>) kernel_m5_attn_quad<float>;
template [[host_name("kernel_m5_attn_quad_f16")]]
kernel decltype(kernel_m5_attn_quad<half>) kernel_m5_attn_quad<half>;

/* One threadgroup per (head h, token t).
 * Online softmax over causal (or DSA-selected) keys. */
// Merge the unnormalized partials from independent walks over the keys.
kernel void kernel_m5_attn_merge(
        constant uint &count, device const float *parts, device float *out,
        uint row [[threadgroup_position_in_grid]], uint d [[thread_index_in_threadgroup]]) {
    device const float *p = parts + row * count * 258;
    float peak = -FLT_MAX;
    for (uint i = 0; i < count; i++) peak = max(peak, p[i*258 + 256]);
    float den = 0, val = 0;
    for (uint i = 0; i < count; i++, p += 258) {
        const float a = exp(p[256] - peak);
        val += a * p[d];
        den += a * p[257];
    }
    out[row * 256 + d] = val / den;
}

template<typename T>
kernel void kernel_m5_attn_nope_mqa(
        constant ds4_metal_args_m5_attn & args,
        device const float   *q,    /* [T][H * HD] */
        device const T       *kv_k, /* [cap][KV_H * HD] */
        device const T       *kv_v, /* [cap][KV_H * HD] */
        device const int32_t *sel,  /* [T][dsa_top_k] (when dsa_top_k > 0) */
        device float         *out,  /* [T][H * HD] */
        uint3 tgpig  [[threadgroup_position_in_grid]],
        uint3 grid   [[threadgroups_per_grid]],
        uint  tid    [[thread_index_in_threadgroup]],
        uint3 tg_sz2 [[threads_per_threadgroup]]) {
    const uint tg_sz = tg_sz2.x;
    const uint h = tgpig.x;
    const uint t = tgpig.y;
    if (h >= args.n_heads || t >= args.n_tokens) return;

    const uint HD = args.head_dim;
    const uint KV_H = args.n_kv_heads;
    const uint KV_DIM = KV_H * HD;
    const uint kvh = h / (args.n_heads / KV_H);
    const float scale = rsqrt((float)HD);
    const uint n_causal = args.pos0 + t + 1u;
    const bool use_sel = (args.dsa_top_k > 0u) && (n_causal > args.dsa_top_k);
    const uint n_keys = use_sel ? args.dsa_top_k : n_causal;

    device const float *qh = q + (uint64_t)t * args.n_heads * HD + (uint64_t)h * HD;
    device const int32_t *selt = use_sel ? (sel + (uint64_t)t * args.dsa_top_k) : nullptr;

    /* Both released models use 256-wide heads. Eight SIMD groups process
     * independent key subsequences and merge their softmaxes just once.
     * Each lane owns the same eight dimensions throughout the inner loop. */
    if (HD == 256u) {
        const uint lane = tid % 32u, sg = tid / 32u;
        float query[8], acc[8] = {};
        for (uint i = 0; i < 8; i++) query[i] = qh[32u * i + lane] * scale;
        float peak = -FLT_MAX, den = 0;
        const uint parts = n_keys <= 256 ? 1 : grid.z;
        const uint first = tgpig.z < parts ? tgpig.z * 8u + sg : n_keys;
        for (uint s = first; s < n_keys; s += parts * 8u) {
            const uint j = use_sel ? (uint)selt[s] : s;
            const uint64_t base = (uint64_t)j * KV_DIM + kvh * 256u + lane;
            float prod = 0;
            for (uint i = 0; i < 8; i++) prod += query[i] * float(kv_k[base + 32u * i]);
            const float score = simd_sum(prod);
            const float next = max(peak, score);
            const float a = exp(peak - next), b = exp(score - next);
            for (uint i = 0; i < 8; i++)
                acc[i] = acc[i] * a + b * float(kv_v[base + 32u * i]);
            den = den * a + b;
            peak = next;
        }
        threadgroup float part[8][256];
        threadgroup float2 stats[8];
        if (lane == 0u) stats[sg] = float2(peak, den);
        for (uint i = 0; i < 8; i++) part[sg][32u * i + lane] = acc[i];
        threadgroup_barrier(mem_flags::mem_threadgroup);
        float m = stats[0].x;
        for (uint i = 1; i < 8; i++) m = max(m, stats[i].x);
        float total = 0, sum = 0;
        for (uint i = 0; i < 8; i++) {
            const float scale_i = exp(stats[i].x - m);
            total += scale_i * stats[i].y;
            sum += scale_i * part[i][tid];
        }
        const uint row = t * args.n_heads + h;
        if (grid.z == 1) {
            out[row * 256u + tid] = sum / total;
        } else {
            device float *p = out + (row * grid.z + tgpig.z) * 258u;
            p[tid] = sum;
            if (tid == 0) { p[256] = m; p[257] = total; }
        }
        return;
    }

    /* Load qh into threadgroup memory (HD <= 256) */
    threadgroup float q_sh[256];
    for (uint d = tid; d < HD; d += tg_sz) q_sh[d] = qh[d] * scale;
    threadgroup_barrier(mem_flags::mem_threadgroup);

    /* Each thread accumulates up to 4 dims of output (HD <= 256, tg_sz >= 64) */
    float o_acc[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    float m_run = -3.402823466e+38f;
    float l_run = 0.0f;

    threadgroup float red[256];
    for (uint s = 0; s < n_keys; s++) {
        const uint j = use_sel ? (uint)selt[s] : s;
        device const T *kj = kv_k + (uint64_t)j * KV_DIM + (uint64_t)kvh * HD;
        device const T *vj = kv_v + (uint64_t)j * KV_DIM + (uint64_t)kvh * HD;

        float dot = 0.0f;
        for (uint d = tid; d < HD; d += tg_sz) dot += q_sh[d] * float(kj[d]);
        red[tid] = dot;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        for (uint st = tg_sz >> 1; st > 0; st >>= 1) {
            if (tid < st) red[tid] += red[tid + st];
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
        const float score = red[0];
        const float m_new = max(m_run, score);
        const float alpha = m_run > -1.0e30f ? exp(m_run - m_new) : 0.0f;
        const float p = exp(score - m_new);
        l_run = l_run * alpha + p;
        m_run = m_new;

        uint slot = 0;
        for (uint d = tid; d < HD; d += tg_sz, slot++) {
            o_acc[slot] = o_acc[slot] * alpha + p * float(vj[d]);
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }

    device float *oh = out + (uint64_t)t * args.n_heads * HD + (uint64_t)h * HD;
    const float inv_l = l_run > 0.0f ? (1.0f / l_run) : 0.0f;
    uint slot = 0;
    for (uint d = tid; d < HD; d += tg_sz, slot++) {
        oh[d] = o_acc[slot] * inv_l;
    }
}

/* F32 matrix-vector product for several activation rows at once. For each
 * row it repeats kernel_mul_mv_t_t_4 (NR0 = 2) exactly: the same lane walk
 * over 32-value blocks, the same partial sums, simd_sum and cross-group
 * reduction, so results are bit-identical. The weights of a block are read
 * once for M5_MVT rows instead of once per row.
 * Grid: (ceil(ne01 / 2), ceil(n_tok / M5_MVT)); threads (32, nsg). */
#define M5_MVT 8u
struct ds4_metal_args_m5_mvt {
    uint32_t ne00;
    uint32_t ne01;
    uint32_t n_tok;
    uint32_t nsg;
    uint64_t nb01;
};

kernel void kernel_m5_mul_mv_f32_4_tok(
        constant ds4_metal_args_m5_mvt & args,
        device const char  *src0,
        device const float *src1,
        device float       *dst,
        uint2  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    threadgroup float shmem[2 * 32];
    const short NSG = (short)args.nsg;
    constexpr short NW = 32, NB = 32, NF = 16, NF4 = 4;
    const int nb = (int)args.ne00 / NB;
    const int r0 = (int)tgpig.x * 2;
    const uint t0 = tgpig.y * M5_MVT;
    const uint nt = t0 < args.n_tok ? min(M5_MVT, args.n_tok - t0) : 0u;

    device const float  *ax [2];
    device const float4 *ax4[2];
    for (short row = 0; row < 2; ++row) {
        ax [row] = (device const float  *)(src0 + (uint64_t)(r0 + row) * args.nb01);
        ax4[row] = (device const float4 *)(src0 + (uint64_t)(r0 + row) * args.nb01);
    }
    float sumf[M5_MVT][2];
    for (uint t = 0; t < M5_MVT; ++t) { sumf[t][0] = 0.f; sumf[t][1] = 0.f; }

    const short ix = tiisg / (NW / NF);
    const short il = tiisg % (NW / NF);
    const int ib0 = sgitg * NF + ix;

    for (int ib = ib0; ib < nb; ib += NSG * NF) {
        /* Load this block of both weight rows once for all activation rows. */
        float4 xw[2][NF4];
        for (short row = 0; row < 2; ++row) {
            device const float4 *xb4 = ax4[row] + (ib * NB + il * NF) / 4;
            for (short i = 0; i < NF4; ++i) xw[row][i] = xb4[i];
        }
        for (uint t = 0; t < nt; ++t) {
            device const float4 *yb4 = (device const float4 *)(src1 + (uint64_t)(t0 + t) * args.ne00)
                                       + (ib * NB + il * NF) / 4;
            float4 yl4[NF4];
            for (short i = 0; i < NF4; ++i) yl4[i] = yb4[i];
            for (short row = 0; row < 2; ++row) {
                float sumq = 0.f;
                for (short i = 0; i < NF4; ++i) sumq += dot(float4(xw[row][i]), float4(yl4[i]));
                sumf[t][row] += sumq;
            }
        }
    }
    for (int i = nb * NB + sgitg * NW + tiisg; i < (int)args.ne00; i += NW * NSG) {
        for (uint t = 0; t < nt; ++t) {
            device const float *y = src1 + (uint64_t)(t0 + t) * args.ne00;
            for (short row = 0; row < 2; ++row) sumf[t][row] += ax[row][i] * y[i];
        }
    }

    /* helper_mv_reduce_and_write<2>, once per activation row. */
    for (uint t = 0; t < nt; ++t) {
        float s[2];
        for (short row = 0; row < 2; ++row) {
            if (sgitg == 0) shmem[NW * row + tiisg] = 0.0f;
            s[row] = simd_sum(sumf[t][row]);
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
        for (short row = 0; row < 2; ++row) {
            if (tiisg == 0) shmem[NW * row + sgitg] = s[row];
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
        device float *dst_t = dst + (uint64_t)(t0 + t) * args.ne01;
        for (short row = 0; row < 2 && r0 + row < (int)args.ne01; ++row) {
            const float tot = simd_sum(shmem[NW * row + tiisg]);
            if (tiisg == 0 && sgitg == 0) dst_t[r0 + row] = tot;
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

#define M5_CACHE_KERNEL(name) \
    template [[host_name(#name)]] kernel decltype(name<float>) name<float>; \
    template [[host_name(#name "_f16")]] kernel decltype(name<half>) name<half>;

M5_CACHE_KERNEL(kernel_m5_layernorm)
M5_CACHE_KERNEL(kernel_m5_kv_store)
M5_CACHE_KERNEL(kernel_m5_dsa_scores)
M5_CACHE_KERNEL(kernel_m5_attn_pair)
M5_CACHE_KERNEL(kernel_m5_attn_nope_mqa)
#undef M5_CACHE_KERNEL

/* --- 9. Latent Shortcut MoE Router -------------------------------------- */

struct ds4_metal_args_m5_router {
    uint32_t n_tokens;
    uint32_t n_experts;
    uint32_t top_k;
    uint32_t bias_logit;
    float    routed_scale;
};

kernel void kernel_m5_moe_router(
        constant ds4_metal_args_m5_router & args,
        device const float *logits,  /* [T][NE] */
        device const float *biases,  /* [NE] */
        device int32_t     *top_idx, /* [T][K] */
        device float       *top_w,   /* [T][K] */
        uint t [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]]) {
    const uint NE = args.n_experts;
    const uint K = args.top_k;
    device const float *lt = logits + (uint64_t)t * NE;

    // One SIMD group per token. Keep at most 16 candidates per lane
    // and break ties with the smaller expert index, as on CPU.
    uint score[16];
    for (uint i = 0; i < 16; i++) {
        const uint e = i * 32u + lane;
        if (e < NE) {
            const float v = lt[e];
            const uint bits = as_type<uint>((args.bias_logit ? v : m5_sigmoid(v)) + biases[e]);
            // Reserve 0 for removed entries and 1 for NaNs. Both zeros tie, and -inf remains selectable.
            const uint mag = bits & 0x7fffffffu;
            score[i] = mag > 0x7f800000u ? 1u :
                (bits >> 31 ? 0x80000000u - mag : 0x80000000u + mag);
        } else score[i] = 0;
    }
    uint idx = 0;
    for (uint k = 0; k < K; k++) {
        uint best = 0;
        uint id = UINT_MAX;
        for (uint i = 0; i < 16; i++) {
            if (score[i] > best) {
                best = score[i];
                id = i * 32u + lane;
            }
        }
        const uint peak = simd_max(best);
        const uint winner = simd_min(best == peak ? id : UINT_MAX);
        if (lane == k) idx = winner;
        for (uint i = 0; i < 16; i++) {
            if (i * 32u + lane == winner) score[i] = 0;
        }
    }

    // Evaluate all selected logits together, then add weights in router order.
    // A selected NaN must not poison every route, and an all--inf row must not
    // evaluate exp(-inf - -inf). Non-finite log weights have zero mass when
    // any finite log weight exists; a fully degenerate row gets uniform mass.
    const float ls = lane < K ? m5_logsigmoid(lt[idx]) : -INFINITY;
    const uint ls_bits = as_type<uint>(ls);
    const bool finite_ls = lane < K &&
        (ls_bits & 0x7f800000u) != 0x7f800000u;
    const float safe_ls = finite_ls ? ls : -INFINITY;
    const float mx = simd_max(safe_ls);
    const uint mx_bits = as_type<uint>(mx);
    const bool any_finite = (mx_bits & 0x7fffffffu) != 0x7f800000u;
    const float weight = any_finite ?
        (finite_ls ? exp(ls - mx) : 0.0f) : (lane < K ? 1.0f : 0.0f);
    float denom = 0.0f;
    for (ushort k = 0; k < K; k++) denom += simd_shuffle(weight, k);
    if (lane < K) {
        const uint64_t slot = (uint64_t)t * K + lane;
        top_idx[slot] = idx;
        top_w[slot] = weight * (args.routed_scale / denom);
    }
}

/* --- 10. MoE Routed Experts (multi-quant via qwen4_row_dot) ------------- */

struct m5_mm_args {
    uint tokens, top_k, cols, rows, type, stride, up, streamed, tiles, pair_grid, route_quad;
    float clamp_scale;
};

/* Multiply 32 expert rows by N routes in float. Scatter by the
 * original token and route so the reduction retains router order. */
template<uint N>
static inline void m5_expert_tile(
        constant m5_mm_args &a, device const float *x, device const char *w,
        device const int *list, device float *out, uint n, uint row,
        uint3 group, ushort tid, ushort sg, threadgroup float *A,
        threadgroup float *B, threadgroup float *C) {
    constexpr uint elements = N / 4;  // 128 threads load N rows of 32 floats
    constexpr uint threads = 128 / N;
    for (uint first = group.z * N; first < n; first += N * a.tiles) {
        const uint item = first + tid / threads;
        const uint pair = item < n ? uint(list[item]) : 0;
        const uint src = a.up ? pair / a.top_k : pair;
        simdgroup_float8x8 acc[N / 8];
        for (uint j = 0; j < N / 8; j++) acc[j] = make_filled_simdgroup_matrix<float, 8, 8>(0);
        for (uint b = 0; b < a.cols / 32u; b++) {
            qwen4_mm_stage8(w, b, tid % 4, a.type, A + tid * 8);
            for (uint j = 0; j < elements; j += 2)
                *(threadgroup float2 *)(B + elements * tid + j) = *(device const float2 *)
                    (x + (uint64_t)src * a.cols + 32u * b + elements * (tid % threads) + j);
            threadgroup_barrier(mem_flags::mem_threadgroup);
            for (uint k = 0; k < 32; k += 8) {
                simdgroup_float8x8 l, r;
                simdgroup_load(l, A + sg * 256u + k, 32, 0, false);
                for (uint j = 0; j < N / 8; j++) {
                    simdgroup_load(r, B + 256 * j + k, 32, 0, true);
                    simdgroup_multiply_accumulate(acc[j], l, r, acc[j]);
                }
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
        for (uint j = 0; j < N / 8; j++) simdgroup_store(acc[j], C + 256 * j + sg * 8, 32, 0, true);
        threadgroup_barrier(mem_flags::mem_threadgroup);
        if (item < n) {
            for (uint i = 0; i < elements; i++) {
                float y = C[elements * tid + i];
                out[(uint64_t)pair * a.rows + row + elements * (tid % threads) + i] =
                    a.up ? m5_sqrelu_val(y, a.clamp_scale) : y;
            }
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

kernel void kernel_m5_expert_mm(
        constant m5_mm_args &a,
        device const float *x, device const int *lists, device const int *counts,
        device const int *slots, device const char *weights, device float *out,
        uint3 group [[threadgroup_position_in_grid]],
        ushort tid [[thread_index_in_threadgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint e = a.pair_grid ? uint(slots[group.y]) : group.y;
    const uint row = group.x * 32u;
    const uint n = counts[e];
    if (!n) return;
    device const int *list = lists + e * a.tokens;
    // Only the first listed route for an expert owns its output tile.
    if (a.pair_grid && uint(list[0]) != group.y) return;
    const uint slot = a.streamed ? uint(slots[list[0]]) : e;
    device const char *w = weights + ((uint64_t)slot * a.rows + row + tid / 4) * a.stride;
    // The output transpose (C) reuses B: the K loop ends with a barrier and
    // B is reloaded only after the next tile's barrier. 8 KiB per group.
    threadgroup float A[32 * 32], B[32 * 32];
    threadgroup float *C = B;
    // Small groups would waste most of a 32-route product. Use the
    // narrower variants for lightly used experts even in large batches.
    if (n <= 8) m5_expert_tile<8>(a, x, w, list, out, n, row, group, tid, sg, A, B, C);
    else if (n <= 16) m5_expert_tile<16>(a, x, w, list, out, n, row, group, tid, sg, A, B, C);
    else m5_expert_tile<32>(a, x, w, list, out, n, row, group, tid, sg, A, B, C);
}

/* m5_expert_tile for R expert rows per threadgroup (4 * R threads), so R
 * rows share each staged block of routes. Each output gets the same 8x8
 * multiply-accumulate sequence over K as m5_expert_tile, so results are
 * identical. The output transpose reuses A after the K loop. */
template<uint N, uint R>
static inline void m5_expert_tile_r(
        constant m5_mm_args &a, device const float *x, device const char *w,
        device const int *list, device float *out, uint n, uint row,
        uint3 group, ushort tid, ushort sg, threadgroup float *A,
        threadgroup float *B) {
    constexpr uint TPG = 4 * R;
    constexpr uint eb = N * 32 / TPG;   // route floats each thread stages per K block
    constexpr uint tb = 32 / eb;        // threads per staged route
    constexpr uint ec = N / 4;          // outputs per thread
    constexpr uint tc = R / ec;         // threads per output route
    threadgroup float *C = A;
    for (uint first = group.z * N; first < n; first += N * a.tiles) {
        const uint item_b = first + tid / tb;
        const uint pair_b = item_b < n ? uint(list[item_b]) : 0;
        const uint src_b = a.up ? pair_b / a.top_k : pair_b;
        simdgroup_float8x8 acc[N / 8];
        for (uint j = 0; j < N / 8; j++) acc[j] = make_filled_simdgroup_matrix<float, 8, 8>(0);
        for (uint b = 0; b < a.cols / 32u; b++) {
            qwen4_mm_stage8(w, b, tid % 4, a.type, A + tid * 8);
            if (eb == 1) {
                B[tid] = x[(uint64_t)src_b * a.cols + 32u * b + (tid % tb)];
            } else {
                for (uint j = 0; j < eb; j += 2)
                    *(threadgroup float2 *)(B + eb * tid + j) = *(device const float2 *)
                        (x + (uint64_t)src_b * a.cols + 32u * b + eb * (tid % tb) + j);
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
            for (uint k = 0; k < 32; k += 8) {
                simdgroup_float8x8 l, r;
                simdgroup_load(l, A + sg * 256u + k, 32, 0, false);
                for (uint j = 0; j < N / 8; j++) {
                    simdgroup_load(r, B + 256 * j + k, 32, 0, true);
                    simdgroup_multiply_accumulate(acc[j], l, r, acc[j]);
                }
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
        for (uint j = 0; j < N / 8; j++) simdgroup_store(acc[j], C + 8 * R * j + sg * 8, R, 0, true);
        threadgroup_barrier(mem_flags::mem_threadgroup);
        const uint item_c = first + tid / tc;
        if (item_c < n) {
            const uint pair_c = uint(list[item_c]);
            for (uint i = 0; i < ec; i++) {
                float y = C[ec * tid + i];
                out[(uint64_t)pair_c * a.rows + row + ec * (tid % tc) + i] =
                    a.up ? m5_sqrelu_val(y, a.clamp_scale) : y;
            }
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}

#ifndef M5_EXPERT_N64_MIN
#define M5_EXPERT_N64_MIN 32u
#endif

/* kernel_m5_expert_mm with 64 rows per threadgroup: 256 threads. */
kernel void kernel_m5_expert_mm64(
        constant m5_mm_args &a,
        device const float *x, device const int *lists, device const int *counts,
        device const int *slots, device const char *weights, device float *out,
        uint3 group [[threadgroup_position_in_grid]],
        ushort tid [[thread_index_in_threadgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint e = a.pair_grid ? uint(slots[group.y]) : group.y;
    const uint row = group.x * 64u;
    const uint n = counts[e];
    if (!n) return;
    device const int *list = lists + e * a.tokens;
    // Only the first listed route for an expert owns its output tile.
    if (a.pair_grid && uint(list[0]) != group.y) return;
    const uint slot = a.streamed ? uint(slots[list[0]]) : e;
    device const char *w = weights + ((uint64_t)slot * a.rows + row + tid / 4) * a.stride;
    /* A (64 rows x 32), then up to 64 routes x 32; the output transpose
     * (routes x 64 rows) reuses the whole buffer after the K loop. */
    threadgroup float AB[64 * 32 + 64 * 32];
    threadgroup float *A = AB, *B = AB + 64 * 32;
    if (n <= 8) m5_expert_tile_r<8, 64>(a, x, w, list, out, n, row, group, tid, sg, A, B);
    else if (n <= 16) m5_expert_tile_r<16, 64>(a, x, w, list, out, n, row, group, tid, sg, A, B);
    else if (n <= M5_EXPERT_N64_MIN) m5_expert_tile_r<32, 64>(a, x, w, list, out, n, row, group, tid, sg, A, B);
    else m5_expert_tile_r<64, 64>(a, x, w, list, out, n, row, group, tid, sg, A, B);
}

/* The Apple SIMD 8x8 fragment layout. Each lane owns two adjacent
 * columns of one of its eight rows. Keep the same matrix product and
 * scatter order as m5_expert_tile_r, but dequantize into registers. */
static inline uint2 m5_prefill_mma_coord(uint lane) {
    const uint qid = lane / 4u;
    return uint2((qid & 2u) * 2u + (lane % 2u) * 2u,
                 (qid & 4u) + ((lane / 2u) % 4u));
}

template<uint N>
static inline void m5_expert_tile_mxfp4_direct64(
        constant m5_mm_args &a, device const float *x, device const char *w,
        device const int *list, device float *out, uint n, uint row,
        uint first, ushort tid, ushort sg, threadgroup float *scratch) {
    constexpr uint R = 64;
    constexpr bool flat = N == 24 || N == 48;
    constexpr uint flat_chunks = (N * 32u + 511u) / 512u;
    constexpr uint eb = N / 8;   // route floats per lane in each K block
    constexpr uint tb = 32 / eb;
    constexpr uint ec = N / 4;
    constexpr uint tc = R / ec;
    const uint2 xy = m5_prefill_mma_coord(tid & 31u);
    const uint item_b = first + tid / tb;
    const uint pair_b = item_b < n ? uint(list[item_b]) : 0;
    const uint src_b = a.up ? pair_b / a.top_k : pair_b;
    uint src_flat[flat_chunks];
    if constexpr (flat) {
        /* With 24 or 48 routes the per-lane vector would cross a
         * 32-column activation row. Stage aligned pairs across the
         * flattened tile, and resolve their route indices only once. */
        for (uint j = 0; j < flat_chunks; j++) {
            const uint offset = 2u * tid + 512u * j;
            const uint item = first + offset / 32u;
            const uint pair = offset < N * 32u && item < n ? uint(list[item]) : 0u;
            src_flat[j] = a.up ? pair / a.top_k : pair;
        }
    }
    simdgroup_float8x8 acc[N / 8];
    for (uint j = 0; j < N / 8; j++) acc[j] = make_filled_simdgroup_matrix<float, 8, 8>(0);

    for (uint b = 0; b < a.cols / 32u; b++) {
        device const uchar *block = (device const uchar *)w + (uint64_t)b * 17u;
        const float d = ds4_metal_e8m0_to_f32(block[0]);
        if constexpr (flat) {
            for (uint j = 0; j < flat_chunks; j++) {
                const uint offset = 2u * tid + 512u * j;
                if (offset < N * 32u)
                    *(threadgroup float2 *)(scratch + offset) = *(device const float2 *)
                        (x + (uint64_t)src_flat[j] * a.cols + 32u * b + (offset % 32u));
            }
        } else if (eb == 1) {
            scratch[tid] = x[(uint64_t)src_b * a.cols + 32u * b + (tid % tb)];
        } else {
            for (uint j = 0; j < eb; j += 2)
                *(threadgroup float2 *)(scratch + eb * tid + j) = *(device const float2 *)
                    (x + (uint64_t)src_b * a.cols + 32u * b + eb * (tid % tb) + j);
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
        #pragma clang loop unroll(full)
        for (uint k = 0; k < 32; k += 8) {
            const uint col = k + xy.x;
            const uint shift = (col >> 4u) * 4u;
            device const uchar *q = block + 1u + (col & 15u);
            simdgroup_float8x8 l, r;
            l.thread_elements()[0] = d * ds4_metal_mxfp4_values[(q[0] >> shift) & 15u];
            l.thread_elements()[1] = d * ds4_metal_mxfp4_values[(q[1] >> shift) & 15u];
            for (uint j = 0; j < N / 8; j++) {
                simdgroup_load(r, scratch + 256u * j + k, 32, 0, true);
                simdgroup_multiply_accumulate(acc[j], l, r, acc[j]);
            }
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }

    /* The last K barrier retires the activation staging area. The output
     * transpose uses the same scatter as the staged-weight R64 kernel. */
    for (uint j = 0; j < N / 8; j++)
        simdgroup_store(acc[j], scratch + 8u * R * j + sg * 8u, R, 0, true);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if constexpr (flat) {
        /* The transposed result is [route][64], so each aligned pair
         * has a single route and two consecutive output channels. */
        for (uint pos = 2u * tid; pos < N * R; pos += 512u) {
            const uint item = first + pos / R;
            if (item < n) {
                const uint pair = uint(list[item]);
                const float2 y = *(threadgroup float2 *)(scratch + pos);
                const uint64_t dst = (uint64_t)pair * a.rows + row + pos % R;
                out[dst] = a.up ? m5_sqrelu_val(y.x, a.clamp_scale) : y.x;
                out[dst + 1u] = a.up ? m5_sqrelu_val(y.y, a.clamp_scale) : y.y;
            }
        }
    } else {
        const uint item_c = first + tid / tc;
        if (item_c < n) {
            const uint pair_c = uint(list[item_c]);
            for (uint i = 0; i < ec; i++) {
                const float y = scratch[ec * tid + i];
                out[(uint64_t)pair_c * a.rows + row + ec * (tid % tc) + i] =
                    a.up ? m5_sqrelu_val(y, a.clamp_scale) : y;
            }
        }
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
}

template<bool ExtraWidths>
kernel void kernel_m5_expert_mxfp4_direct64_t(
        constant m5_mm_args &a,
        device const float *x, device const int *lists, device const int *counts,
        device const int *slots, device const char *weights, device float *out,
        uint3 group [[threadgroup_position_in_grid]],
        ushort tid [[thread_index_in_threadgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint e = a.pair_grid ? uint(slots[group.y]) : group.y;
    const uint row = group.x * 64u;
    const uint n = counts[e];
    if (group.z * 64u >= n) return;
    device const int *list = lists + e * a.tokens;
    if (a.pair_grid && uint(list[0]) != group.y) return;
    const uint slot = a.streamed ? uint(slots[list[0]]) : e;
    const uint wr = 8u * sg + m5_prefill_mma_coord(tid & 31u).y;
    device const char *w = weights + ((uint64_t)slot * a.rows + row + wr) * a.stride;
    threadgroup float scratch[64 * 64];
    for (uint first = group.z * 64u; first < n; first += 64u * a.tiles) {
        const uint remaining = n - first;
        if (remaining <= 8)
            m5_expert_tile_mxfp4_direct64<8>(a, x, w, list, out, n, row, first, tid, sg, scratch);
        else if (remaining <= 16)
            m5_expert_tile_mxfp4_direct64<16>(a, x, w, list, out, n, row, first, tid, sg, scratch);
        else if (ExtraWidths && remaining <= 24)
            m5_expert_tile_mxfp4_direct64<24>(a, x, w, list, out, n, row, first, tid, sg, scratch);
        else if (remaining <= 32)
            m5_expert_tile_mxfp4_direct64<32>(a, x, w, list, out, n, row, first, tid, sg, scratch);
        else if (ExtraWidths && remaining <= 48)
            m5_expert_tile_mxfp4_direct64<48>(a, x, w, list, out, n, row, first, tid, sg, scratch);
        else
            m5_expert_tile_mxfp4_direct64<64>(a, x, w, list, out, n, row, first, tid, sg, scratch);
    }
}

typedef decltype(kernel_m5_expert_mxfp4_direct64_t<false>) m5_expert_direct64_fn;
template [[host_name("kernel_m5_expert_mxfp4_direct64")]]
kernel m5_expert_direct64_fn kernel_m5_expert_mxfp4_direct64_t<false>;
template [[host_name("kernel_m5_expert_mxfp4_direct64_widths")]]
kernel m5_expert_direct64_fn kernel_m5_expert_mxfp4_direct64_t<true>;

struct ds4_metal_args_m5_moe_up {
    uint32_t n_tokens;
    uint32_t top_k;
    uint32_t latent_dim;
    uint32_t ff_exp;
    uint32_t weight_type;
    uint32_t pad0;
    uint64_t row_bytes;
    uint64_t exp_bytes;
    float    clamp_scale;
    uint32_t pad1;
};

/* Grid: (ceil(ff_exp / 4), top_k, n_tokens); threadsPerThreadgroup = (32, 4, 1) */
kernel void kernel_m5_moe_experts_up_sqrelu(
        constant ds4_metal_args_m5_moe_up & args,
        device const float   *latent,   /* [T][LD] */
        device const int32_t *top_idx,  /* [T][K] */
        device const char    *w_up,     /* [NE][FE][LD] */
        device float         *h_out,    /* [T][K][FE] */
        uint3  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    const uint row = tgpig.x * 4u + (uint)sgitg;
    const uint k = tgpig.y;
    const uint t = tgpig.z;
    if (row >= args.ff_exp || k >= args.top_k || t >= args.n_tokens) return;

    const int32_t ei = top_idx[(uint64_t)t * args.top_k + k];
    if (ei < 0) return;
    const uint e = (uint)ei;
    device const char  *wrow = w_up + (uint64_t)e * args.exp_bytes + (uint64_t)row * args.row_bytes;
    device const float *xt   = latent + (uint64_t)t * args.latent_dim;
    const float v = qwen4_row_dot(wrow, xt, args.weight_type, args.latent_dim, tiisg);
    if (tiisg == 0) {
        h_out[((uint64_t)t * args.top_k + k) * args.ff_exp + row] = m5_sqrelu_val(v, args.clamp_scale);
    }
}

struct ds4_metal_args_m5_moe_down {
    uint32_t n_tokens;
    uint32_t top_k;
    uint32_t ff_exp;
    uint32_t latent_dim;
    uint32_t weight_type;
    uint32_t pad0;
    uint64_t row_bytes;
    uint64_t exp_bytes;
};

/* Grid: (ceil(latent_dim / 4), n_tokens, 1); threadsPerThreadgroup = (32, 4, 1) */
kernel void kernel_m5_moe_experts_down_accum(
        constant ds4_metal_args_m5_moe_down & args,
        device const float   *h_in,    /* [T][K][FE] */
        device const int32_t *top_idx, /* [T][K] */
        device const float   *top_w,   /* [T][K] */
        device const char    *w_dn,    /* [NE][LD][FE] */
        device float         *out,     /* [T][LD] */
        uint2  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    const uint row = tgpig.x * 4u + (uint)sgitg;
    const uint t = tgpig.y;
    if (row >= args.latent_dim || t >= args.n_tokens) return;

    float acc = 0.0f;
    for (uint k = 0; k < args.top_k; k++) {
        const int32_t ei = top_idx[(uint64_t)t * args.top_k + k];
        if (ei < 0) continue;
        const uint e = (uint)ei;
        const float wk = top_w[(uint64_t)t * args.top_k + k];
        device const char  *wrow = w_dn + (uint64_t)e * args.exp_bytes + (uint64_t)row * args.row_bytes;
        device const float *ht   = h_in + ((uint64_t)t * args.top_k + k) * args.ff_exp;
        const float y = qwen4_row_dot(wrow, ht, args.weight_type, args.ff_exp, tiisg);
        acc += wk * y;
    }
    if (tiisg == 0) {
        out[(uint64_t)t * args.latent_dim + row] = acc;
    }
}

/* Vectorized MXFP4 (type 39) 2-row-per-simdgroup dot product.
 * Each 17-byte block encodes 32 weights: b[0] = E8M0 scale, b[1..16] = 16 nibble bytes
 * (low nibbles -> elements 0..15, high nibbles -> elements 16..31).
 * 4 lanes per block (8 blocks/iter/simdgroup); each lane loads 4 bytes = 8 weights and
 * 2 aligned float4 activation vectors ONCE for both rows! */
static inline float2 m5_mxfp4_dot2(device const char *row0, device const char *row1,
                                   bool has_row1, device const float *x,
                                   uint in_dim, ushort tiisg) {
    const uint nb = in_dim >> 5;
    const uint ix = (uint)(tiisg >> 2); /* 0..7: block stride = 8 */
    const uint it = (uint)(tiisg & 3u); /* 0..3: 4 bytes = 8 weights per block */
    float a0 = 0.0f;
    float a1 = 0.0f;

    for (uint ib = ix; ib < nb; ib += 8u) {
        device const float *xb = x + (ib << 5) + (it << 2);
        const float4 xlo = *(device const float4 *)(xb);
        const float4 xhi = *(device const float4 *)(xb + 16u);

        {
            device const uchar *b = (device const uchar *)(row0 + (uint64_t)ib * 17u);
            const float d = ds4_metal_e8m0_to_f32(b[0]);
            device const uchar *qp = b + 1u + (it << 2);
            const uint q0 = qp[0], q1 = qp[1], q2 = qp[2], q3 = qp[3];
            const float s =
                xlo.x * ds4_metal_mxfp4_values[q0 & 0xfu] +
                xlo.y * ds4_metal_mxfp4_values[q1 & 0xfu] +
                xlo.z * ds4_metal_mxfp4_values[q2 & 0xfu] +
                xlo.w * ds4_metal_mxfp4_values[q3 & 0xfu] +
                xhi.x * ds4_metal_mxfp4_values[q0 >> 4] +
                xhi.y * ds4_metal_mxfp4_values[q1 >> 4] +
                xhi.z * ds4_metal_mxfp4_values[q2 >> 4] +
                xhi.w * ds4_metal_mxfp4_values[q3 >> 4];
            a0 = fma(d, s, a0);
        }

        if (has_row1) {
            device const uchar *b = (device const uchar *)(row1 + (uint64_t)ib * 17u);
            const float d = ds4_metal_e8m0_to_f32(b[0]);
            device const uchar *qp = b + 1u + (it << 2);
            const uint q0 = qp[0], q1 = qp[1], q2 = qp[2], q3 = qp[3];
            const float s =
                xlo.x * ds4_metal_mxfp4_values[q0 & 0xfu] +
                xlo.y * ds4_metal_mxfp4_values[q1 & 0xfu] +
                xlo.z * ds4_metal_mxfp4_values[q2 & 0xfu] +
                xlo.w * ds4_metal_mxfp4_values[q3 & 0xfu] +
                xhi.x * ds4_metal_mxfp4_values[q0 >> 4] +
                xhi.y * ds4_metal_mxfp4_values[q1 >> 4] +
                xhi.z * ds4_metal_mxfp4_values[q2 >> 4] +
                xhi.w * ds4_metal_mxfp4_values[q3 >> 4];
            a1 = fma(d, s, a1);
        }
    }
    return float2(simd_sum(a0), has_row1 ? simd_sum(a1) : 0.0f);
}

/* Two output rows and two inputs share each decoded MXFP4 weight block.
 * Preserve the dot2 lane grouping and the accumulation order for each row. */
static inline float m5_mxfp4_dot_block(float4 xlo, float4 xhi, float4 wlo, float4 whi) {
    return xlo.x*wlo.x + xlo.y*wlo.y + xlo.z*wlo.z + xlo.w*wlo.w +
           xhi.x*whi.x + xhi.y*whi.y + xhi.z*whi.z + xhi.w*whi.w;
}

static inline float4 m5_mxfp4_dot2x2(device const char *row0, device const char *row1,
                                    device const float *x0, device const float *x1,
                                    uint in_dim, ushort lane) {
    const uint nb = in_dim >> 5;
    const uint ix = uint(lane) >> 2, it = uint(lane) & 3u;
    float4 acc = 0.0f;
    for (uint ib = ix; ib < nb; ib += 8u) {
        const uint off = (ib << 5) + (it << 2);
        const float4 x0lo = *(device const float4 *)(x0 + off);
        const float4 x0hi = *(device const float4 *)(x0 + off + 16u);
        const float4 x1lo = *(device const float4 *)(x1 + off);
        const float4 x1hi = *(device const float4 *)(x1 + off + 16u);
        for (uint r = 0; r < 2; r++) {
            device const uchar *b = (device const uchar *)((r ? row1 : row0) + (uint64_t)ib * 17u);
            const float scale = ds4_metal_e8m0_to_f32(b[0]);
            device const uchar *qp = b + 1u + (it << 2);
            const uint4 q = uint4(qp[0], qp[1], qp[2], qp[3]);
            const float4 wlo = float4(ds4_metal_mxfp4_values[q.x & 15u], ds4_metal_mxfp4_values[q.y & 15u],
                                      ds4_metal_mxfp4_values[q.z & 15u], ds4_metal_mxfp4_values[q.w & 15u]);
            const float4 whi = float4(ds4_metal_mxfp4_values[q.x >> 4], ds4_metal_mxfp4_values[q.y >> 4],
                                      ds4_metal_mxfp4_values[q.z >> 4], ds4_metal_mxfp4_values[q.w >> 4]);
            acc[r] = fma(scale, m5_mxfp4_dot_block(x0lo, x0hi, wlo, whi), acc[r]);
            acc[r + 2u] = fma(scale, m5_mxfp4_dot_block(x1lo, x1hi, wlo, whi), acc[r + 2u]);
        }
    }
    return float4(simd_sum(acc.x), simd_sum(acc.y), simd_sum(acc.z), simd_sum(acc.w));
}

/* Two output rows and four inputs: dequantize both weight rows once
 * per lane and keep each input's accumulator independent. */
struct m5_mxfp4_quad_result { float4 first, second; };
static inline m5_mxfp4_quad_result m5_mxfp4_dot2x4(
        device const char *row0, device const char *row1,
        device const float *x0, device const float *x1,
        device const float *x2, device const float *x3,
        uint in_dim, ushort lane) {
    const uint nb = in_dim >> 5;
    const uint ix = uint(lane) >> 2, it = uint(lane) & 3u;
    float4 acc01 = 0.0f, acc23 = 0.0f;
    for (uint ib = ix; ib < nb; ib += 8u) {
        const uint off = (ib << 5) + (it << 2);
        const float4 x0lo = *(device const float4 *)(x0 + off);
        const float4 x0hi = *(device const float4 *)(x0 + off + 16u);
        const float4 x1lo = *(device const float4 *)(x1 + off);
        const float4 x1hi = *(device const float4 *)(x1 + off + 16u);
        const float4 x2lo = *(device const float4 *)(x2 + off);
        const float4 x2hi = *(device const float4 *)(x2 + off + 16u);
        const float4 x3lo = *(device const float4 *)(x3 + off);
        const float4 x3hi = *(device const float4 *)(x3 + off + 16u);
        for (uint r = 0; r < 2; r++) {
            device const uchar *b = (device const uchar *)((r ? row1 : row0) + (uint64_t)ib * 17u);
            const float scale = ds4_metal_e8m0_to_f32(b[0]);
            device const uchar *qp = b + 1u + (it << 2);
            const uint4 q = uint4(qp[0], qp[1], qp[2], qp[3]);
            const float4 wlo = float4(ds4_metal_mxfp4_values[q.x & 15u], ds4_metal_mxfp4_values[q.y & 15u],
                                      ds4_metal_mxfp4_values[q.z & 15u], ds4_metal_mxfp4_values[q.w & 15u]);
            const float4 whi = float4(ds4_metal_mxfp4_values[q.x >> 4], ds4_metal_mxfp4_values[q.y >> 4],
                                      ds4_metal_mxfp4_values[q.z >> 4], ds4_metal_mxfp4_values[q.w >> 4]);
            acc01[r] = fma(scale, m5_mxfp4_dot_block(x0lo, x0hi, wlo, whi), acc01[r]);
            acc01[r + 2u] = fma(scale, m5_mxfp4_dot_block(x1lo, x1hi, wlo, whi), acc01[r + 2u]);
            acc23[r] = fma(scale, m5_mxfp4_dot_block(x2lo, x2hi, wlo, whi), acc23[r]);
            acc23[r + 2u] = fma(scale, m5_mxfp4_dot_block(x3lo, x3hi, wlo, whi), acc23[r + 2u]);
        }
    }
    return {float4(simd_sum(acc01.x), simd_sum(acc01.y), simd_sum(acc01.z), simd_sum(acc01.w)),
            float4(simd_sum(acc23.x), simd_sum(acc23.y), simd_sum(acc23.z), simd_sum(acc23.w))};
}

/* Small resident batches often select an expert for only one or two rows.
 * Use the direct MXFP4 dot product for a singleton and reuse decoded weights
 * for pairs, avoiding padding a small route list to eight matrix rows. */
kernel void kernel_m5_expert_mxfp4_route_pair(
        constant m5_mm_args &a,
        device const float *x, device const int *lists, device const int *counts,
        device const int *slots, device const char *weights, device float *out,
        uint3 group [[threadgroup_position_in_grid]],
        ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint e = a.pair_grid ? uint(slots[group.y]) : group.y;
    const uint n = counts[e];
    if (!n) return;
    device const int *list = lists + (uint64_t)e * a.tokens;
    if (a.pair_grid && uint(list[0]) != group.y) return;
    const uint row = group.x * 8u + uint(sg) * 2u;
    if (row >= a.rows) return;
    device const char *w = weights + ((uint64_t)e * a.rows + row) * a.stride;
    for (uint j = 0; j < n;) {
        const uint p0 = uint(list[j]);
        const uint src0 = a.up ? p0 / a.top_k : p0;
        device const float *x0 = x + (uint64_t)src0 * a.cols;
        if (a.route_quad && j + 3u < n) {
            const uint p1 = uint(list[j + 1u]), p2 = uint(list[j + 2u]), p3 = uint(list[j + 3u]);
            const uint src1 = a.up ? p1 / a.top_k : p1;
            const uint src2 = a.up ? p2 / a.top_k : p2;
            const uint src3 = a.up ? p3 / a.top_k : p3;
            const m5_mxfp4_quad_result y = m5_mxfp4_dot2x4(w, w + a.stride, x0,
                    x + (uint64_t)src1 * a.cols, x + (uint64_t)src2 * a.cols,
                    x + (uint64_t)src3 * a.cols, a.cols, lane);
            if (lane == 0) {
                device float *o0 = out + (uint64_t)p0 * a.rows + row;
                device float *o1 = out + (uint64_t)p1 * a.rows + row;
                device float *o2 = out + (uint64_t)p2 * a.rows + row;
                device float *o3 = out + (uint64_t)p3 * a.rows + row;
                o0[0] = a.up ? m5_sqrelu_val(y.first.x, a.clamp_scale) : y.first.x;
                o0[1] = a.up ? m5_sqrelu_val(y.first.y, a.clamp_scale) : y.first.y;
                o1[0] = a.up ? m5_sqrelu_val(y.first.z, a.clamp_scale) : y.first.z;
                o1[1] = a.up ? m5_sqrelu_val(y.first.w, a.clamp_scale) : y.first.w;
                o2[0] = a.up ? m5_sqrelu_val(y.second.x, a.clamp_scale) : y.second.x;
                o2[1] = a.up ? m5_sqrelu_val(y.second.y, a.clamp_scale) : y.second.y;
                o3[0] = a.up ? m5_sqrelu_val(y.second.z, a.clamp_scale) : y.second.z;
                o3[1] = a.up ? m5_sqrelu_val(y.second.w, a.clamp_scale) : y.second.w;
            }
            j += 4u;
            continue;
        }
        if (j + 1u < n) {
            const uint p1 = uint(list[j + 1u]);
            const uint src1 = a.up ? p1 / a.top_k : p1;
            device const float *x1 = x + (uint64_t)src1 * a.cols;
            const float4 y = m5_mxfp4_dot2x2(w, w + a.stride, x0, x1, a.cols, lane);
            if (lane == 0) {
                device float *o0 = out + (uint64_t)p0 * a.rows + row;
                device float *o1 = out + (uint64_t)p1 * a.rows + row;
                o0[0] = a.up ? m5_sqrelu_val(y.x, a.clamp_scale) : y.x;
                o0[1] = a.up ? m5_sqrelu_val(y.y, a.clamp_scale) : y.y;
                o1[0] = a.up ? m5_sqrelu_val(y.z, a.clamp_scale) : y.z;
                o1[1] = a.up ? m5_sqrelu_val(y.w, a.clamp_scale) : y.w;
            }
        } else {
            const float2 y = m5_mxfp4_dot2(w, w + a.stride, true, x0, a.cols, lane);
            if (lane == 0) {
                device float *o0 = out + (uint64_t)p0 * a.rows + row;
                o0[0] = a.up ? m5_sqrelu_val(y.x, a.clamp_scale) : y.x;
                o0[1] = a.up ? m5_sqrelu_val(y.y, a.clamp_scale) : y.y;
            }
        }
        j += 2u;
    }
}

/* Grid: (ceil(ff_exp / 8), top_k, n_tokens); threadsPerThreadgroup = (32, 4, 1) */
kernel void kernel_m5_moe_up_sqrelu_mxfp4(
        constant ds4_metal_args_m5_moe_up & args,
        device const float   *latent,   /* [T][LD] */
        device const int32_t *top_idx,  /* [T][K] */
        device const char    *w_up,     /* [NE][FE][LD] */
        device float         *h_out,    /* [T][K][FE] */
        uint3  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    const uint row0 = (tgpig.x * 4u + (uint)sgitg) * 2u;
    const uint k = tgpig.y;
    const uint t = tgpig.z;
    if (row0 >= args.ff_exp || k >= args.top_k || t >= args.n_tokens) return;
    const bool has1 = (row0 + 1u) < args.ff_exp;

    const int32_t ei = top_idx[(uint64_t)t * args.top_k + k];
    if (ei < 0) return;
    const uint e = (uint)ei;
    device const char  *wbase = w_up + (uint64_t)e * args.exp_bytes + (uint64_t)row0 * args.row_bytes;
    device const float *xt    = latent + (uint64_t)t * args.latent_dim;
    const float2 v = m5_mxfp4_dot2(wbase, wbase + args.row_bytes, has1, xt, args.latent_dim, tiisg);
    if (tiisg == 0) {
        const uint64_t out_off = ((uint64_t)t * args.top_k + k) * args.ff_exp + row0;
        h_out[out_off] = m5_sqrelu_val(v.x, args.clamp_scale);
        if (has1) h_out[out_off + 1u] = m5_sqrelu_val(v.y, args.clamp_scale);
    }
}

/* One thread per block of 32 columns. A zero of either sign contributes nothing. */
kernel void kernel_m5_moe_up_order(
        constant uint2 &shape, device const uchar *down, device ushort *order,
        uint e [[threadgroup_position_in_grid]], uint block [[thread_index_in_threadgroup]],
        ushort lane [[thread_index_in_simdgroup]], ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint rows = shape.x, cols = shape.y, stride = cols / 32 * 17;
    uint mask = 0;
    if (block < cols / 32) {
        device const uchar *b = down + (ulong)e * rows * stride + block * 17;
        uchar codes[16] = {};
        for (uint r = 0; r < rows; r++, b += stride) {
            for (uint i = 0; i < 16; i++) codes[i] |= b[1 + i];
        }
        for (uint i = 0; i < 16; i++) {
            if (codes[i] & 7) mask |= 1u << i;
            if (codes[i] & 112) mask |= 1u << (i + 16);
        }
    }
    threadgroup uint counts[8];
    const uint live = popcount(mask);
    uint first = simd_prefix_exclusive_sum(live);
    const uint n = simd_sum(live);
    if (!lane) counts[sg] = n;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if (block >= cols / 32) return;
    for (uint i = 0; i < sg; i++) first += counts[i];
    uint last = cols - (block * 32 - first);
    device ushort *dst = order + e * cols;
    for (uint i = 0; i < 32; i++) {
        const ushort row = block * 32 + i;
        if (mask & (1u << i)) dst[first++] = row;
        else dst[--last] = row | 0x8000;
    }
}

kernel void kernel_m5_moe_up_sparse(
        constant ds4_metal_args_m5_moe_up &a,
        device const float *latent, device const int *ids, device const char *up,
        device float *out, device const ushort *order,
        uint3 group [[threadgroup_position_in_grid]], ushort lane [[thread_index_in_simdgroup]],
        ushort sg [[simdgroup_index_in_threadgroup]]) {
    const uint slot = group.z * a.top_k + group.y;
    const int e = ids[slot];
    if (e < 0) return;
    const uint i = group.x * 8 + sg * 2;
    const ushort2 pair = ((device const ushort2 *)(order + e * a.ff_exp))[i / 2];
    const uint r0 = pair.x & 0x7fff, r1 = pair.y & 0x7fff;
    float2 v = 0;
    if (pair.x < 0x8000) {
        device const char *w = up + (ulong)e * a.exp_bytes;
        v = m5_mxfp4_dot2(w + r0 * a.row_bytes, w + r1 * a.row_bytes, pair.y < 0x8000,
                           latent + group.z * a.latent_dim, a.latent_dim, lane);
    }
    if (!lane) {
        device float *h = out + slot * a.ff_exp;
        h[r0] = m5_sqrelu_val(v.x, a.clamp_scale);
        h[r1] = m5_sqrelu_val(v.y, a.clamp_scale);
    }
}

kernel void kernel_m5_moe_down_accum_mxfp4(
        constant ds4_metal_args_m5_moe_down & args,
        device const float   *h_in,    /* [T][K][FE] */
        device const int32_t *top_idx, /* [T][K] */
        device const float   *top_w,   /* [T][K] */
        device const char    *w_dn,    /* [NE][LD][FE] */
        device float         *out,     /* [T][LD] */
        uint2  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    const uint row0 = tgpig.x * 2u, t = tgpig.y;
    if (row0 >= args.latent_dim || t >= args.n_tokens) return;
    const bool has1 = row0 + 1u < args.latent_dim;

    /* Assign a SIMD group to each selected expert. Keep the final weighted
     * sum in router order, including for SSD slots and skipped TP experts. */
    threadgroup float2 values[16];
    const uint tk = t * args.top_k + sgitg;
    const int ei = top_idx[tk];
    float2 y = 0;
    if (ei >= 0) {
        device const char *w = w_dn + (uint64_t)ei * args.exp_bytes + (uint64_t)row0 * args.row_bytes;
        device const float *h = h_in + (uint64_t)tk * args.ff_exp;
        y = m5_mxfp4_dot2(w, w + args.row_bytes, has1, h, args.ff_exp, tiisg);
    }
    if (tiisg == 0) values[sgitg] = y;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if (sgitg == 0 && tiisg == 0) {
        float2 acc = 0;
        for (uint k = 0; k < args.top_k; k++) {
            if (top_idx[tk+k] >= 0) acc = fma(float2(top_w[tk+k]), values[k], acc);
        }
        const uint64_t out_off = (uint64_t)t * args.latent_dim + row0;
        out[out_off] = acc.x;
        if (has1) out[out_off + 1u] = acc.y;
    }
}

/* --- 11. Generic Multi-Quant Dense GEMV (for BF16/MXFP4/Q2_K/IQ2_XXS) --- */

struct ds4_metal_args_m5_gemv {
    uint32_t n_tokens;
    uint32_t in_dim;
    uint32_t out_dim;
    uint32_t weight_type;
    uint64_t row_bytes;
};

kernel void kernel_m5_dense_gemv(
        constant ds4_metal_args_m5_gemv & args,
        device const float *x,   /* [T][in_dim] */
        device const char  *w,   /* [out_dim][in_dim] */
        device float       *out, /* [T][out_dim] */
        uint2  tgpig [[threadgroup_position_in_grid]],
        ushort tiisg [[thread_index_in_simdgroup]],
        ushort sgitg [[simdgroup_index_in_threadgroup]]) {
    const uint row = tgpig.x * 4u + (uint)sgitg;
    const uint t = tgpig.y;
    if (row >= args.out_dim || t >= args.n_tokens) return;
    device const char  *wrow = w + (uint64_t)row * args.row_bytes;
    device const float *xt   = x + (uint64_t)t * args.in_dim;
    const float v = qwen4_row_dot(wrow, xt, args.weight_type, args.in_dim, tiisg);
    if (tiisg == 0) out[(uint64_t)t * args.out_dim + row] = v;
}

/* --- 12. TP Expert Shard Filter --- */

struct ds4_metal_args_m5_tp_filter {
    uint32_t count;
    uint32_t exp_first;
    uint32_t exp_count;
};

kernel void kernel_m5_tp_filter_experts(
        constant ds4_metal_args_m5_tp_filter & args,
        device const int32_t *idx_in,
        device const float   *w_in,
        device int32_t       *idx_out,
        device float         *w_out,
        uint gid [[thread_position_in_grid]]) {
    if (gid >= args.count) return;
    const int32_t e = idx_in[gid];
    if (e >= (int32_t)args.exp_first && e < (int32_t)(args.exp_first + args.exp_count)) {
        idx_out[gid] = e - (int32_t)args.exp_first;
        w_out[gid]   = w_in[gid];
    } else {
        idx_out[gid] = -1;
        w_out[gid]   = 0.0f;
    }
}

/* The projector expects channel-major [D,2,2] rows, not four consecutive patch vectors. */
kernel void kernel_m5_vis_merge(
        constant uint2 &shape, device const float *x, device float4 *out,
        uint2 gid [[thread_position_in_grid]]) {
    const uint width = shape.x, dim = shape.y;
    if (gid.x >= dim) return;
    const uint patch = (gid.y / (width / 2u)) * 2u * width + (gid.y % (width / 2u)) * 2u;
    device const float *p = x + patch * dim + gid.x;
    out[gid.y * dim + gid.x] = float4(p[0], p[dim], p[width * dim], p[(width + 1u) * dim]);
}

kernel void kernel_m5_vis_gelu(
        constant uint2 &args, device float *x, uint i [[thread_position_in_grid]]) {
    if (i >= args.x) return;
    const float a = x[i];
    const float t = args.y ? tanh(clamp(0.7978845608f * (a + 0.044715f * a * a * a), -30.0f, 30.0f))
                           : qwen4_vis_erf(a * 0.70710678f);
    x[i] = 0.5f * a * (1.0f + t);
}

/* Pixtral has 64 complex pairs per head. The image grid shares a single
 * rotary table across all heads and transformer layers. */
kernel void kernel_m5_vis_rotate(
        constant uint2 &shape, device float2 *q, device float2 *k,
        device const float *cs, device const float *sn,
        uint2 tg [[threadgroup_position_in_grid]], uint lane [[thread_index_in_threadgroup]]) {
    const uint p = tg.x * 64 + lane;
    const uint i = (tg.x * shape.y + tg.y) * 64 + lane;
    const float c = cs[p], s = sn[p];
    const float2 a = q[i], b = k[i];
    q[i] = float2(a.x*c - a.y*s, a.x*s + a.y*c);
    k[i] = float2(b.x*c - b.y*s, b.x*s + b.y*c);
}

/* Share each key and value across queries without changing the reduction order. */
template<uint N>
kernel void m5_vis_attend(
        constant uint2 &shape, device const float4 *q, device const float4 *k,
        device const float4 *v, device float4 *out,
        uint2 tg [[threadgroup_position_in_grid]], ushort lane [[thread_index_in_simdgroup]]) {
    const uint first = tg.x * N;
    const uint stride = shape.y * 32, base = tg.y * 32 + lane;
    float4 query[N], acc[N] = {};
    float mx[N], den[N] = {};
    #pragma unroll
    for (uint i = 0; i < N; i++) {
        query[i] = q[min(first + i, shape.x - 1) * stride + base];
        mx[i] = -INFINITY;
    }
    for (uint j = 0; j < shape.x; j++) {
        const uint b = j * stride + base;
        const float4 key = k[b], value = v[b];
        #pragma unroll
        for (uint i = 0; i < N; i++) {
            const float score = simd_sum(dot(query[i], key)) * rsqrt(128.0f);
            const float next = max(mx[i], score), old = exp(mx[i]-next), prob = exp(score-next);
            acc[i] = acc[i]*old + prob*value;
            den[i] = den[i]*old + prob;
            mx[i] = next;
        }
    }
    #pragma unroll
    for (uint i = 0; i < N; i++) {
        if (first + i < shape.x) out[(first + i) * stride + base] = acc[i] / den[i];
    }
}

typedef decltype(m5_vis_attend<1>) m5_vis_attend_t;
template [[host_name("kernel_m5_vis_attend")]] kernel m5_vis_attend_t m5_vis_attend<1>;
template [[host_name("kernel_m5_vis_attend4")]] kernel m5_vis_attend_t m5_vis_attend<4>;
