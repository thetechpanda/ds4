/* Compare complete image embeddings without loading the language model. */
#include "../ds4.c"
#include <sys/time.h>

static double wall_seconds(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return (double)tv.tv_sec + (double)tv.tv_usec / 1000000.0;
}

static bool finite_f32_bits(float value) {
    uint32_t bits = 0;
    memcpy(&bits, &value, sizeof(bits));
    return (bits & 0x7f800000u) != 0x7f800000u;
}

static int compare_double(const void *a, const void *b) {
    const double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static uint64_t embedding_hash(const float *data, size_t values) {
    const uint8_t *bytes = (const uint8_t *)data;
    uint64_t hash = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < values * sizeof(float); i++)
        hash = (hash ^ bytes[i]) * UINT64_C(1099511628211);
    return hash;
}

static bool benchmark_image(ds4_engine *engine, const char *path) {
    double samples[6];
    ds4_vision_embedding first = {0};
    char err[256] = {0};
    for (unsigned run = 0; run < 7; run++) {
        ds4_vision_embedding next = {0};
        const double start = wall_seconds();
        if (!ds4_engine_vision_encode_file(engine, path, &next, err, sizeof(err))) {
            fprintf(stderr, "%s: vision encode failed: %s\n", path, err);
            ds4_vision_embedding_free(&first);
            return false;
        }
        const double elapsed = (wall_seconds() - start) * 1000.0;
        const size_t values = (size_t)next.token_count * engine->mistral5_vision_weights.proj_dim;
        if (run == 0) {
            first = next;
            continue;
        }
        if (!first.data || !next.data || next.token_count != first.token_count ||
            next.grid_width != first.grid_width || next.grid_height != first.grid_height ||
            memcmp(next.data, first.data, values * sizeof(float)) != 0) {
            fprintf(stderr, "%s: repeated Metal embeddings differ\n", path);
            ds4_vision_embedding_free(&first);
            ds4_vision_embedding_free(&next);
            return false;
        }
        samples[run - 1] = elapsed;
        ds4_vision_embedding_free(&next);
    }
    qsort(samples, sizeof(samples) / sizeof(samples[0]), sizeof(samples[0]), compare_double);
    const size_t values = (size_t)first.token_count * engine->mistral5_vision_weights.proj_dim;
    size_t nonfinite = 0;
    for (size_t i = 0; i < values; i++) nonfinite += !finite_f32_bits(first.data[i]);
    printf("%s: image=%ux%u grid=%ux%u tokens=%u median_ms=%.3f nonfinite=%zu hash=%016llx\n",
           path, first.width, first.height, first.grid_width, first.grid_height,
           first.token_count, (samples[2] + samples[3]) * 0.5,
           nonfinite,
           (unsigned long long)embedding_hash(first.data, values));
    ds4_vision_embedding_free(&first);
    if (nonfinite) fprintf(stderr, "%s: embedding contains %zu non-finite values\n", path, nonfinite);
    return nonfinite == 0;
}

static bool check_patch_rows(const ds4_model *vm, const ds4_tensor *w) {
    const uint32_t in = w->dim[0], out = w->dim[1], rows = 17;
    float *x = xmalloc((size_t)rows * in * sizeof(float));
    float *y = xmalloc((size_t)rows * out * sizeof(float));
    float *ref = xmalloc((size_t)out * sizeof(float));
    for (size_t i = 0; i < (size_t)rows * in; i++) x[i] = ((int)(i % 113) - 56) / 29.0f;
    m5_vis_mm_mt(vm, w, x, y, rows);
    bool ok = true;
    for (uint32_t i = 0; ok && i < rows; i++) {
        qwen4_ref_matvec(vm, w, x + (size_t)i * in, ref);
        for (uint32_t j = 0; j < out; j++) {
            if (!(fabsf(y[(size_t)i * out + j] - ref[j]) <= 1e-6f * (1 + fabsf(ref[j])))) {
                fprintf(stderr, "patch %u channel %u differs from reference\n", i, j);
                ok = false;
                break;
            }
        }
    }
    free(ref);
    free(y);
    free(x);
    return ok;
}

static bool check(ds4_engine *engine, uint32_t width, uint32_t height) {
    ds4_image image = {.width = width, .height = height};
    image.rgb = xmalloc((size_t)width * height * 3);
    for (uint32_t i = 0; i < width * height * 3; ++i)
        image.rgb[i] = (uint8_t)(i * 37u + (i / width) * 11u + i / 17u);
    ds4_vision_embedding cpu = {0}, gpu = {0};
    char err[256] = {0};
    engine->backend = DS4_BACKEND_CPU;
    bool ok = ds4_engine_vision_encode_image(engine, &image, &cpu, err, sizeof(err));
    engine->backend = DS4_BACKEND_METAL;
    ok = ok && ds4_engine_vision_encode_image(engine, &image, &gpu, err, sizeof(err)) &&
         gpu.token_count && gpu.token_count == cpu.token_count &&
         gpu.grid_width == cpu.grid_width && gpu.grid_height == cpu.grid_height;
    const uint32_t dim = engine->mistral5_vision_weights.proj_dim;
    double worst = 0;
    for (uint32_t i = 0; ok && i < gpu.token_count; ++i) {
        double diff = 0, norm = 0;
        for (uint32_t d = 0; d < dim; ++d) {
            const size_t idx = (size_t)i * dim + d;
            double ref = cpu.data[idx], delta = gpu.data[idx] - ref;
            diff += delta * delta;
            norm += ref * ref;
        }
        double error = sqrt(diff / fmax(norm, 1e-30));
        if (!(error <= 0.005)) ok = false;
        worst = fmax(worst, error);
    }
    printf("%ux%u: %u rows, worst relative L2 %.7g\n", width, height, gpu.token_count, worst);
    if (!ok) fprintf(stderr, "Mistral 5 vision mismatch: %s\n", err);
    ds4_vision_embedding_free(&cpu);
    ds4_vision_embedding_free(&gpu);
    ds4_image_free(&image);
    return ok;
}

int main(int argc, char **argv) {
    const bool bench = argc >= 4 && strcmp(argv[2], "--bench") == 0;
    if (argc != 2 && !bench) {
        fprintf(stderr, "usage: %s VISION-BF16.gguf [--bench IMAGE ...]\n", argv[0]);
        return 2;
    }
    ds4_engine *e = xcalloc(1, sizeof(*e));
    ds4_model language = {.fd = -1, .ngram_fd = -1};
    ds4_model *vm = &e->vision_model;
    bool embedded = false;
    model_open(&language, argv[1], true, false);
    embedded = model_take_mistral5_vision(vm, &language);
    if (!embedded) {
        model_close(&language);
        language = (ds4_model){.fd = -1, .ngram_fd = -1};
        model_open(vm, argv[1], true, false);
    }
    mistral5_vision_weights_bind(&e->mistral5_vision_weights, vm);
    e->vision_kind = DS4_VISION_MISTRAL5;
    e->vision_ready = true;
    e->vision_map_ready = ds4_gpu_init() && ds4_gpu_set_model_map_range(vm->map, vm->size,
            vm->tensor_data_pos, vm->size - vm->tensor_data_pos, vm->max_tensor_bytes);
#if defined(__APPLE__)
    const bool projector_compatible = e->mistral5_vision_weights.spatial_merge_size == 2 &&
        e->mistral5_vision_weights.proj_dim <= 4ull * e->mistral5_vision_weights.dim &&
        !e->mistral5_vision_weights.proj0_b && !e->mistral5_vision_weights.proj2_b &&
        e->mistral5_vision_weights.patch_merger->type == DS4_TENSOR_BF16 &&
        e->mistral5_vision_weights.proj0_w->type == DS4_TENSOR_BF16 &&
        e->mistral5_vision_weights.proj2_w->type == DS4_TENSOR_BF16;
#else
    const bool projector_compatible = false;
#endif
    bool ok = e->vision_map_ready && m5_vis_bf16(&e->mistral5_vision_weights) &&
              projector_compatible;
    if (!ok) fprintf(stderr, "Expected a BF16 encoder with a Metal-compatible projector\n");
    else fprintf(stderr, "Mistral 5 vision source: %s GGUF\n", embedded ? "embedded" : "standalone");
    if (ok && bench) {
        e->backend = DS4_BACKEND_METAL;
        for (int i = 3; ok && i < argc; i++) ok = benchmark_image(e, argv[i]);
    } else if (ok) {
        ok = check_patch_rows(vm, e->mistral5_vision_weights.patch_conv);
        ok = ok && check(e, 28, 28) && check(e, 83, 57) && check(e, 140, 112);
        if (ok && e->mistral5_vision_weights.n_layers > 7) {
            e->mistral5_vision_weights.n_layers = 7;
            ok = check(e, 83, 57);
        }
    }
    ds4_gpu_cleanup();
    if (vm->map) model_close(vm);
    if (language.map) model_close(&language);
    free(e);
    return ok ? 0 : 1;
}
