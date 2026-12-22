#define _DARWIN_C_SOURCE

#include "ds4_gpu.h"

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define MXFP4_TYPE 39u
#define QK_MXFP4 32u
#define N_TOTAL_EXPERT 8u
#define N_EXPERT 6u
#define EXPERT_IN_DIM 768u
#define EXPERT_MID_DIM 4096u
#define OUT_DIM 768u

typedef struct {
    uint8_t e;
    uint8_t qs[QK_MXFP4 / 2u];
} block_mxfp4;

static const float mxfp4_values[16] = {
    0.0f, 0.5f, 1.0f, 1.5f, 2.0f, 3.0f, 4.0f, 6.0f,
   -0.0f,-0.5f,-1.0f,-1.5f,-2.0f,-3.0f,-4.0f,-6.0f,
};

bool ds4_log_is_tty(FILE *fp) {
    (void)fp;
    return false;
}

static uint64_t align_up(uint64_t value, uint64_t alignment) {
    return (value + alignment - 1u) / alignment * alignment;
}

static float e8m0_to_f32(uint8_t e) {
    const uint32_t bits = e == 0 ? 0x00400000u : (uint32_t)e << 23u;
    float value;
    memcpy(&value, &bits, sizeof(value));
    return value;
}

static float dot_mxfp4(const block_mxfp4 *row, const float *x, uint32_t width) {
    float sum = 0.0f;
    const uint32_t blocks_per_row = width / QK_MXFP4;
    for (uint32_t block = 0; block < blocks_per_row; block++) {
        const block_mxfp4 *b = row + block;
        const float scale = e8m0_to_f32(b->e);
        for (uint32_t i = 0; i < QK_MXFP4 / 2u; i++) {
            const uint8_t q = b->qs[i];
            sum += scale * mxfp4_values[q & 15u] *
                   x[block * QK_MXFP4 + i];
            sum += scale * mxfp4_values[q >> 4u] *
                   x[block * QK_MXFP4 + i + QK_MXFP4 / 2u];
        }
    }
    return sum;
}

static void fill_matrix(block_mxfp4 *matrix, uint32_t rows, uint32_t cols,
                        uint32_t salt) {
    const uint32_t blocks_per_row = cols / QK_MXFP4;
    const uint64_t blocks_per_expert = (uint64_t)rows * blocks_per_row;
    for (uint32_t expert = 0; expert < N_TOTAL_EXPERT; expert++) {
        for (uint32_t row = 0; row < rows; row++) {
            block_mxfp4 *blocks = matrix +
                (uint64_t)expert * blocks_per_expert +
                (uint64_t)row * blocks_per_row;
            for (uint32_t block = 0; block < blocks_per_row; block++) {
                block_mxfp4 *b = blocks + block;
                b->e = (uint8_t)(120u +
                    ((salt + expert * 3u + row + block * 5u) % 6u));
                for (uint32_t i = 0; i < QK_MXFP4 / 2u; i++) {
                    const uint8_t lo = (uint8_t)(
                        (salt + expert * 7u + row * 3u + block + i) & 15u);
                    const uint8_t hi = (uint8_t)(
                        (salt * 3u + expert + row * 5u + block * 7u + i * 3u) & 15u);
                    b->qs[i] = (uint8_t)(lo | (hi << 4u));
                }
            }
        }
    }
}

static int compare_values(const char *name, const float *actual,
                          const float *expected, uint64_t count,
                          float tolerance) {
    float max_abs = 0.0f;
    double sum_sq = 0.0;
    uint64_t max_index = 0;
    for (uint64_t i = 0; i < count; i++) {
        if (!isfinite(actual[i]) || !isfinite(expected[i])) {
            fprintf(stderr,
                    "MXFP4 MPP scratch %s non-finite at %llu\n",
                    name, (unsigned long long)i);
            return 0;
        }
        const float error = fabsf(actual[i] - expected[i]);
        if (error > max_abs) {
            max_abs = error;
            max_index = i;
        }
        sum_sq += (double)error * error;
    }
    const double rms = sqrt(sum_sq / (double)count);
    fprintf(stderr,
            "MXFP4 MPP scratch %-6s max_abs=%g rms=%g at=%llu tol=%g\n",
            name, max_abs, rms, (unsigned long long)max_index, tolerance);
    return max_abs <= tolerance;
}

static int run_batch_fixture(uint32_t n_tokens,
                             const void *model,
                             uint64_t model_size,
                             uint64_t gate_offset,
                             uint64_t up_offset,
                             uint64_t down_offset,
                             uint64_t gate_expert_bytes,
                             uint64_t gate_row_bytes,
                             uint64_t down_expert_bytes,
                             uint64_t down_row_bytes) {
    static const int32_t selected[N_EXPERT] = { 0, 2, 3, 5, 6, 7 };
    static const float weights[N_EXPERT] = {
        0.24f, 0.20f, 0.18f, 0.16f, 0.12f, 0.10f,
    };
    const uint64_t pairs = (uint64_t)n_tokens * N_EXPERT * EXPERT_MID_DIM;
    const uint64_t down_count = (uint64_t)n_tokens * N_EXPERT * OUT_DIM;
    const uint64_t out_count = (uint64_t)n_tokens * OUT_DIM;
    const uint64_t x_count = (uint64_t)n_tokens * EXPERT_IN_DIM;
    const size_t x_bytes = (size_t)x_count * sizeof(float);
    const size_t route_bytes = (size_t)n_tokens * N_EXPERT * sizeof(int32_t);
    const size_t weight_bytes = (size_t)n_tokens * N_EXPERT * sizeof(float);
    const size_t pair_bytes = (size_t)pairs * sizeof(float);
    const size_t down_bytes = (size_t)down_count * sizeof(float);
    const size_t out_bytes = (size_t)out_count * sizeof(float);
    const size_t mid_half_bytes = (size_t)pairs * sizeof(_Float16);

    float *x = calloc((size_t)x_count, sizeof(float));
    int32_t *route_ids = calloc((size_t)n_tokens * N_EXPERT, sizeof(int32_t));
    float *route_weights = calloc((size_t)n_tokens * N_EXPERT, sizeof(float));
    float *mid_expected = calloc((size_t)pairs, sizeof(float));
    float *mid_actual = calloc((size_t)pairs, sizeof(float));
    _Float16 *mid_storage = calloc((size_t)pairs, sizeof(_Float16));
    float *down_expected = calloc((size_t)down_count, sizeof(float));
    float *down_actual = calloc((size_t)down_count, sizeof(float));
    float *out_expected = calloc((size_t)out_count, sizeof(float));
    float *out_actual = calloc((size_t)out_count, sizeof(float));
    const size_t poison_bytes =
        mid_half_bytes > down_bytes ? mid_half_bytes : down_bytes;
    uint8_t *poison = malloc(poison_bytes);
    ds4_gpu_tensor *x_tensor = NULL;
    ds4_gpu_tensor *selected_tensor = NULL;
    ds4_gpu_tensor *weights_tensor = NULL;
    ds4_gpu_tensor *gate_tensor = NULL;
    ds4_gpu_tensor *up_tensor = NULL;
    ds4_gpu_tensor *mid_tensor = NULL;
    ds4_gpu_tensor *down_tensor = NULL;
    ds4_gpu_tensor *out_tensor = NULL;
    int ok = x && route_ids && route_weights && mid_expected && mid_actual &&
        mid_storage && down_expected && down_actual && out_expected &&
        out_actual && poison;

    for (uint32_t i = 0; i < EXPERT_IN_DIM; i++) {
        const float value = (float)((int32_t)((i * 13u) % 31u) - 15) / 64.0f;
        for (uint32_t token = 0; token < n_tokens; token++) {
            x[(uint64_t)token * EXPERT_IN_DIM + i] = value;
        }
    }
    for (uint32_t token = 0; token < n_tokens; token++) {
        memcpy(route_ids + (uint64_t)token * N_EXPERT,
               selected, sizeof(selected));
        memcpy(route_weights + (uint64_t)token * N_EXPERT,
               weights, sizeof(weights));
    }

    const block_mxfp4 *gate =
        (const block_mxfp4 *)((const uint8_t *)model + gate_offset);
    const block_mxfp4 *up =
        (const block_mxfp4 *)((const uint8_t *)model + up_offset);
    const block_mxfp4 *down =
        (const block_mxfp4 *)((const uint8_t *)model + down_offset);
    const uint64_t gate_blocks_per_expert =
        gate_expert_bytes / sizeof(block_mxfp4);
    const uint64_t gate_blocks_per_row = gate_row_bytes / sizeof(block_mxfp4);
    const uint64_t down_blocks_per_expert =
        down_expert_bytes / sizeof(block_mxfp4);
    const uint64_t down_blocks_per_row = down_row_bytes / sizeof(block_mxfp4);
    float *mid_one = calloc((size_t)N_EXPERT * EXPERT_MID_DIM, sizeof(float));
    float *down_one = calloc((size_t)N_EXPERT * OUT_DIM, sizeof(float));
    if (!mid_one || !down_one) ok = 0;
    if (ok) {
        for (uint32_t slot = 0; slot < N_EXPERT; slot++) {
            const uint32_t expert = (uint32_t)selected[slot];
            for (uint32_t row = 0; row < EXPERT_MID_DIM; row++) {
                const float g0 = dot_mxfp4(
                    gate + (uint64_t)expert * gate_blocks_per_expert +
                        (uint64_t)row * gate_blocks_per_row,
                    x, EXPERT_IN_DIM);
                const float u0 = dot_mxfp4(
                    up + (uint64_t)expert * gate_blocks_per_expert +
                        (uint64_t)row * gate_blocks_per_row,
                    x, EXPERT_IN_DIM);
                const float g = fminf(g0, 7.0f);
                const float u = fmaxf(-7.0f, fminf(u0, 7.0f));
                mid_one[(uint64_t)slot * EXPERT_MID_DIM + row] =
                    (float)(_Float16)((g / (1.0f + expf(-g))) * u * weights[slot]);
            }
        }
        for (uint32_t slot = 0; slot < N_EXPERT; slot++) {
            const uint32_t expert = (uint32_t)selected[slot];
            for (uint32_t row = 0; row < OUT_DIM; row++) {
                down_one[(uint64_t)slot * OUT_DIM + row] = dot_mxfp4(
                    down + (uint64_t)expert * down_blocks_per_expert +
                        (uint64_t)row * down_blocks_per_row,
                    mid_one + (uint64_t)slot * EXPERT_MID_DIM,
                    EXPERT_MID_DIM);
            }
        }
        for (uint32_t token = 0; token < n_tokens; token++) {
            memcpy(mid_expected + (uint64_t)token * N_EXPERT * EXPERT_MID_DIM,
                   mid_one, (size_t)N_EXPERT * EXPERT_MID_DIM * sizeof(float));
            memcpy(down_expected + (uint64_t)token * N_EXPERT * OUT_DIM,
                   down_one, (size_t)N_EXPERT * OUT_DIM * sizeof(float));
            float *out_row = out_expected + (uint64_t)token * OUT_DIM;
            for (uint32_t slot = 0; slot < N_EXPERT; slot++) {
                const float *down_slot = down_one + (uint64_t)slot * OUT_DIM;
                for (uint32_t row = 0; row < OUT_DIM; row++) {
                    out_row[row] += down_slot[row];
                }
            }
        }
    }
    free(down_one);
    free(mid_one);

    if (ok) {
        x_tensor = ds4_gpu_tensor_alloc(x_bytes);
        selected_tensor = ds4_gpu_tensor_alloc(route_bytes);
        weights_tensor = ds4_gpu_tensor_alloc(weight_bytes);
        gate_tensor = ds4_gpu_tensor_alloc(pair_bytes);
        up_tensor = ds4_gpu_tensor_alloc(pair_bytes);
        mid_tensor = ds4_gpu_tensor_alloc(pair_bytes);
        down_tensor = ds4_gpu_tensor_alloc(down_bytes);
        out_tensor = ds4_gpu_tensor_alloc(out_bytes);
        ok = x_tensor && selected_tensor && weights_tensor && gate_tensor &&
             up_tensor && mid_tensor && down_tensor && out_tensor;
    }
    if (ok) {
        ok = ds4_gpu_tensor_write(x_tensor, 0, x, x_bytes) &&
             ds4_gpu_tensor_write(selected_tensor, 0, route_ids, route_bytes) &&
             ds4_gpu_tensor_write(weights_tensor, 0, route_weights, weight_bytes);
        memset(poison, 0xa5, poison_bytes);
        ok = ok && ds4_gpu_tensor_write(mid_tensor, 0, poison, mid_half_bytes) &&
             ds4_gpu_tensor_write(down_tensor, 0, poison, down_bytes) &&
             ds4_gpu_tensor_write(out_tensor, 0, poison, out_bytes);
    }
    bool mid_is_f16 = false;
    if (ok) {
        ok = ds4_gpu_routed_moe_batch_tensor(
            out_tensor, gate_tensor, up_tensor, mid_tensor, down_tensor,
            model, model_size, gate_offset, up_offset, down_offset,
            MXFP4_TYPE, MXFP4_TYPE, gate_expert_bytes, gate_row_bytes,
            down_expert_bytes, down_row_bytes,
            EXPERT_IN_DIM, EXPERT_MID_DIM, OUT_DIM,
            selected_tensor, weights_tensor,
            N_TOTAL_EXPERT, N_EXPERT, 7.0f, x_tensor,
            0u, n_tokens, &mid_is_f16, true) != 0 && mid_is_f16;
    }
    if (ok) {
        ok = ds4_gpu_tensor_read(mid_tensor, 0, mid_storage, mid_half_bytes) &&
             ds4_gpu_tensor_read(down_tensor, 0, down_actual, down_bytes) &&
             ds4_gpu_tensor_read(out_tensor, 0, out_actual, out_bytes);
    }
    if (ok) {
        for (uint64_t i = 0; i < pairs; i++) {
            mid_actual[i] = (float)mid_storage[i];
        }
        fprintf(stderr,
                "MXFP4 MPP scratch fixture tokens=%u dims=%u/%u/%u\n",
                n_tokens, EXPERT_IN_DIM, EXPERT_MID_DIM, OUT_DIM);
        ok = compare_values("mid", mid_actual, mid_expected, pairs, 2.0e-3f) &&
             compare_values("per-route", down_actual, down_expected,
                            down_count, 5.0e-2f) &&
             compare_values("sum", out_actual, out_expected,
                            out_count, 5.0e-2f);
    }
    if (!ok) {
        fprintf(stderr, "MXFP4 MPP scratch fixture tokens=%u FAIL\n", n_tokens);
    }

    ds4_gpu_tensor_free(out_tensor);
    ds4_gpu_tensor_free(down_tensor);
    ds4_gpu_tensor_free(mid_tensor);
    ds4_gpu_tensor_free(up_tensor);
    ds4_gpu_tensor_free(gate_tensor);
    ds4_gpu_tensor_free(weights_tensor);
    ds4_gpu_tensor_free(selected_tensor);
    ds4_gpu_tensor_free(x_tensor);
    free(out_actual);
    free(out_expected);
    free(down_actual);
    free(down_expected);
    free(mid_storage);
    free(mid_actual);
    free(mid_expected);
    free(route_weights);
    free(route_ids);
    free(x);
    free(poison);
    return ok;
}

int main(void) {
    const uint64_t page = (uint64_t)getpagesize();
    const uint64_t gate_row_bytes =
        (EXPERT_IN_DIM / QK_MXFP4) * sizeof(block_mxfp4);
    const uint64_t gate_expert_bytes = EXPERT_MID_DIM * gate_row_bytes;
    const uint64_t down_row_bytes =
        (EXPERT_MID_DIM / QK_MXFP4) * sizeof(block_mxfp4);
    const uint64_t down_expert_bytes = OUT_DIM * down_row_bytes;
    const uint64_t gate_tensor_bytes = N_TOTAL_EXPERT * gate_expert_bytes;
    const uint64_t up_offset = align_up(gate_tensor_bytes, page);
    const uint64_t down_offset = align_up(up_offset + gate_tensor_bytes, page);
    const uint64_t model_size = align_up(
        down_offset + N_TOTAL_EXPERT * down_expert_bytes, page);
    void *model = NULL;
    if (posix_memalign(&model, (size_t)page, (size_t)model_size) != 0) {
        fprintf(stderr, "MXFP4 MPP scratch model allocation failed\n");
        return 1;
    }
    memset(model, 0, (size_t)model_size);
    fill_matrix((block_mxfp4 *)((uint8_t *)model),
                EXPERT_MID_DIM, EXPERT_IN_DIM, 1u);
    fill_matrix((block_mxfp4 *)((uint8_t *)model + up_offset),
                EXPERT_MID_DIM, EXPERT_IN_DIM, 5u);
    fill_matrix((block_mxfp4 *)((uint8_t *)model + down_offset),
                OUT_DIM, EXPERT_MID_DIM, 9u);

    int ok = ds4_gpu_init() && ds4_gpu_set_model_map(model, model_size);
    ds4_gpu_set_quality(false);
    ds4_gpu_set_ssd_streaming(false);
    /* Every one of the six selected experts receives all rows: 48 tokens
     * exercise a 32+16 work-list split, while 64 tokens exercise two full
     * 32-row descriptors at the Nano 768/4096/768 dimensions. */
    if (ok) {
        ok = run_batch_fixture(48u, model, model_size, 0, up_offset,
                               down_offset, gate_expert_bytes, gate_row_bytes,
                               down_expert_bytes, down_row_bytes);
    }
    if (ok) {
        ok = run_batch_fixture(64u, model, model_size, 0, up_offset,
                               down_offset, gate_expert_bytes, gate_row_bytes,
                               down_expert_bytes, down_row_bytes);
    }
    ds4_gpu_cleanup();
    free(model);
    if (ok) {
        fprintf(stderr, "MXFP4 MPP scratch regression PASS\n");
        return 0;
    }
    return 1;
}
