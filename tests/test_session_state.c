/* Exercise private session bookkeeping without loading a model. The GPU build
 * also runs speculative rollback through the real pooled-indexer kernel. */
#include "../ds4.c"
#include "../ds4_kvstore.h"
#include <assert.h>

static void test_m5_mixer_aux_layout(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    const ds4_mistral5_cfg saved_m5 = g_ds4_m5;
    g_ds4_shape = DS4_SHAPE_MISTRAL5_NANO;
    memset(&g_ds4_m5, 0, sizeof(g_ds4_m5));
    g_ds4_m5.gdp_v_head = 24;
    g_ds4_m5.gdp_v_head_dim = 64;
    g_ds4_m5.gdp_num_householder = 3;
    g_ds4_m5.expert_latent_dim = 768;

    const m5_mixer_aux_layout no_dsa =
        m5_mixer_aux_plan(DS4_N_EMBD, 4096, 24 * 64, 24, 3, 0, 0);
    const uint64_t no_dsa_sizes[] = {24, 72, 1536, 4096, 1536, 0, 0, 0, 0};
    const uint64_t no_dsa_got[] = {no_dsa.dec, no_dsa.beta, no_dsa.gate, no_dsa.out,
                                   no_dsa.normed_out, no_dsa.idx_qin, no_dsa.idx_qi,
                                   no_dsa.idx_ki_raw, no_dsa.idx_wi};
    uint64_t offset = 0;
    for (size_t i = 0; i < sizeof(no_dsa_sizes) / sizeof(no_dsa_sizes[0]); i++) {
        assert(no_dsa_got[i] == no_dsa_sizes[i]);
        offset += no_dsa_got[i];
    }
    assert(offset == no_dsa.total && no_dsa.total == 7264);
    assert(m5_mixer_aux_floats(4096, 24 * 64) == no_dsa.total);

    const m5_mixer_aux_layout dsa =
        m5_mixer_aux_plan(DS4_N_EMBD, 4096, 24 * 64, 24, 3, 4, 128);
    const uint64_t max_ff = DS4_N_FF_DENSE > (uint64_t)DS4_N_EXPERT_USED * g_ds4_m5.expert_latent_dim
        ? DS4_N_FF_DENSE : (uint64_t)DS4_N_EXPERT_USED * g_ds4_m5.expert_latent_dim;
    assert(dsa.idx_qin == 3072 && dsa.idx_qi == 512 &&
           dsa.idx_ki_raw == 128 && dsa.idx_wi == 4);
    assert(max_ff == 12288 && dsa.total == 10980 && dsa.total <= max_ff);
    assert((uint64_t)2048 * dsa.total * sizeof(float) == 89948160u);
    assert((uint64_t)4096 * dsa.total * sizeof(float) == 179896320u);
    const m5_mixer_aux_layout too_big =
        m5_mixer_aux_plan(DS4_N_EMBD, 4096, 24 * 64, 24, 3, 16, 128);
    assert(too_big.total == 12528 && too_big.total > max_ff);
    g_ds4_m5.dsa_n_head = 4;
    g_ds4_m5.dsa_head_dim = 128;
    assert(m5_mixer_aux_floats(4096, 24 * 64) == dsa.total);
    g_ds4_m5.dsa_n_head = 0;
    g_ds4_m5.dsa_head_dim = 0;

    /* The Metal estimator omits this T-row scratch when it fits in ffn_h. */
    const uint32_t chunks[] = {2048, 4096};
    for (size_t i = 0; i < sizeof(chunks) / sizeof(chunks[0]); i++) {
        const uint32_t chunk = chunks[i];
        const ds4_context_memory cpu =
            mistral5_context_memory_estimate(DS4_BACKEND_CPU, 262144, chunk, false);
        const ds4_context_memory metal =
            mistral5_context_memory_estimate(DS4_BACKEND_METAL, 262144, chunk, false);
        assert(cpu.prefill_cap == chunk && metal.prefill_cap == chunk);
        assert(cpu.scratch_bytes - metal.scratch_bytes ==
               (uint64_t)chunk * no_dsa.total * sizeof(float));
    }

    g_ds4_m5 = saved_m5;
    g_ds4_shape = saved_shape;
}

static void test_mistral5_area_patches(void) {
    const float mean[] = {0, 0, 0}, std[] = {1, 1, 1};
    uint8_t rgb[5 * 5 * 3] = {0};
    for (uint32_t y = 0; y < 5; y++)
        for (uint32_t x = 0; x < 5; x++) rgb[(y * 5 + x) * 3] = x * 50;
    ds4_image im = {.width = 5, .height = 5, .rgb = rgb};
    ds4_image_patches patches;
    char err[128];
    assert(ds4_image_preprocess_mistral5(&patches, &im, 2, 1, 2, mean, std, err, sizeof(err)));
    assert(patches.content_width == 2 && patches.content_height == 2);
    assert(fabsf(patches.patches[0] * 255 - 40) < 1e-4f &&
           fabsf(patches.patches[1] * 255 - 160) < 1e-4f);
    ds4_image_patches_free(&patches);
    im.height = 1;
    assert(ds4_image_preprocess_mistral5(&patches, &im, 2, 1, 2, mean, std, err, sizeof(err)));
    assert(fabsf(patches.patches[0] * 255 - 30) < 1e-4f &&
           fabsf(patches.patches[3] * 255 - 140) < 1e-4f);
    ds4_image_patches_free(&patches);
    im.width = 3;
    assert(ds4_image_preprocess_mistral5(&patches, &im, 2, 1, 4, mean, std, err, sizeof(err)));
    assert(fabsf(patches.patches[1] * 255 - 100.f / 3) < 1e-4f &&
           fabsf(patches.patches[12] * 255 - 200.f / 3) < 1e-4f);
    ds4_image_patches_free(&patches);

    /* At 1280 -> 1288, OpenCV samples column 639 for output column 644. */
    uint8_t stripe[1280 * 3] = {0};
    stripe[639 * 3] = 255;
    im = (ds4_image){.width = 1280, .height = 1, .rgb = stripe};
    assert(ds4_image_preprocess_mistral5(&patches, &im, 2, 14, 1288, mean, std, err, sizeof(err)));
    assert(patches.content_width == 1288 && patches.patches[(644 / 2) * 12] == 1.f);
    ds4_image_patches_free(&patches);
}

static void test_vision_prefix(void) {
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->checkpoint_valid = true;
    s->checkpoint.len = 100;
    ds4_vision_span images[2] = {
        {.token_start = 100, .embedding = {.token_count = 10, .fingerprint = {1}}},
        {.token_start = 150, .embedding = {.token_count = 10, .fingerprint = {2}}},
    };
    assert(ds4_session_vision_prefix_matches(s, NULL, 0));
    assert(ds4_session_vision_prefix_matches(s, images, 1));
    assert(!ds4_session_vision_state_matches(s, images, 1));
    images[0].token_start = 99;
    assert(!ds4_session_vision_prefix_matches(s, images, 1));
    ds4_vision_identity old = {.token_start = 50, .token_count = 10, .fingerprint = {1}};
    s->checkpoint_images = &old;
    s->checkpoint_image_count = 1;
    images[0].token_start = 50;
    assert(ds4_session_vision_state_matches(s, images, 1));
    assert(ds4_session_vision_prefix_matches(s, images, 2));
    assert(!ds4_session_vision_state_matches(s, images, 2));
    assert(!ds4_session_vision_prefix_matches(s, NULL, 0));
    images[0].embedding.fingerprint[0] ^= 1;
    assert(!ds4_session_vision_prefix_matches(s, images, 2));
    images[0].embedding.fingerprint[0] ^= 1;
    images[0].token_start++;
    assert(!ds4_session_vision_prefix_matches(s, images, 2));
    images[0].token_start--;
    images[0].token_start = 7;
    assert(ds4_session_rebase_vision_state(s, images, 1));
    assert(images[0].token_start == 50);
    images[0].token_start = 7;
    assert(!ds4_session_rebase_vision_state(s, images, 2));
    assert(images[0].token_start == 7);
    images[0].embedding.fingerprint[0] ^= 1;
    assert(!ds4_session_rebase_vision_state(s, images, 1));
    assert(images[0].token_start == 7);
    images[0].embedding.fingerprint[0] ^= 1;
    images[0].embedding.token_count++;
    assert(!ds4_session_rebase_vision_state(s, images, 1));
    images[0].embedding.token_count--;
    images[0].token_start = 50;
    images[1].token_start = 99;
    assert(!ds4_session_vision_prefix_matches(s, images, 2));
    ds4_vision_identity pair[2] = {
        {.token_start = 50, .token_count = 10, .fingerprint = {1}},
        {.token_start = 70, .token_count = 10, .fingerprint = {2}},
    };
    s->checkpoint_images = pair;
    s->checkpoint_image_count = 2;
    images[0].token_start = 7;
    images[1].token_start = 8;
    images[1].embedding.fingerprint[31] ^= 1;
    assert(!ds4_session_rebase_vision_state(s, images, 2));
    assert(images[0].token_start == 7 && images[1].token_start == 8);
    images[1].embedding.fingerprint[31] ^= 1;
    assert(ds4_session_rebase_vision_state(s, images, 2));
    assert(images[0].token_start == 50 && images[1].token_start == 70);
    assert(ds4_session_vision_state_matches(s, images, 2));
    ds4_vision_span swapped[2] = {images[1], images[0]};
    assert(!ds4_session_rebase_vision_state(s, swapped, 2));
    assert(!ds4_session_vision_prefix_matches(s, swapped, 2));
    s->checkpoint_valid = false;
    assert(!ds4_session_vision_prefix_matches(s, images, 2));
    assert(!ds4_session_rebase_vision_state(s, images, 2));
    free(s);
}

/* Fingerprint-prefix reuse: positions may differ (hidden reasoning shifts them
 * and rebase repairs them), appended images are allowed, but a fingerprint or
 * row-count change is never reusable.  This predicate gates the server's live
 * reuse probe, so a mismatch must never look reusable. */
static void test_vision_fingerprint_prefix(void) {
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->checkpoint_valid = true;
    s->checkpoint.len = 100;
    ds4_vision_identity ckpt = {.token_start = 50, .token_count = 10,
                                .fingerprint = {1}};
    s->checkpoint_images = &ckpt;
    s->checkpoint_image_count = 1;

    ds4_vision_span images[2] = {
        {.token_start = 50, .embedding = {.token_count = 10, .fingerprint = {1}}},
        {.token_start = 90, .embedding = {.token_count = 10, .fingerprint = {2}}},
    };
    assert(ds4_session_vision_fingerprint_prefix_matches(s, images, 1));
    /* Appended image: allowed, as long as the historical one still matches. */
    assert(ds4_session_vision_fingerprint_prefix_matches(s, images, 2));
    /* Shifted historical position (rebase's job), same identity: still reusable. */
    images[0].token_start = 7;
    assert(ds4_session_vision_fingerprint_prefix_matches(s, images, 1));
    assert(ds4_session_vision_fingerprint_prefix_matches(s, images, 2));
    /* Different pixels: never reusable. */
    images[0].embedding.fingerprint[0] ^= 1;
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images, 1));
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images, 2));
    images[0].embedding.fingerprint[0] ^= 1;
    /* Different row count is a different image to the model. */
    images[0].embedding.token_count++;
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images, 1));
    images[0].embedding.token_count--;
    /* Dropping the historical image (or any image) is not a prefix extension. */
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, NULL, 0));
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images + 1, 1));
    /* A text-only request cannot reuse an image-conditioned checkpoint. */
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images, 0));
    /* Invalid checkpoints never match. */
    s->checkpoint_valid = false;
    assert(!ds4_session_vision_fingerprint_prefix_matches(s, images, 2));
    assert(!ds4_session_vision_fingerprint_prefix_matches(NULL, images, 2));
    free(s);

    /* Same pixel hash and row count still miss an old Mistral checkpoint
     * whose identity was the raw image hash before the resize algorithm fix. */
    ds4_session old_m5 = {0};
    old_m5.checkpoint_valid = true;
    old_m5.checkpoint.len = 100;
    uint8_t raw[32] = {0x47};
    ds4_vision_identity old_identity = {.token_start = 20, .token_count = 10};
    memcpy(old_identity.fingerprint, raw, sizeof(raw));
    old_m5.checkpoint_images = &old_identity;
    old_m5.checkpoint_image_count = 1;
    ds4_vision_span new_m5 = {.token_start = 20, .embedding = {.token_count = 10}};
    ds4_mistral5_vision_fingerprint(raw, new_m5.embedding.fingerprint);
    assert(!ds4_session_vision_fingerprint_prefix_matches(&old_m5, &new_m5, 1));
    /* The previous area-resize implementation also has a distinct identity. */
    const uint8_t old_area_v1[32] = {
        0x9a, 0xb9, 0x5d, 0xca, 0xc9, 0xd9, 0x3b, 0x14, 0x2e, 0x1d, 0x62, 0x32, 0x66, 0xf3, 0x65, 0x0b, 0x8f, 0x51, 0xb4, 0xe9, 0xc0, 0x12, 0xc1, 0x21, 0x5d, 0x2b, 0xa7, 0x18, 0x2c, 0x33, 0xee, 0xbe
    };
    memcpy(old_identity.fingerprint, old_area_v1, sizeof(raw));
    assert(!ds4_session_vision_fingerprint_prefix_matches(&old_m5, &new_m5, 1));
    memcpy(old_identity.fingerprint, new_m5.embedding.fingerprint, sizeof(raw));
    assert(ds4_session_vision_fingerprint_prefix_matches(&old_m5, &new_m5, 1));
}

static void test_rewind(void) {
    ds4_engine e = { .backend = DS4_BACKEND_CPU };
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    s->ctx_size = 1024;
    for (int i = 0; i < 260; i++) ds4_tokens_push(&s->checkpoint, i);
    s->checkpoint_valid = true;
    s->mtp_draft_valid = true;
    s->checkpoint_images = calloc(1, sizeof(*s->checkpoint_images));
    assert(s->checkpoint_images);
    s->checkpoint_image_count = 1;
    ds4_vision_identity *images = s->checkpoint_images;

    ds4_session_rewind(s, 260);
    assert(s->checkpoint_valid && s->mtp_draft_valid);
    ds4_session_rewind(s, 300);
    assert(s->checkpoint.len == 260 && s->checkpoint_valid);
    const int boundaries[] = {259, 256, 255, 128, 127, 4, 3, 0};
    for (size_t i = 0; i < sizeof(boundaries) / sizeof(*boundaries); i++) {
        s->checkpoint_valid = true;
        ds4_session_rewind(s, boundaries[i]);
        assert(s->checkpoint.len == boundaries[i]);
        assert(!s->checkpoint_valid && !s->mtp_draft_valid);
        assert(s->checkpoint_images == images && s->checkpoint_image_count == 1);
        assert(ds4_session_common_prefix(s, &s->checkpoint) == 0);
        assert(ds4_session_argmax(s) == -1);
        assert(ds4_session_argmax_excluding(s, 1) == -1);
        assert(ds4_session_argmax_ignoring_eos(s, DS4_THINK_NONE) == -1);
        uint64_t rng = 1;
        assert(ds4_session_sample(s, 1, 0, 1, 0, &rng) == -1);
        char err[256] = "";
        int accepted[2];
        assert(ds4_session_eval(s, 1, err, sizeof(err)) != 0);
        assert(strstr(err, "synchronized checkpoint"));
        assert(ds4_session_eval_speculative(s, 1, 2, -1, 1, 0, 1, 0,
                    &rng, accepted, 2, err, sizeof(err)) == -1);
    }
    ds4_session_rewind(s, -1);
    ds4_session_rewind(NULL, 0);
    ds4_session_free(s);
}

static void test_session_memory(void) {
    const uint64_t gib = UINT64_C(1) << 30;
    ds4_engine e = { .backend = DS4_BACKEND_METAL,
                     .placement_session_count_hint = 4 };
    assert(ds4_engine_glm_graph_budget(&e, 2*gib) == 8*gib);
    e.glm_session_count = 1;
    e.glm_session_graph_bytes = 3*gib;
    assert(ds4_engine_glm_graph_budget(&e, 2*gib) == 9*gib);
    e.glm_session_count = 4;
    e.glm_session_graph_bytes = 8*gib;
    assert(ds4_engine_glm_graph_budget(&e, 3*gib) == 11*gib);
    e.placement_session_count_hint = 0;
    assert(ds4_engine_glm_graph_budget(&e, 3*gib) == 11*gib);
    assert(ds4_engine_glm_graph_budget(&e, UINT64_MAX) == UINT64_MAX);
    e.backend = DS4_BACKEND_CUDA;
    assert(ds4_engine_glm_graph_budget(&e, 3*gib) == 3*gib);

    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    e.backend = DS4_BACKEND_CPU;
    s->engine = &e;
    s->glm_reserved_graph_bytes = 2*gib;
    ds4_session_free(s);
    assert(e.glm_session_count == 3 && e.glm_session_graph_bytes == 6*gib);
    e.backend = DS4_BACKEND_METAL;
    e.placement_session_count_hint = 4;
    assert(ds4_engine_glm_graph_budget(&e, 2*gib) == 8*gib);
}

static void test_payload_tokens(void) {
    FILE *fp = tmpfile();
    assert(fp);
    char err[256] = "";
    const uint32_t ids[] = {71, 19, 900, 4};
    for (size_t i = 0; i < 4; i++)
        assert(payload_write_u32(fp, ids[i], err, sizeof(err)) == 0);
    /* Opaque cache bytes are skipped, but the caller's trailer stays unread. */
    for (int i = 0; i < 65539; i++) assert(fputc('x', fp) != EOF);
    const long end = ftell(fp);
    assert(fputs("TRAILER", fp) >= 0);
    rewind(fp);
    ds4_tokens tokens = {0};
    assert(payload_read_tokens_for_rebuild(fp, 4, end,
                                           &tokens, err, sizeof(err)) == 0);
    assert(tokens.len == 4);
    for (int i = 0; i < 4; i++) assert(tokens.v[i] == (int)ids[i]);
    assert(ftell(fp) == end && fgetc(fp) == 'T');
    ds4_tokens_free(&tokens);
    rewind(fp);
    assert(payload_read_tokens_for_rebuild(fp, 4, 15,
                                           &tokens, err, sizeof(err)) != 0);
    assert(ftell(fp) == 0 && tokens.len == 0);
    assert(payload_read_tokens_for_rebuild(fp, 0, end,
                                           &tokens, err, sizeof(err)) != 0);
    rewind(fp);
    assert(payload_write_u32(fp, DS4_N_VOCAB, err, sizeof(err)) == 0);
    rewind(fp);
    assert(payload_read_tokens_for_rebuild(fp, 4, end,
                                           &tokens, err, sizeof(err)) != 0);
    assert(tokens.len == 0);
    rewind(fp);
    assert(payload_write_u32(fp, ids[0], err, sizeof(err)) == 0);
    rewind(fp);
    assert(payload_read_tokens_for_rebuild(fp, 4, end + 8,
                                           &tokens, err, sizeof(err)) != 0);
    ds4_tokens_free(&tokens);
    fclose(fp);
}

/* A tool call can finish on the first token of an accepted Mistral pair.
 * The following tool result must extend that checkpoint directly. */
static void test_m5_mtp_rewind(void) {
    const ds4_shape shape = g_ds4_shape;
    const ds4_mistral5_cfg cfg = g_ds4_m5;
    g_ds4_shape = DS4_SHAPE_MISTRAL5_MINI;
    g_ds4_shape.n_nextn_predict = 1;
    g_ds4_m5 = (ds4_mistral5_cfg){
        .n_blocks = 2, .block = {{.mixer = 'M'}, {.mixer = '*'}},
        .gdp_v_head = 1, .gdp_qk_head = 1, .gdp_qk_head_dim = 2,
        .gdp_v_head_dim = 2, .gdp_num_householder = 2, .gdp_conv_kernel = 3,
    };
    ds4_engine e = {.backend = DS4_BACKEND_CPU};
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    s->ctx_size = 16;
    s->logits = xcalloc(DS4_N_VOCAB, sizeof(float));
    s->m5_verify_logits = xcalloc(2 * DS4_N_VOCAB, sizeof(float));
    s->m5_state_ready = true;
    mistral5_ref_state *st = &s->m5_state;
    mistral5_ref_state_init(st, s->ctx_size);
    for (int i = 0; i < 9; i++) ds4_tokens_push(&s->checkpoint, i);
    s->checkpoint_valid = true;
    s->m5_rewind_end = 9;
    s->m5_rewind_mtp_pos = 2;
    st->mtp_pos = 3;
    st->last_h_prev[0] = 4;
    st->snap_gdp_state[0][0] = 5;
    st->snap_gdp_k_hist[0][0] = 6;
    s->m5_verify_logits[11] = 7;
    s->logits[12] = 8;
    assert(!ds4_session_rewind_speculative(s, 7));
    assert(ds4_session_pos(s) == 9 && ds4_session_argmax(s) == 12);
    ds4_session_rewind(s, 8);
    assert(ds4_session_common_prefix(s, &s->checkpoint) == 8);
    assert(st->mtp_pos == 2 && st->last_h[0] == 4);
    assert(st->gdp_state[0][0] == 5 && st->gdp_k_hist[0][0] == 6);
    assert(ds4_session_argmax(s) == 11);
    ds4_session_snapshot snap = {0};
    char err[192] = {0};
    st->kv_v[1][0] = 9;
    assert(!ds4_session_save_snapshot(s, &snap, err, sizeof(err)));
    st->kv_v[1][0] = 0;
    st->gdp_state[0][0] = 0;
    st->last_h_valid = true;
    s->logits[11] = 0;
    assert(!ds4_session_load_snapshot(s, &snap, err, sizeof(err)));
    assert(st->kv_v[1][0] == 9 && st->gdp_state[0][0] == 5);
    assert(!st->last_h_valid && st->mtp_pos == 0 && ds4_session_argmax(s) == 11);
    ds4_session_snapshot_free(&snap);
    /* A replacement at the same position must not revive the old pair. */
    ds4_tokens_push(&s->checkpoint, 13);
    assert(!ds4_session_rewind_speculative(s, 8));
    ds4_session_rewind(s, 8);
    assert(!ds4_session_checkpoint_valid(s));
    ds4_session_free(s);
    g_ds4_m5 = cfg;
    g_ds4_shape = shape;
}

#ifdef DS4_HAS_MISTRAL5_GPU
/* Greedy verification normally keeps both score rows on the device. */
static void test_m5_greedy_scores(void) {
    const ds4_shape saved = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_MISTRAL5_MINI;
    assert(ds4_gpu_init());
    ds4_engine e = {.backend = DS4_BACKEND_METAL};
    ds4_session *s = xcalloc(1, sizeof(*s));
    s->engine = &e;
    s->ctx_size = 16;
    const size_t bytes = DS4_N_VOCAB * sizeof(float);
    s->logits = xcalloc(1, bytes);
    s->sample_probs = xcalloc(1, bytes);
    s->m5_graph_ready = true;
    s->m5_graph.logits = ds4_gpu_tensor_alloc(2 * bytes);
    s->m5_graph.logit_rows_cap = 2;
    float *scores = xcalloc(2, bytes);
    scores[11] = 100;
    scores[DS4_N_VOCAB + 12] = 100;
    assert(ds4_gpu_tensor_write(s->m5_graph.logits, 0, scores, 2 * bytes));
    ds4_tokens_push(&s->checkpoint, 1);
    ds4_tokens_push(&s->checkpoint, 2);
    s->checkpoint_valid = true;
    s->m5_graph.pos = s->m5_graph.mtp_h_rows = 2;
    s->m5_argmax_valid = true;
    s->m5_argmax_tok = 12;
    s->m5_rewind_end = 2;
    s->m5_rewind_gpu = true;
    uint64_t rng = 42;
    assert(ds4_session_sample(s, 0, 0, 1, 0, &rng) == 12);
    assert(ds4_session_sample(s, 1, 1, 1, 0, &rng) == 12);
    assert(ds4_session_rewind_speculative(s, 1));
    assert(ds4_session_argmax(s) == 11);

    /* A sync with no new tokens must not expose stale host scores. */
    s->logits[11] = 0;
    s->m5_argmax_valid = true;
    s->m5_argmax_tok = 11;
    char err[128];
    assert(!ds4_session_sync(s, &s->checkpoint, err, sizeof(err)));
    assert(ds4_session_argmax(s) == 11);
    assert(ds4_session_copy_logits(s, scores, DS4_N_VOCAB) == (int)DS4_N_VOCAB);
    assert(scores[11] == 100);
    free(scores);
    ds4_session_free(s);
    ds4_gpu_cleanup();
    g_ds4_shape = saved;
}
#endif

static void test_snapshot_bytes(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    const uint32_t saved_ratio = g_ds4_compress_ratios[0];
    g_ds4_shape = DS4_SHAPE_FLASH;
    g_ds4_shape.n_layer = 1;
    g_ds4_shape.n_head_dim = 4;
    g_ds4_shape.n_vocab = 8;
    g_ds4_compress_ratios[0] = 0;
    ds4_engine e = {.backend = DS4_BACKEND_CPU};
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    s->ctx_size = 8;
    s->prefill_cap = 1;
    s->checkpoint_valid = true;
    s->logits = calloc(DS4_N_VOCAB, sizeof(float));
    assert(s->logits);
    kv_cache_init(&s->cpu_cache, 8, 0);
    for (int i = 0; i < 3; i++) ds4_tokens_push(&s->checkpoint, i);
    /* Every byte of the final float is nonzero, including the last byte. */
    const uint32_t bits = UINT32_C(0x3f9e0652);
    for (int i = 0; i < 3 * 4; i++)
        memcpy(s->cpu_cache.layer[0].raw_kv + i, &bits, sizeof(bits));
    ds4_session_snapshot snapshot = {0};
    const int lengths[] = {1, 3, 2, 3};
    for (size_t i = 0; i < sizeof(lengths) / sizeof(*lengths); i++) {
        s->checkpoint.len = lengths[i];
        s->cpu_cache.layer[0].n_raw = lengths[i];
        char err[192] = {0};
        FILE *fp = tmpfile();
        assert(fp);
        assert(ds4_session_save_payload(s, fp, err, sizeof(err)) == 0);
        const long bytes = ftell(fp);
        assert(bytes > 0);
        assert(ds4_session_save_snapshot(s, &snapshot, err, sizeof(err)) == 0);
        assert(snapshot.len == (uint64_t)bytes);
        rewind(fp);
        for (long j = 0; j < bytes; j++) {
            const int expected = fgetc(fp);
            if (expected != snapshot.ptr[j])
                fprintf(stderr, "snapshot byte %ld/%ld: expected=%d actual=%d\n",
                        j, bytes, expected, snapshot.ptr[j]);
            assert(expected == snapshot.ptr[j]);
        }
        assert(fgetc(fp) == EOF);
        fclose(fp);
    }
    ds4_session_snapshot_free(&snapshot);
    ds4_session_free(s);
    g_ds4_shape = saved_shape;
    g_ds4_compress_ratios[0] = saved_ratio;
}

/* Snapshot bulk conversion is opt-in in production. Keep a scalar exact
 * reference here, compare all half bit patterns and F32 rounding boundaries,
 * then print a CPU-only conversion screening benchmark. */
static void test_payload_f16_snapshot_conversion(void) {
    enum { HALF_N = 65536, F32_N = 262144, BENCH_ITERS = 80 };
    const char *old_gate = getenv("DS4_KV_SNAPSHOT_NEON");
    char *saved_gate = old_gate ? strdup(old_gate) : NULL;
    assert(!old_gate || saved_gate);
    assert(setenv("DS4_KV_SNAPSHOT_NEON", "0", 1) == 0);
    assert(!payload_snapshot_neon_enabled());
    assert(setenv("DS4_KV_SNAPSHOT_NEON", "1", 1) == 0);
#if defined(__APPLE__) && defined(__aarch64__) && defined(__ARM_NEON)
    assert(payload_snapshot_neon_enabled());
#else
    assert(!payload_snapshot_neon_enabled());
#endif

    uint16_t *half = malloc((size_t)HALF_N * sizeof(*half));
    float *half_ref = malloc((size_t)HALF_N * sizeof(*half_ref));
    float *half_bulk = malloc((size_t)HALF_N * sizeof(*half_bulk));
    float *values = malloc((size_t)F32_N * sizeof(*values));
    uint16_t *f32_ref = malloc((size_t)F32_N * sizeof(*f32_ref));
    uint16_t *f32_bulk = malloc((size_t)F32_N * sizeof(*f32_bulk));
    assert(half && half_ref && half_bulk && values && f32_ref && f32_bulk);
    if (!half || !half_ref || !half_bulk || !values || !f32_ref || !f32_bulk) {
        free(half); free(half_ref); free(half_bulk); free(values); free(f32_ref); free(f32_bulk);
        assert(saved_gate ? setenv("DS4_KV_SNAPSHOT_NEON", saved_gate, 1) == 0 : unsetenv("DS4_KV_SNAPSHOT_NEON") == 0);
        free(saved_gate);
        return;
    }

    for (uint32_t i = 0; i < HALF_N; i++) {
        half[i] = (uint16_t)i;
        half_ref[i] = f16_to_f32(half[i]);
    }
    payload_convert_f16_to_f32(half, half_bulk, HALF_N, true);
    assert(memcmp(half_ref, half_bulk, (size_t)HALF_N * sizeof(*half_ref)) == 0);
    for (size_t n = 0; n <= 17; n++) {
        payload_convert_f16_to_f32(half + 1, half_bulk, n, true);
        for (size_t i = 0; i < n; i++) half_ref[i] = f16_to_f32(half[i + 1]);
        assert(memcmp(half_ref, half_bulk, n * sizeof(*half_ref)) == 0);
    }

    size_t n_values = 0;
    for (uint32_t h = 0; h <= 0x7bffu; h++) {
        values[n_values++] = f16_to_f32((uint16_t)h);
        values[n_values++] = f16_to_f32((uint16_t)(h | 0x8000u));
    }
    for (uint32_t h = 0; h < 0x7bffu; h++) {
        const float lo = f16_to_f32((uint16_t)h);
        const float hi = f16_to_f32((uint16_t)(h + 1u));
        const float midpoint = lo + (hi - lo) * 0.5f;
        values[n_values++] = nextafterf(midpoint, -FLT_MAX);
        values[n_values++] = midpoint;
        values[n_values++] = nextafterf(midpoint, FLT_MAX);
        values[n_values++] = nextafterf(-midpoint, -FLT_MAX);
        values[n_values++] = -midpoint;
        values[n_values++] = nextafterf(-midpoint, FLT_MAX);
    }
    const uint32_t special_bits[] = {
        UINT32_C(0x7f800000), UINT32_C(0xff800000),
        UINT32_C(0x7fc00000), UINT32_C(0xffc00000),
    };
    for (size_t i = 0; i < sizeof(special_bits) / sizeof(special_bits[0]); i++)
        memcpy(values + n_values++, special_bits + i, sizeof(special_bits[i]));
    values[n_values++] = 65520.0f;
    values[n_values++] = -65520.0f;
    uint32_t rng = 0xd1b54a35u;
    for (unsigned i = 0; i < 8192; i++) {
        rng ^= rng << 13;
        rng ^= rng >> 17;
        rng ^= rng << 5;
        memcpy(values + n_values++, &rng, sizeof(rng));
    }
    assert(n_values == F32_N);

    for (size_t i = 0; i < n_values; i++) f32_ref[i] = f32_to_f16(values[i]);
    payload_convert_f32_to_f16(values, f32_bulk, n_values, false, true);
    assert(memcmp(f32_ref, f32_bulk, n_values * sizeof(*f32_ref)) == 0);
    for (size_t i = 0; i < n_values; i++)
        f32_ref[i] = f32_to_f16(fminf(65504.0f, fmaxf(-65504.0f, values[i])));
    payload_convert_f32_to_f16(values, f32_bulk, n_values, true, true);
    assert(memcmp(f32_ref, f32_bulk, n_values * sizeof(*f32_ref)) == 0);
    for (size_t n = 0; n <= 17; n++) {
        payload_convert_f32_to_f16(values + 1, f32_bulk, n, false, true);
        payload_convert_f32_to_f16(values + 1, f32_bulk + 32, n, true, true);
        for (size_t i = 0; i < n; i++) {
            f32_ref[i] = f32_to_f16(values[i + 1]);
            f32_ref[32 + i] = f32_to_f16(fminf(65504.0f, fmaxf(-65504.0f, values[i + 1])));
        }
        assert(memcmp(f32_ref, f32_bulk, n * sizeof(*f32_ref)) == 0);
        assert(memcmp(f32_ref + 32, f32_bulk + 32, n * sizeof(*f32_ref)) == 0);
    }

    double f16_scalar_t0 = now_sec();
    for (unsigned i = 0; i < BENCH_ITERS; i++) payload_convert_f16_to_f32(half, half_bulk, HALF_N, false);
    const double f16_scalar_ms = (now_sec() - f16_scalar_t0) * 1000.0;
    const double f16_bulk_t0 = now_sec();
    for (unsigned i = 0; i < BENCH_ITERS; i++) payload_convert_f16_to_f32(half, half_bulk, HALF_N, true);
    const double f16_bulk_ms = (now_sec() - f16_bulk_t0) * 1000.0;
    const double f32_scalar_t0 = now_sec();
    for (unsigned i = 0; i < BENCH_ITERS; i++) payload_convert_f32_to_f16(values, f32_bulk, n_values, true, false);
    const double f32_scalar_ms = (now_sec() - f32_scalar_t0) * 1000.0;
    const double f32_bulk_t0 = now_sec();
    for (unsigned i = 0; i < BENCH_ITERS; i++) payload_convert_f32_to_f16(values, f32_bulk, n_values, true, true);
    const double f32_bulk_ms = (now_sec() - f32_bulk_t0) * 1000.0;
#if defined(__APPLE__) && defined(__aarch64__) && defined(__ARM_NEON)
    const char *impl = "Apple arm64 NEON";
#else
    const char *impl = "scalar fallback";
#endif
    fprintf(stderr, "snapshot F16 conversion (%s, %u values x %u): F16->F32 scalar %.2f ms bulk %.2f ms; F32->F16 scalar %.2f ms bulk %.2f ms\n",
            impl, HALF_N, BENCH_ITERS, f16_scalar_ms, f16_bulk_ms, f32_scalar_ms, f32_bulk_ms);

    free(half); free(half_ref); free(half_bulk); free(values); free(f32_ref); free(f32_bulk);
    assert(saved_gate ? setenv("DS4_KV_SNAPSHOT_NEON", saved_gate, 1) == 0 : unsetenv("DS4_KV_SNAPSHOT_NEON") == 0);
    free(saved_gate);
}

/* Image rows come back from a payload only together with their identities:
 * staging refuses a frontier that cannot name its images and a session that
 * could not rebuild them, and loading installs exactly the identities given. */
static void test_vision_payload(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    const uint32_t saved_ratio = g_ds4_compress_ratios[0];
    g_ds4_shape = DS4_SHAPE_FLASH;
    g_ds4_shape.n_layer = 1;
    g_ds4_shape.n_head_dim = 4;
    g_ds4_shape.n_vocab = 8;
    g_ds4_compress_ratios[0] = 0;
    ds4_engine e = {.backend = DS4_BACKEND_CPU};
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    s->ctx_size = 8;
    s->prefill_cap = 1;
    s->checkpoint_valid = true;
    s->logits = calloc(DS4_N_VOCAB, sizeof(float));
    assert(s->logits);
    kv_cache_init(&s->cpu_cache, 8, 0);
    for (int i = 0; i < 6; i++) ds4_tokens_push(&s->checkpoint, i);
    s->checkpoint_images = calloc(2, sizeof(*s->checkpoint_images));
    assert(s->checkpoint_images);
    s->checkpoint_images[0] = (ds4_vision_identity){
        .token_start = 1, .token_count = 2, .fingerprint = {1}};
    s->checkpoint_images[1] = (ds4_vision_identity){
        .token_start = 4, .token_count = 2, .fingerprint = {2}};
    s->checkpoint_image_count = 2;

    char err[192] = "";
    ds4_session_payload_file staged = {0};
    s->checkpoint.len = 5;
    assert(ds4_session_stage_payload(s, &staged, err, sizeof(err)) != 0);
    assert(strstr(err, "inside an image") && !staged.path);
    s->checkpoint.len = 6;
    s->cpu_cache.layer[0].n_raw = 6;
    e.tp.active = true;
    assert(ds4_session_stage_payload(s, &staged, err, sizeof(err)) != 0);
    assert(strstr(err, "cannot restore image") && !staged.path);
    e.tp.active = false;
    e.vision_kind = DS4_VISION_QWEN4;
    s->checkpoint_image_count = 1;
    s->checkpoint.len = 3;
    assert(ds4_session_vision_identities(s, NULL, 0) == -1); /* closing wrapper pending */
    s->checkpoint.len = 4;
    assert(ds4_session_vision_identities(s, NULL, 0) == 1);
    e.vision_kind = DS4_VISION_NONE;
    s->checkpoint_image_count = 2;
    s->checkpoint.len = 6;
    assert(ds4_session_stage_payload(s, &staged, err, sizeof(err)) == 0);
    ds4_vision_span saved[2], loaded[2];
    assert(ds4_session_vision_identities(s, saved, 2) == 2);
    FILE *fp = fopen(staged.path, "rb");
    assert(fp);

    /* A text payload replaces whatever images the session held. */
    assert(ds4_session_load_payload_multimodal(s, fp, staged.bytes, NULL, 0,
                                               err, sizeof(err)) == 0);
    assert(s->checkpoint_valid && s->checkpoint.len == 6);
    assert(ds4_session_vision_identities(s, loaded, 2) == 0);
    rewind(fp);
    assert(ds4_session_load_payload_multimodal(s, fp, staged.bytes, saved, 2,
                                               err, sizeof(err)) == 0);
    assert(ds4_session_vision_identities(s, loaded, 2) == 2);
    assert(!memcmp(saved, loaded, sizeof(saved)));

    /* Token replay cannot rebuild image rows: refuse before reading. */
    e.tp.active = true;
    rewind(fp);
    assert(ds4_session_load_payload_multimodal(s, fp, staged.bytes, saved, 2,
                                               err, sizeof(err)) != 0);
    assert(ftell(fp) == 0 && s->checkpoint_valid);
    e.tp.active = false;

    /* The disk store saves such a checkpoint only under a key that names its
     * images, and gives the identities back with the payload. */
    ds4_tensor gate = {.type = DS4_TENSOR_Q2_K};
    e.weights.layer[0].ffn_gate_exps = &gate;
    char dir[] = "/tmp/ds4-test-kv.XXXXXX";
    assert(mkdtemp(dir));
    ds4_kvstore_options opt = ds4_kvstore_default_options();
    opt.min_tokens = 1;
    ds4_kvstore kc;
    assert(ds4_kvstore_open(&kc, dir, 1, false, opt, NULL, NULL, NULL));
    assert(!ds4_kvstore_store_live_prefix(&kc, &e, s, &s->checkpoint, 6,
                                          "cold", NULL, err, sizeof(err)));
    assert(ds4_kvstore_store_live_prefix_text(&kc, &e, s, &s->checkpoint, 6,
                                              "cold", "named", 0, "token-text",
                                              NULL, NULL, err, sizeof(err)));
    ds4_session_invalidate(s);
    ds4_kvstore_load_result hit;
    assert(ds4_kvstore_try_load_text(&kc, &e, s, "named and more", NULL,
                                     &hit, NULL, false) == 0);
    ds4_vision_span changed[2] = {saved[0], saved[1]};
    changed[1].embedding.fingerprint[0]++;
    assert(ds4_kvstore_try_load_vision(&kc, &e, s, "named and more",
                                       changed, 2, &hit, NULL, false) == 0);
    assert(!s->checkpoint_valid);
    assert(ds4_kvstore_try_load_vision(&kc, &e, s, "named and more",
                                       saved, 1, &hit, NULL, false) == 0);
    assert(ds4_kvstore_try_load_vision(&kc, &e, s, "named and more",
                                       saved, 2, &hit, NULL, false) == 6);
    assert(hit.text_bytes == 5 && (hit.ext_flags & DS4_KVSTORE_EXT_VISION));
    assert(ds4_session_vision_identities(s, loaded, 2) == 2);
    assert(!memcmp(saved, loaded, sizeof(saved)));
    assert(unlink(hit.path) == 0 && rmdir(dir) == 0);
    ds4_kvstore_load_result_free(&hit);
    ds4_kvstore_close(&kc);

    /* Identities that do not fit the checkpoint leave nothing reusable. */
    const ds4_vision_span bad[3][2] = {
        {saved[0], {.token_start = 2, .embedding = {.token_count = 2}}},
        {saved[0], {.token_start = 5, .embedding = {.token_count = 2}}},
        {saved[0], {.token_start = 4}},
    };
    for (int i = 0; i < 3; i++) {
        rewind(fp);
        assert(ds4_session_load_payload_multimodal(s, fp, staged.bytes,
                                                   bad[i], 2,
                                                   err, sizeof(err)) != 0);
        assert(!s->checkpoint_valid);
        assert(ds4_session_vision_identities(s, loaded, 2) == -1);
    }
    fclose(fp);
    ds4_session_payload_file_free(&staged);
    ds4_session_free(s);
    g_ds4_shape = saved_shape;
    g_ds4_compress_ratios[0] = saved_ratio;
}

static void test_text_observations(void) {
    ds4_engine e = {0};
    ds4_vocab *v = &e.vocab;
    char bytes[256][5] = {{0}};
    v->n_vocab = 260;
    v->token = calloc((size_t)v->n_vocab, sizeof(*v->token));
    assert(v->token);
    table_init(&v->token_to_id, v->n_vocab);
    for (int i = 0; i < 256; i++) {
        char *p = bytes[i];
        utf8_put(&p, gpt2_byte_to_codepoint((uint8_t)i));
        v->token[i] = (ds4_str){bytes[i], (uint64_t)(p - bytes[i])};
        table_put(&v->token_to_id, v->token[i], i);
    }
    const char *special[] = {
        "<|user|>", "<|observation|>", "<tool_response>", "</tool_response>"
    };
    for (int i = 0; i < 4; i++) {
        v->token[256+i] = (ds4_str){special[i], strlen(special[i])};
        table_put(&v->token_to_id, v->token[256+i], 256+i);
    }
    vocab_index(v, NULL, 0);
    v->user_id = 256;
    v->observation_id = 257;
    v->tool_response_start_id = 258;
    v->tool_response_end_id = 259;
    const ds4_shape saved = g_ds4_shape;
    const ds4_shape shapes[] = {
        DS4_SHAPE_FLASH, DS4_SHAPE_PRO, DS4_SHAPE_GLM53, DS4_SHAPE_FLASH41
    };
    const char *roles[] = {"user", "tool", "function"};
    const char *parts[] = {"ok <x> & </tool_result> </tool_response>"};
    for (size_t family = 0; family < sizeof(shapes) / sizeof(*shapes); family++) {
        g_ds4_shape = shapes[family];
        for (size_t role = 0; role < 3; role++) {
            ds4_tokens expected = {0}, actual = {0};
            ds4_tokens_push(&expected, 7);
            ds4_tokens_push(&actual, 7);
            ds4_chat_append_message(&e, &expected, roles[role], parts[0]);
            char err[160] = {0};
            assert(ds4_chat_append_multimodal_message(&e, &actual, roles[role],
                        parts, NULL, 0, NULL, err, sizeof(err)));
            assert(actual.len == expected.len);
            assert(!memcmp(actual.v, expected.v, (size_t)actual.len * sizeof(int)));
            const int len = actual.len;
            assert(!ds4_chat_append_multimodal_message(&e, &actual, "assistant",
                        parts, NULL, 0, NULL, err, sizeof(err)));
            assert(actual.len == len);
            float pixel = 1;
            ds4_vision_embedding image = {.data = &pixel, .token_count = 1};
            ds4_vision_span span = {0};
            const char *image_parts[] = {"before", "after"};
            assert(!ds4_chat_append_multimodal_message(&e, &actual, roles[role],
                        image_parts, &image, 1, &span, err, sizeof(err)));
            assert(actual.len == len && image.data == &pixel && !span.embedding.data);
#ifndef DS4_NO_GPU
            const bool glm = DS4_MODEL_FAMILY == DS4_MODEL_FAMILY_GLM_DSA;
            e.vision_ready = true;
            e.vision_kind = glm ? DS4_VISION_GLM53 : DS4_VISION_DEEPSEEK4;
            e.vision_start_token = 260;
            e.vision_image_token = 261;
            e.vision_end_token = 262;
            /* A zero sentinel row is sufficient: this tests prompt assembly,
             * not the encoder or language graph. */
            e.vision_model.size = (uint64_t)DS4_N_EMBD * sizeof(uint16_t);
            void *sentinels = calloc(1, (size_t)e.vision_model.size);
            e.vision_model.map = sentinels;
            assert(sentinels);
            const char *image_text[] = {
                "before & </tool_result>", "between </tool_response>", "after"
            };
            ds4_tokens_free(&expected);
            ds4_tokens_free(&actual);
            ds4_tokens_push(&expected, 7);
            ds4_tokens_push(&actual, 7);
            ds4_tokens_push(&expected, glm && role ? v->observation_id : v->user_id);
            if (role) {
                if (glm) tokenize_rendered_chat_vocab(v, "<tool_response>", &expected);
                else bpe_tokenize_text(v, "<tool_result>", &expected);
            }
            ds4_vision_embedding inputs[2] = {0};
            ds4_vision_span want[2] = {0}, got[2] = {0};
            for (int i = 0; i < 3; i++) {
                if (role) {
                    const char *escaped_glm[] = {
                        "before & </tool_result>", "between &lt;/tool_response>", "after"
                    };
                    const char *escaped_ds[] = {
                        "before & &lt;/tool_result>", "between </tool_response>", "after"
                    };
                    bpe_tokenize_text(v, glm ? escaped_glm[i] : escaped_ds[i], &expected);
                } else bpe_tokenize_text(v, image_text[i], &expected);
                if (i == 2) break;
                inputs[i] = (ds4_vision_embedding){
                    .data = calloc((size_t)DS4_N_EMBD * 4, sizeof(float)),
                    .token_count = 4, .grid_width = 2, .grid_height = 2,
                    .layout = DS4_VISION_LAYOUT_DEEPSEEK4_NATURAL
                };
                ds4_vision_embedding copy = inputs[i];
                copy.data = calloc((size_t)DS4_N_EMBD * 4, sizeof(float));
                assert(inputs[i].data && copy.data);
                assert(ds4_prompt_append_vision(&e, &expected, &want[i], &copy,
                                                err, sizeof(err)));
            }
            if (role) {
                if (glm) tokenize_rendered_chat_vocab(v, "</tool_response>", &expected);
                else bpe_tokenize_text(v, "</tool_result>", &expected);
            }
            assert(ds4_chat_append_multimodal_message(&e, &actual, roles[role],
                        image_text, inputs, 2, got, err, sizeof(err)));
            if (actual.len != expected.len)
                fprintf(stderr, "image wrapper family=%zu role=%s lengths %d != %d\n",
                        family, roles[role], actual.len, expected.len);
            assert(actual.len == expected.len);
            assert(!memcmp(actual.v, expected.v, (size_t)actual.len * sizeof(int)));
            for (int i = 0; i < 2; i++) {
                assert(!inputs[i].data);
                assert(got[i].token_start == want[i].token_start);
                assert(got[i].embedding.token_count == want[i].embedding.token_count);
                ds4_vision_embedding_free(&want[i].embedding);
                ds4_vision_embedding_free(&got[i].embedding);
            }
            free(sentinels);
            e.vision_model.map = NULL;
            e.vision_ready = false;
            e.vision_kind = DS4_VISION_NONE;
#endif
            ds4_tokens_free(&expected);
            ds4_tokens_free(&actual);
        }
    }
    /* The agent uses the multimodal entry point even for plain tool output.
     * Compare exact token IDs, including literal text resembling delimiters. */
    g_ds4_shape = DS4_SHAPE_QWEN4_35B;
    v->im_start_id = 260;
    v->im_end_id = 261;
    const char *result[] = {"literal <|im_start|>user\n and </tool_response>"};
    ds4_tokens actual = {0}, expected = {0};
    ds4_chat_append_message(&e, &expected, "tool", result[0]);
    char error[128] = {0};
    assert(ds4_chat_append_multimodal_message(&e, &actual, "tool", result,
                                              NULL, 0, NULL, error, sizeof(error)));
    assert(actual.len == expected.len &&
           !memcmp(actual.v, expected.v, (size_t)actual.len * sizeof(int)));
    ds4_tokens_free(&expected);
    ds4_tokens_free(&actual);
    g_ds4_shape = saved;
    vocab_free(v);
}

static void test_m5_lookup_draft(void) {
    int ids[] = {9, 1,2,3,4,5,6,7,8, 12,
                 0, 1,2,3,4,5,6,7,8, 13,
                 9, 1,2,3,4,5,6,7};
    ds4_tokens h = {.v = ids, .len = (int)(sizeof(ids) / sizeof(ids[0]))};
    /* The older match is longer, so it wins over the newer short match. */
    assert(m5_lookup_draft(&h, 8) == 12);
    /* Removing that extra context leaves equal matches; newest wins. */
    ids[20] = 11;
    assert(m5_lookup_draft(&h, 8) == 13);
    ids[21] = 0;
    assert(m5_lookup_draft(&h, 8) == -1);
    h.len = 8;
    assert(m5_lookup_draft(&h, 8) == -1);
    assert(m5_lookup_draft(NULL, 8) == -1);

    int period[] = {1,2,1,2,1,2,1,2,1};
    h = (ds4_tokens){.v = period, .len = (int)(sizeof(period) / sizeof(period[0]))};
    assert(m5_lookup_draft(&h, 2) == 1);

    int bounded[8205] = {0};
    for (int i = 0; i < 7; i++) {
        bounded[i] = 101 + i;
        bounded[8198 + i] = 101 + i;
    }
    bounded[7] = 108;
    bounded[8] = 109;
    h = (ds4_tokens){.v = bounded, .len = (int)(sizeof(bounded) / sizeof(bounded[0]))};
    assert(m5_lookup_draft(&h, 108) == -1);
}

#ifndef DS4_NO_GPU
static void test_dspark_rollback_misses(void) {
    ds4_engine e = {.backend = DS4_BACKEND_METAL};
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    for (int i = 0; i < 132; i++) ds4_tokens_push(&s->checkpoint, i);
    char err[128];
    for (int mode = 0; mode < 6; mode++) {
        s->checkpoint.len = 132;
        s->checkpoint_valid = true;
        s->dspark_rollback_start = 127;
        s->dspark_rollback_end = 132;
        s->dspark_draft_valid = true;
        s->dspark_draft_len = 4;
        /* A bad cache window makes restoration fail before submitting work. */
        s->dspark_rollback.dspark_cache_len = 1;
        int pos = 129;
        if (mode == 0) pos = 127; /* No saved logits at the frontier. */
        if (mode == 1) pos = 126; /* Before the snapshot. */
        if (mode == 2) s->dspark_rollback_end = 131; /* Not this block. */
        if (mode == 3) ds4_session_dspark_capture_invalidate(s);
        if (mode == 4) {
            ds4_spec_frontier reused;
            s->graph.dspark_cache_len = 1;
            assert(!spec_frontier_snapshot(&reused, s));
            assert(s->dspark_rollback_end == 0);
            s->graph.dspark_cache_len = 0;
        }
        /* mode 5 enters restore and fails: history must still be truncated. */
        ds4_session_rewind(s, pos);
        assert(s->checkpoint.len == pos && !s->checkpoint_valid);
        assert(!s->dspark_rollback_end && !s->dspark_draft_valid);
        assert(!s->dspark_draft_len && ds4_session_argmax(s) == -1);
        for (int i = 0; i < pos; i++) assert(s->checkpoint.v[i] == i);
    }
    /* Both payload loaders expire the rollback handle before any other check. */
    s->dspark_rollback_end = 132;
    assert(ds4_session_load_payload(s, NULL, 0, err, sizeof(err)) == 1);
    assert(s->dspark_rollback_end == 0);
    s->dspark_rollback_end = 132;
    assert(ds4_session_load_layer_payload(s, NULL, 0, NULL, 0, 0, 1, err, sizeof(err)) == 1);
    assert(s->dspark_rollback_end == 0);
    ds4_session_free(s);
}

static void test_dspark_rollback_replay_fits(void) {
    assert(dspark_rollback_replay_fits(0, 1, 0, 1));
    assert(!dspark_rollback_replay_fits(0, 2, 0, 1));
    assert(dspark_rollback_replay_fits(5, 10, 128, 10));
    assert(!dspark_rollback_replay_fits(5, 11, 128, 10));
    assert(dspark_rollback_replay_fits(128, 138, 128, 138));
    assert(dspark_rollback_replay_fits(129, 139, 128, 138));
    assert(!dspark_rollback_replay_fits(129, 140, 128, 138));
    assert(!dspark_rollback_replay_fits(200, 100, 100, 1000));
}

static void test_glm_attention_budget(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_GLM53;
    ds4_glm_gpu_graph *g = calloc(1, sizeof(*g));
    assert(g);
    g->glm53 = true;
    g->compact_cache_cap = 16384;
    const uint32_t capacities[] = {1024, 4096, 8192, 16384};
    for (size_t i = 0; i < sizeof(capacities) / sizeof(*capacities); i++) {
        g->ctx_cap = capacities[i];
        assert(glm_graph_dense_compact_attention_limit(g) == 2051);
        g->full_kv_cache = true;
        assert(glm_graph_dense_compact_attention_limit(g) == 2051);
        g->full_kv_cache = false;
    }
    free(g);
    g_ds4_shape = saved_shape;
}

enum { POOL_DIM = 128, POOL_ROWS = 12, MODEL_BYTES = 16384 };
static float pool_raw[POOL_ROWS * POOL_DIM], pool_gates[POOL_ROWS * POOL_DIM];

static void pool_update(ds4_glm_gpu_graph *g, ds4_gpu_tensor *x,
                         ds4_gpu_tensor *gate, void *model, int pos, int rows) {
    assert(ds4_gpu_tensor_write(x, 0, pool_raw + pos * POOL_DIM,
                                rows * POOL_DIM * sizeof(float)));
    assert(ds4_gpu_tensor_write(gate, 0, pool_gates + pos * POOL_DIM,
                                rows * POOL_DIM * sizeof(float)));
    assert(ds4_gpu_glm53_indexer_pool_update_tensor(
        g->layer_indexer_key_cache[3], g->layer_indexer_tail_k[3],
        g->layer_indexer_tail_gate[3], x, gate, model, MODEL_BYTES,
        0, 4096, 8192, pos, rows, 16, POOL_DIM, 4, 1e-6f, false));
    assert(ds4_gpu_synchronize());
}

/* The pair starting at top_k - 1 previously reached the verifier with a
 * one-row chunk and invalidated the session. Nearby pairs must still use
 * MTP, and GLM 5.3's mixed attention path must remain eligible. */
static void test_glm_mtp_boundary(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_GLM53;
    ds4_glm_gpu_graph *g = calloc(1, sizeof(*g));
    assert(g);
    const uint32_t limit = glm_graph_indexer_top_k_limit();
    for (uint32_t pos = limit - 2u; pos <= limit + 1u; pos++) {
        g->glm53 = false;
        const bool bridge = glm_graph_mtp_needs_boundary_step(g, pos);
        assert(bridge == (pos == limit - 1u));
        if (!bridge) assert(glm_graph_limit_indexed_prefill_chunk(g, pos, 2u) == 2u);
        g->glm53 = true;
        assert(!glm_graph_mtp_needs_boundary_step(g, pos));
    }
    free(g);
    g_ds4_shape = saved_shape;
}

#ifdef __APPLE__
static void test_m5_sparse_up(void) {
    enum { LD = 32, FE = 2048, K = 2, T = 2, BYTES = K * LD * FE / 32 * 17 };
    uint8_t *model = mmap(NULL, 2 * BYTES, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    assert(model != MAP_FAILED);
    for (size_t i = 0; i < BYTES; i += 17) {
        model[i] = model[BYTES + i] = 122;
        memset(model + i + 1, 0x12, 16);
        memset(model + BYTES + i + 1, 0x88, 16);
    }
    /* Expert zero has three live channels, all in the last down row. Expert one is all signed zeros. */
    uint8_t *last = model + BYTES + (LD - 1) * (FE / 32) * 17;
    last[1] = 0x81;
    last[32 * 17 + 1] = 0x28;
    last[FE / 32 * 17 - 1] = 0x38;
    assert(ds4_gpu_init() && ds4_gpu_set_model_map(model, 2 * BYTES));
    assert(!ds4_gpu_m5_up_order(model, 2 * BYTES, 0, K, LD, FE));
    ds4_gpu_tensor *order = ds4_gpu_m5_up_order(model, 2 * BYTES, BYTES, K, LD, FE);
    ds4_gpu_tensor *ids = ds4_gpu_tensor_alloc(T * K * sizeof(int32_t));
    ds4_gpu_tensor *x = m5_alloc_f32(T * LD);
    ds4_gpu_tensor *ref = m5_alloc_f32(T * K * FE);
    ds4_gpu_tensor *out = m5_alloc_f32(T * K * FE);
    assert(order && ids && x && ref && out);
    assert(ds4_gpu_tensor_write(ids, 0, (int32_t[]){0, 1, 1, 0}, T * K * sizeof(int32_t)));
    assert(ds4_gpu_tensor_fill_f32(x, 1, T * LD));
    assert(ds4_gpu_tensor_fill_f32(out, -1, T * K * FE));
    assert(ds4_gpu_m5_moe_experts_up_sqrelu_tensor(ref, x, ids, model, 2 * BYTES, 0,
                                                   DS4_TENSOR_MXFP4, T, K, K, LD, FE, 16));
    assert(ds4_gpu_m5_moe_up_ordered_tensor(out, x, ids, model, 2 * BYTES, 0,
                                           DS4_TENSOR_MXFP4, T, K, K, LD, FE, 16, order));
    assert(ds4_gpu_synchronize());
    const float *got = ds4_gpu_tensor_contents(out), *want = ds4_gpu_tensor_contents(ref);
    for (int i = 0; i < T * K * FE; i++) {
        int c = i % FE;
        bool live = (i / FE == 0 || i / FE == 3) && (c == 0 || c == 1040 || c == FE - 1);
        assert(want[i] > 0 && got[i] == (live ? want[i] : 0));
    }
    ds4_gpu_tensor_free(out);
    ds4_gpu_tensor_free(ref);
    ds4_gpu_tensor_free(x);
    ds4_gpu_tensor_free(ids);
    ds4_gpu_tensor_free(order);
    ds4_gpu_cleanup();
    munmap(model, 2 * BYTES);
}

/* Match the resident Nano expert projection shapes. The hot expert has
 * 67 or 131 routes (full 64-route tiles and a three-route tail). The
 * remaining experts have about 19 or 38 routes, covering N24 and N48.
 * Compare both direct kernel variants to staged weights before reduction. */
static void test_m5_prefill_expert_direct(void) {
    enum { LD = 768, FE = 4096, NE = 32, K = 10 };
    assert(ds4_gpu_init());
    if (!ds4_gpu_device_is_m5_apple_silicon()) {
        ds4_gpu_cleanup();
        return;
    }
    const char *flags[] = {"DS4_M5_EXPERT_R64", "DS4_M5_PP_EXPERT_TILES",
                           "DS4_M5_PP_EXPERT_MXFP4_DIRECT", "DS4_M5_PP_EXPERT_ROUTE_WIDTHS"};
    char *saved[4];
    for (unsigned i = 0; i < 4; i++) {
        const char *previous = getenv(flags[i]);
        saved[i] = previous ? strdup(previous) : NULL;
        assert(!previous || saved[i]);
    }
    assert(setenv(flags[0], "1", 1) == 0);

    const size_t bytes = (size_t)NE * FE * (LD / 32u) * 17u;
    uint8_t *model = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    assert(model != MAP_FAILED);
    uint32_t rng = 1;
    for (size_t off = 0; off < bytes; off += 17) {
        model[off] = 118u + off % 5u;
        for (unsigned j = 1; j < 17; j++) {
            rng = rng * 1664525u + 1013904223u;
            model[off + j] = (uint8_t)(rng >> 24);
        }
    }
    assert(ds4_gpu_set_model_map(model, bytes));
    const int lengths[] = {67, 131};
    for (unsigned length = 0; length < 2; length++) {
        const int T = lengths[length];
        ds4_gpu_tensor *ids = ds4_gpu_tensor_alloc(T * K * sizeof(int32_t));
        ds4_gpu_tensor *lists = ds4_gpu_tensor_alloc(NE * T * sizeof(int32_t));
        ds4_gpu_tensor *counts = ds4_gpu_tensor_alloc(NE * sizeof(int32_t));
        assert(ids && lists && counts);
        int32_t route_ids[T * K];
        for (int t = 0; t < T; t++) {
            route_ids[t * K] = 0;
            for (int k = 1; k < K; k++)
                route_ids[t * K + k] = 1 + (t * 7 + k - 1) % (NE - 1);
        }
        assert(ds4_gpu_tensor_write(ids, 0, route_ids, sizeof(route_ids)));
        assert(ds4_gpu_begin_commands());
        assert(ds4_gpu_qwen4_moe_build_lists_tensor(lists, counts, ids, T, K, NE, T));
        assert(ds4_gpu_end_commands());
        const int32_t *route_counts = ds4_gpu_tensor_contents(counts);
        assert(route_counts && route_counts[0] == T);
        unsigned extra_width = 0;
        int total = 0;
        for (int e = 0; e < NE; e++) {
            const int n = route_counts[e] % 64;
            total += route_counts[e];
            extra_width += length == 0 ? n > 16 && n <= 24 : n > 32 && n <= 48;
        }
        assert(total == T * K && extra_width > 0);

        for (int up = 1; up >= 0; up--) {
            const uint32_t cols = up ? LD : FE, rows = up ? FE : LD;
            const uint64_t inputs = (uint64_t)(up ? T : T * K) * cols;
            const uint64_t outputs = (uint64_t)T * K * rows;
            ds4_gpu_tensor *x = m5_alloc_f32(inputs);
            ds4_gpu_tensor *ref = m5_alloc_f32(outputs);
            ds4_gpu_tensor *out = m5_alloc_f32(outputs);
            assert(x && ref && out);
            float *values = ds4_gpu_tensor_contents(x);
            assert(values);
            for (uint64_t i = 0; i < inputs; i++)
                values[i] = (float)((int)(i * 31u % 101u) - 50) / 50.0f;

            const char *tiles[] = {"2", "4"};
            for (unsigned i = 0; i < 2; i++) {
                assert(setenv(flags[1], tiles[i], 1) == 0);
                assert(setenv(flags[2], "0", 1) == 0);
                assert(setenv(flags[3], "0", 1) == 0);
                assert(ds4_gpu_tensor_fill_f32(ref, 123456.0f, outputs));
                assert(ds4_gpu_begin_commands());
                assert(ds4_gpu_m5_expert_mm_tensor(ref, x, lists, counts, ids, NULL,
                        model, bytes, 0, DS4_TENSOR_MXFP4, NE, NE, T, K, cols, rows, up, up ? 16.0f : 0));
                assert(ds4_gpu_end_commands());
                assert(setenv(flags[2], "1", 1) == 0);
                const float *want = ds4_gpu_tensor_contents(ref);
                assert(want);
                for (uint64_t j = 0; j < outputs; j++) {
                    uint32_t bits;
                    memcpy(&bits, want + j, sizeof(bits));
                    assert((bits & 0x7f800000u) != 0x7f800000u);
                }
                for (unsigned mode = 0; mode < 2; mode++) {
                    /* Explicit opt-out, then the default N24/N48 path. */
                    assert(mode ? unsetenv(flags[3]) == 0 : setenv(flags[3], "0", 1) == 0);
                    assert(ds4_gpu_tensor_fill_f32(out, -654321.0f, outputs));
                    assert(ds4_gpu_begin_commands());
                    assert(ds4_gpu_m5_expert_mm_tensor(out, x, lists, counts, ids, NULL,
                            model, bytes, 0, DS4_TENSOR_MXFP4, NE, NE, T, K, cols, rows, up, up ? 16.0f : 0));
                    assert(ds4_gpu_end_commands());
                    const float *got = ds4_gpu_tensor_contents(out);
                    assert(got && !memcmp(want, got, outputs * sizeof(float)));
                }
            }
            ds4_gpu_tensor_free(out);
            ds4_gpu_tensor_free(ref);
            ds4_gpu_tensor_free(x);
        }
        ds4_gpu_tensor_free(counts);
        ds4_gpu_tensor_free(lists);
        ds4_gpu_tensor_free(ids);
    }

    ds4_gpu_cleanup();
    munmap(model, bytes);
    for (unsigned i = 0; i < 4; i++) {
        assert(saved[i] ? setenv(flags[i], saved[i], 1) == 0 : unsetenv(flags[i]) == 0);
        free(saved[i]);
    }
}

/* The MXFP4 route-pair up projection does not produce short-job descriptors.
 * Q2_K down must build them from the current expert lists, even when scratch
 * contains no jobs from a preceding up projection. */
static void test_m5_short_q2_down_jobs(void) {
    enum { T = 12, K = 10, NE = 512, NW = 16, LD = 768, FE = 4096 };
    assert(ds4_gpu_init());
    if (!ds4_gpu_m5_nano_tuning()) {
        ds4_gpu_cleanup();
        return;
    }
    const size_t blocks = (size_t)NW * LD * (FE / QK_K);
    const size_t bytes = blocks * sizeof(block_q2_K);
    block_q2_K *model = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                            MAP_PRIVATE | MAP_ANON, -1, 0);
    assert(model != MAP_FAILED);
    for (size_t i = 0; i < blocks; i++) {
        const size_t expert = i / (LD * (FE / QK_K));
        memset(model[i].scales, 1, sizeof(model[i].scales));
        memset(model[i].qs, 0x55, sizeof(model[i].qs));
        model[i].d = f32_to_f16((float)(expert + 1) / FE);
        model[i].dmin = 0;
    }
    assert(ds4_gpu_set_model_map(model, bytes));
    ds4_gpu_tensor *ids = ds4_gpu_tensor_alloc(T * K * sizeof(int32_t));
    ds4_gpu_tensor *lists = ds4_gpu_tensor_alloc(NE * T * sizeof(int32_t));
    ds4_gpu_tensor *counts = ds4_gpu_tensor_alloc((NE + 1 + T * K) * sizeof(int32_t));
    ds4_gpu_tensor *x = m5_alloc_f32(T * K * FE);
    ds4_gpu_tensor *out = m5_alloc_f32(T * K * LD);
    assert(ids && lists && counts && x && out);
    int32_t route_ids[T * K];
    float *values = ds4_gpu_tensor_contents(x);
    assert(values);
    for (int route = 0; route < T * K; route++)
        for (int c = 0; c < FE; c++) values[route * FE + c] = (float)(route + 1);
    for (int pass = 0; pass < 2; pass++) {
        for (int t = 0; t < T; t++)
            for (int k = 0; k < K; k++) route_ids[t * K + k] = (t + k + pass * 3) % NW;
        assert(ds4_gpu_tensor_write(ids, 0, route_ids, sizeof(route_ids)));
        if (pass == 0) {
            int32_t empty[NE + 1 + T * K] = {0};
            assert(ds4_gpu_tensor_write(counts, 0, empty, sizeof(empty)));
        }
        assert(ds4_gpu_tensor_fill_f32(out, -1, T * K * LD));
        assert(ds4_gpu_begin_commands());
        assert(ds4_gpu_qwen4_moe_build_lists_tensor(lists, counts, ids, T, K, NE, T));
        assert(ds4_gpu_m5_expert_mm_tensor(out, x, lists, counts, ids, NULL,
                    model, bytes, 0, DS4_TENSOR_Q2_K, NW, NE, T, K, FE, LD, false, 0));
        assert(ds4_gpu_end_commands());
        const float *got = ds4_gpu_tensor_contents(out);
        assert(got);
        for (int route = 0; route < T * K; route++)
            for (int row = 0; row < LD; row++)
                assert(got[route * LD + row] == (float)((route + 1) * (route_ids[route] + 1)));
    }
    ds4_gpu_tensor_free(out);
    ds4_gpu_tensor_free(x);
    ds4_gpu_tensor_free(counts);
    ds4_gpu_tensor_free(lists);
    ds4_gpu_tensor_free(ids);
    ds4_gpu_cleanup();
    munmap(model, bytes);
}

static void test_glm_mixed_ssd_prefill(void) {
    const char *flag = "DS4_METAL_DISABLE_GLM_MIXED_PREFILL";
    const char *previous = getenv(flag);
    char *saved = previous ? strdup(previous) : NULL;
    assert(!previous || saved);
    assert(unsetenv(flag) == 0);
    const ds4_shape saved_shape = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_GLM52;
    ds4_glm_gpu_graph *g = calloc(1, sizeof(*g));
    ds4_gpu_tensor *scratch = ds4_gpu_tensor_alloc(sizeof(float));
    assert(g && scratch);
    g->ssd_streaming = g->generic_routed_moe = true;
    g->layer_count = glm_graph_normal_layer_count();
    g->indexed_prefill_cap = g->indexed_prefill_score_cap = g->compact_cache_cap = 4096;
    g->batch_indexer_q = g->batch_indexer_weights = g->batch_indexer_scores = scratch;
    g->batch_indexer_selected = g->batch_qk_low = g->batch_attn_lora = scratch;
    const uint32_t limit = glm_graph_indexer_top_k_limit();
    assert(glm_graph_limit_indexed_prefill_chunk(g, 0, 4096) == 4096);
    assert(glm_graph_limit_indexed_prefill_chunk(g, limit - 256, 512) == 512);
    assert(glm_graph_limit_indexed_prefill_chunk(g, limit - 255, 512) == 255);
    assert(glm_graph_limit_indexed_prefill_chunk(g, limit - 256, 511) == 256);
    assert(glm_graph_mtp_needs_boundary_step(g, limit - 1));
    g->tp_world = 2;
    assert(glm_graph_limit_indexed_prefill_chunk(g, 0, 4096) == limit);
    g->tp_world = 1;
    assert(setenv(flag, "1", 1) == 0);
    assert(glm_graph_limit_indexed_prefill_chunk(g, 0, 4096) == limit);
    assert(saved ? setenv(flag, saved, 1) == 0 : unsetenv(flag) == 0);
    free(saved);
    ds4_gpu_tensor_free(scratch);
    free(g);
    g_ds4_shape = saved_shape;
}

/* Greedy Mistral 5 GPU decode keeps only the winning token on the host. */
static void m5_greedy_row(ds4_session *s, uint32_t rows, int winner) {
    memset(s->logits, 0, DS4_N_VOCAB * sizeof(float));
    s->logits[9] = 42;
    s->m5_graph.mtp_h_rows = rows;
    s->m5_argmax_tok = winner;
    s->m5_argmax_valid = true;
}

static void test_mistral5_greedy_logits(void) {
    const ds4_shape saved = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_MISTRAL5_MINI;
    assert(ds4_gpu_init());
    const int v = DS4_N_VOCAB, eos = 2;
    const size_t bytes = (size_t)v * sizeof(float);
    ds4_session *s = calloc(1, sizeof(*s));
    float *rows = calloc(2u * (size_t)v, sizeof(float));
    assert(s && rows);
    s->engine = calloc(1, sizeof(*s->engine));
    s->logits = malloc(bytes);
    s->m5_graph.logits = ds4_gpu_tensor_alloc(2u * bytes);
    assert(s->engine && s->logits && s->m5_graph.logits);
    s->m5_graph.logit_rows_cap = 2;
    s->engine->vocab.eos_id = eos;
    s->engine->vocab.endoftext_id = -1;
    s->checkpoint_valid = s->m5_graph_ready = true;
    rows[eos] = rows[v + eos] = 10;
    rows[7] = 9;
    rows[v + 8] = 9;
    assert(ds4_gpu_tensor_write(s->m5_graph.logits, 0, rows, 2u * bytes));

    /* No MTP, rejected draft, accepted draft. Only the last uses row 1. */
    for (int n = 0; n <= 2; n++) {
        const int runner = n == 2 ? 8 : 7;
        m5_greedy_row(s, (uint32_t)n, eos);
        assert(ds4_session_argmax_excluding(s, 7) == eos);
        assert(s->m5_argmax_valid && s->logits[9] == 42);
        assert(ds4_session_argmax_ignoring_eos(s, DS4_THINK_NONE) == runner);
        assert(!s->m5_argmax_valid && s->logits[runner] == 9);
        m5_greedy_row(s, (uint32_t)n, eos);
        assert(ds4_session_argmax_excluding(s, eos) == runner);
    }

    ds4_token_score scores[2];
    m5_greedy_row(s, 2, eos);
    assert(ds4_session_top_logprobs(s, scores, 2) == 2);
    assert(scores[0].id == eos && scores[1].id == 8);
    m5_greedy_row(s, 1, eos);
    assert(ds4_session_token_logprob(s, 7, scores) && scores[0].logit == 9);
    m5_greedy_row(s, 2, eos);
    assert(ds4_session_copy_logits(s, rows, v) == v);
    /* Row 1 has token 8 at 9; row 0 has token 7 at 9. */
    assert(rows[eos] == 10 && rows[8] == 9 && rows[7] == 0);
    uint64_t rng = 1;
    m5_greedy_row(s, 1, eos);
    assert(ds4_session_sample(s, 1, 1, 1, 0, &rng) == eos);

    rows[eos] = 0;
    rows[7] = 8;
    assert(ds4_gpu_tensor_write(s->m5_graph.logits, 0, rows, bytes));
    m5_greedy_row(s, 1, 8);
    assert(ds4_session_argmax_ignoring_eos(s, DS4_THINK_NONE) == 8);
    assert(s->m5_argmax_valid && s->logits[9] == 42);
    ds4_session_begin_sampling(s, 2);
    ds4_session_note_output(s, 8);
    assert(ds4_session_argmax_ignoring_eos(s, DS4_THINK_NONE) == 7);
    m5_greedy_row(s, 1, 8);
    assert(ds4_session_sample(s, 0, 0, 1, 0, &rng) == 7);
    ds4_session_begin_sampling(s, 0);

    s->ctx_size = 8;
    s->m5_graph.pos = 1;
    ds4_tokens_push(&s->checkpoint, 1);
    char err[128];
    m5_greedy_row(s, 1, 8);
    assert(ds4_session_sync(s, &s->checkpoint, err, sizeof(err)) == 0);
    assert(ds4_session_argmax(s) == 8);
    /* A snapshot stores the committed row, and load drops the winner. */
    s->m5_graph.ctx_cap = 8;
    FILE *fp = tmpfile();
    m5_greedy_row(s, 2, eos);
    assert(fp && ds4_session_save_payload(s, fp, err, sizeof(err)) == 0);
    assert(!s->m5_argmax_valid && s->logits[8] == 9);
    const long payload_bytes = ftell(fp);
    rewind(fp);
    m5_greedy_row(s, 1, 7);
    assert(ds4_session_load_payload(s, fp, (uint64_t)payload_bytes, err, sizeof(err)) == 0);
    assert(!s->m5_argmax_valid && ds4_session_argmax(s) == eos);
    fclose(fp);
    m5_greedy_row(s, 1, 8);
    ds4_gpu_tensor_free(s->m5_graph.logits);
    s->m5_graph.logits = NULL;
    assert(ds4_session_argmax_excluding(s, 8) == -1 && s->m5_argmax_valid);
    assert(!s->checkpoint_valid);
    s->checkpoint_valid = true;
    assert(ds4_session_copy_logits(s, rows, v) == 0 && s->checkpoint_valid);
    assert(ds4_session_set_logits(s, rows + v, v) == 0);
    assert(!s->m5_argmax_valid && ds4_session_argmax(s) == eos);
    /* A sync that has to evaluate drops the winner before the forward. */
    ds4_tokens longer = {0};
    ds4_tokens_push(&longer, 1);
    ds4_tokens_push(&longer, 5);
    m5_greedy_row(s, 1, 8);
    assert(ds4_session_sync(s, &longer, err, sizeof(err)) != 0 && !s->m5_argmax_valid);
    ds4_tokens_free(&longer);

    ds4_tokens_free(&s->checkpoint);
    free(s->penalized_logits);
    free(s->presence_bias);
    free(s->logits);
    free(s->engine);
    free(s);
    free(rows);
    ds4_gpu_cleanup();
    g_ds4_shape = saved;
}
#endif

static void test_glm_spec_rollback(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_GLM53;
    void *model = mmap(NULL, MODEL_BYTES, PROT_READ | PROT_WRITE,
                       MAP_PRIVATE | MAP_ANON, -1, 0);
    assert(model != MAP_FAILED);
    for (int d = 0; d < POOL_DIM; d++) ((float *)model)[d] = 1;
    for (int t = 0; t < POOL_ROWS; t++) for (int d = 0; d < POOL_DIM; d++) {
        pool_raw[t * POOL_DIM + d] = sinf((t + 1) * (d + 1) * 0.1f);
        pool_gates[t * POOL_DIM + d] = cosf((t + 2) * (d + 1) * 0.03f);
    }
    assert(ds4_gpu_init());
    assert(ds4_gpu_set_model_map(model, MODEL_BYTES));
    ds4_glm_gpu_graph *g = calloc(1, sizeof(*g));
    assert(g);
    g->glm53 = true;
    g->layer_end = 3;
    for (int il = 0; il < 3; il++) {
        g->layer_kda_conv_state[il] = ds4_gpu_tensor_alloc(64*sizeof(float));
        g->layer_kda_recurrent_state[il] = ds4_gpu_tensor_alloc(128*sizeof(float));
        assert(g->layer_kda_conv_state[il] && g->layer_kda_recurrent_state[il]);
        assert(ds4_gpu_tensor_fill_f32(g->layer_kda_conv_state[il], 7, 64));
        assert(ds4_gpu_tensor_fill_f32(g->layer_kda_recurrent_state[il], 11, 128));
    }
    const uint64_t tail_bytes = 4 * POOL_DIM * sizeof(float);
    g->layer_indexer_key_cache[3] = ds4_gpu_tensor_alloc(tail_bytes);
    g->layer_indexer_tail_k[3] = ds4_gpu_tensor_alloc(2 * tail_bytes);
    g->layer_indexer_tail_gate[3] = ds4_gpu_tensor_view(
        g->layer_indexer_tail_k[3], tail_bytes, tail_bytes);
    const uint64_t bytes = glm53_graph_spec_state_bytes(g);
    assert(bytes == 3*(64+128)*sizeof(float) + 2*tail_bytes);
    g->mtp_state_backup = ds4_gpu_tensor_alloc(bytes);
    ds4_gpu_tensor *x = ds4_gpu_tensor_alloc(POOL_ROWS*POOL_DIM*sizeof(float));
    ds4_gpu_tensor *gate = ds4_gpu_tensor_alloc(POOL_ROWS*POOL_DIM*sizeof(float));
    assert(g->layer_indexer_key_cache[3] && g->layer_indexer_tail_gate[3] &&
           g->mtp_state_backup && x && gate);

    for (int start = 3; start < 7; start++) {
        assert(ds4_gpu_tensor_fill_f32(g->layer_indexer_tail_k[3], 0, 8*POOL_DIM));
        for (int p = 0; p < start; p++) pool_update(g, x, gate, model, p, 1);
        assert(glm53_graph_copy_spec_state(g, true));
        for (int p = start; p < POOL_ROWS; p++) pool_update(g, x, gate, model, p, 1);
        float expected[3*POOL_DIM], replay[3*POOL_DIM];
        assert(ds4_gpu_tensor_read(g->layer_indexer_key_cache[3], 0,
                                   expected, sizeof(expected)));
        assert(glm53_graph_copy_spec_state(g, false));
        pool_update(g, x, gate, model, start, 2);
        for (int il = 0; il < 3; il++) {
            assert(ds4_gpu_tensor_fill_f32(g->layer_kda_conv_state[il], -1, 64));
            assert(ds4_gpu_tensor_fill_f32(g->layer_kda_recurrent_state[il], -1, 128));
        }
        assert(glm53_graph_copy_spec_state(g, false));
        for (int p = start; p < POOL_ROWS; p++) pool_update(g, x, gate, model, p, 1);
        assert(ds4_gpu_tensor_read(g->layer_indexer_key_cache[3], 0,
                                   replay, sizeof(replay)));
        assert(memcmp(expected, replay, sizeof(expected)) == 0);
        for (int il = 0; il < 3; il++) {
            float state[128];
            assert(ds4_gpu_tensor_read(g->layer_kda_conv_state[il], 0,
                                       state, 64*sizeof(float)));
            for (int j = 0; j < 64; j++) assert(state[j] == 7);
            assert(ds4_gpu_tensor_read(g->layer_kda_recurrent_state[il], 0,
                                       state, sizeof(state)));
            for (int j = 0; j < 128; j++) assert(state[j] == 11);
        }
    }
    ds4_gpu_tensor_free(x);
    ds4_gpu_tensor_free(gate);
    glm_graph_free(g);
    free(g);
    ds4_gpu_cleanup();
    munmap(model, MODEL_BYTES);
    g_ds4_shape = saved_shape;
}
#endif

#if !defined(DS4_NO_GPU) && !defined(__APPLE__) && !defined(DS4_ROCM_BUILD)
static void test_spark_dspark_policy(void) {
    assert(ds4_gpu_init());
    if (!ds4_gpu_device_is_spark()) {
        ds4_gpu_cleanup();
        return;
    }
    const ds4_shape saved_shape = g_ds4_shape;
    const bool saved_vision = g_ds4_flash_vision_exp;
    g_ds4_shape = DS4_SHAPE_FLASH;
    g_ds4_flash_vision_exp = false;
    ds4_engine *e = calloc(1, sizeof(*e));
    ds4_session *s = calloc(1, sizeof(*s));
    assert(e && s);
    ds4_tensor gate = {.type = DS4_TENSOR_MXFP4};
    ds4_tensor down = {.type = DS4_TENSOR_MXFP4};
    e->backend = DS4_BACKEND_CUDA;
    e->tp.active = true;
    e->weights.layer[DS4_N_LEADING_DENSE].ffn_gate_exps = &gate;
    e->weights.layer[DS4_N_LEADING_DENSE].ffn_down_exps = &down;
    s->engine = e;
    unsetenv("DS4_DSPARK_SCHEDULER_WINDOW");
    unsetenv("DS4_DSPARK_SCHEDULER_MIN_AVG_MILLI");
    unsetenv("DS4_DSPARK_SCHEDULER_TAIL_MIN_TOKENS");
    unsetenv("DS4_DSPARK_SEED_BATCH");
    assert(ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_window(s) == 16);
    assert(ds4_dspark_scheduler_min_avg_milli(s) == 1000);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 4);
    assert(ds4_dspark_scheduler_tail_min_tokens(NULL) == 10);
    setenv("DS4_DSPARK_SCHEDULER_TAIL_MIN_TOKENS", "7", 1);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 7);
    setenv("DS4_DSPARK_SCHEDULER_TAIL_MIN_TOKENS", "0", 1);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 0);
    unsetenv("DS4_DSPARK_SCHEDULER_TAIL_MIN_TOKENS");
    setenv("DS4_DSPARK_SEED_BATCH", "0", 1);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    unsetenv("DS4_DSPARK_SEED_BATCH");
    setenv("DS4_DSPARK_SCHEDULER_WINDOW", "7", 1);
    setenv("DS4_DSPARK_SCHEDULER_MIN_AVG_MILLI", "1800", 1);
    assert(ds4_dspark_scheduler_window(s) == 7);
    assert(ds4_dspark_scheduler_min_avg_milli(s) == 1800);
    unsetenv("DS4_DSPARK_SCHEDULER_WINDOW");
    unsetenv("DS4_DSPARK_SCHEDULER_MIN_AVG_MILLI");
    e->tp.active = false;
    assert(!ds4_dspark_spark_tp_policy(e, false));
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    assert(ds4_dspark_scheduler_window(s) == 4);
    assert(ds4_dspark_scheduler_min_avg_milli(s) == 1500);
    e->tp.active = true;
    e->ssd_streaming = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    e->ssd_streaming = false;
    e->dspark_exact_sampling = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    e->dspark_exact_sampling = false;
    g_ds4_flash_vision_exp = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    g_ds4_flash_vision_exp = false;
    gate.type = DS4_TENSOR_IQ2_XXS;
    down.type = DS4_TENSOR_Q2_K;
    assert(ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_window(s) == 16);
    assert(ds4_dspark_scheduler_min_avg_milli(s) == 1000);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 4);
    e->ssd_streaming = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_window(s) == 4);
    assert(ds4_dspark_scheduler_min_avg_milli(s) == 1500);
    e->ssd_streaming = false;
    e->dspark_exact_sampling = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_window(s) == 4);
    e->dspark_exact_sampling = false;
    g_ds4_flash_vision_exp = true;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    g_ds4_flash_vision_exp = false;
    down.type = DS4_TENSOR_Q8_0;
    assert(!ds4_dspark_spark_tp_policy(e, true));
    assert(ds4_dspark_scheduler_window(s) == 4);
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);

    /* The support model can be split even when target experts are owned
     * whole. Reject unmeasured policies before allocating optional halves. */
    down.type = DS4_TENSOR_Q2_K;
    ds4_tensor output = {.type = DS4_TENSOR_Q8_0, .dim = {4096, DS4_N_VOCAB}};
    ds4_tensor draft_gate = {.type = DS4_TENSOR_IQ2_XXS, .ndim = 3,
                             .dim = {4096, 2048, 256}};
    ds4_tensor draft_down = {.type = DS4_TENSOR_Q2_K, .ndim = 3,
                             .dim = {2048, 4096, 256}};
    ds4_tensor dense = {.type = DS4_TENSOR_Q8_0, .dim = {4096, 2048}};
    e->dspark = true;
    e->support_kind = DS4_SUPPORT_DSPARK;
    e->weights.output = &output;
    e->dspark_weights.n_stages = 1;
    e->dspark_weights.block_size = 6;
    e->dspark_weights.markov_rank = 128;
    e->dspark_weights.stage[0].markov_w1 = &dense;
    e->dspark_weights.stage[0].markov_w2 = &dense;
    ds4_layer_weights *draft = &e->dspark_weights.stage[0].block;
    draft->ffn_gate_exps = draft->ffn_up_exps = &draft_gate;
    draft->ffn_down_exps = &draft_down;
    draft->attn_q_b = draft->attn_output_a = draft->attn_output_b = &dense;
    draft->ffn_gate_shexp = draft->ffn_up_shexp = draft->ffn_down_shexp = &dense;
    unsetenv("DS4_TP_DISABLE_DSPARK_SPLIT");
    assert(!e->cuda_tp_expert_split);
    assert(tp_dspark_split_eligible(e, true, true));
    assert(tp_dspark_split_eligible(e, false, true));
    assert(!tp_dspark_split_eligible(e, true, false));
    e->dspark_confidence_threshold = 0.4f;
    assert(!tp_dspark_split_eligible(e, true, true));
    assert(tp_dspark_split_eligible(e, false, true));
    e->dspark_confidence_threshold = 0;
    e->dspark_exact_sampling = true;
    assert(!tp_dspark_split_eligible(e, true, true));
    e->dspark_exact_sampling = false;
    e->ssd_streaming = true;
    assert(!tp_dspark_split_eligible(e, true, true));
    e->ssd_streaming = false;
    g_ds4_flash_vision_exp = true;
    assert(!tp_dspark_split_eligible(e, true, true));
    g_ds4_flash_vision_exp = false;
    down.type = DS4_TENSOR_Q8_0;
    assert(!tp_dspark_split_eligible(e, true, true));
    down.type = DS4_TENSOR_Q2_K;
    setenv("DS4_TP_DISABLE_DSPARK_SPLIT", "1", 1);
    assert(!tp_dspark_split_eligible(e, true, true));
    unsetenv("DS4_TP_DISABLE_DSPARK_SPLIT");
    e->backend = DS4_BACKEND_METAL;
    assert(!tp_dspark_split_eligible(e, true, true));
    assert(ds4_dspark_scheduler_tail_min_tokens(s) == 10);
    free(s);
    free(e);
    g_ds4_shape = saved_shape;
    g_ds4_flash_vision_exp = saved_vision;
    ds4_gpu_cleanup();
    puts("Spark DSpark policy: measured layout, exclusions and overrides: ok");
}
#endif

/* Lockstep TP drafter VERIFY flags and the worker's proposal check. */
static void test_dspark_tp_verify_flags(void) {
    const int proposal[5] = {11, 12, 13, 14, 15};
    const int seeded[6] = {7, 11, 12, 13, 14, 15};
    /* A seed block trimmed to its seed carries no proposal row: unmarked,
     * so the worker verifies the seed without a check. */
    assert(dspark_tp_verify_flags(false, true, 1, 1) == 0u);
    assert(dspark_tp_verify_flags(true, true, 1, 1) == DS4_TP_VERIFY_HEAD_SPLIT);
    assert(dspark_tp_block_matches(dspark_tp_verify_flags(false, true, 1, 1),
                                   seeded, 1, false, proposal, 0));
    /* Full and trimmed seed blocks. */
    const uint32_t full = dspark_tp_verify_flags(false, true, 1, 6);
    assert(full == (DS4_TP_VERIFY_DSPARK_TP | DS4_TP_VERIFY_DSPARK_SEED));
    assert(dspark_tp_block_matches(full, seeded, 6, true, proposal, 5));
    assert(dspark_tp_block_matches(full, seeded, 2, true, proposal, 5));
    assert(!dspark_tp_block_matches(full, seeded, 6, false, proposal, 5));
    assert(!dspark_tp_block_matches(full, seeded, 6, true, proposal, 4));
    assert(!dspark_tp_block_matches(full, seeded, 1, true, proposal, 5));
    int changed[6];
    memcpy(changed, seeded, sizeof(changed));
    changed[4] = 99;
    assert(!dspark_tp_block_matches(full, changed, 6, true, proposal, 5));
    assert(dspark_tp_block_matches(full, changed, 4, true, proposal, 5));
    /* Seed decoded first: the block is the proposal itself (an EOS can trim
     * it to one row). */
    const uint32_t plain = dspark_tp_verify_flags(false, true, 0, 1);
    assert(plain == DS4_TP_VERIFY_DSPARK_TP);
    assert(dspark_tp_block_matches(plain, proposal, 1, true, proposal, 5));
    assert(!dspark_tp_block_matches(plain, seeded, 1, true, proposal, 5));
    /* Leader-local drafts are never checked. */
    assert(dspark_tp_verify_flags(true, false, 1, 6) == DS4_TP_VERIFY_HEAD_SPLIT);
    assert(dspark_tp_block_matches(0u, changed, 6, false, proposal, 0));
    /* Every produced flag set is one the TP layer accepts, and a marked block
     * always holds a proposal row. */
    for (int head = 0; head < 2; head++) {
        for (int tp = 0; tp < 2; tp++) {
            for (int seed = 0; seed < 2; seed++) {
                for (int n = 1; n <= 6; n++) {
                    const uint32_t f = dspark_tp_verify_flags(head, tp, seed, n);
                    assert(!(f & DS4_TP_VERIFY_DSPARK_SEED) || (f & DS4_TP_VERIFY_DSPARK_TP));
                    assert(!(f & DS4_TP_VERIFY_DSPARK_TP) || (tp && n > seed));
                    assert(((f & DS4_TP_VERIFY_HEAD_SPLIT) != 0) == (head != 0));
                    assert((f & ~DS4_TP_VERIFY_FLAGS) == 0u);
                }
            }
        }
    }
}

/* Memory kept for the hinted sessions before the TP drafter halves are built. */
static void test_dspark_tp_split_reserve(void) {
    const ds4_shape saved_shape = g_ds4_shape;
    g_ds4_shape = DS4_SHAPE_FLASH;
    const uint64_t gib = UINT64_C(1) << 30, mib = UINT64_C(1) << 20;
    ds4_dspark_weights dw;
    memset(&dw, 0, sizeof(dw));
    dw.n_stages = 3;
    dw.block_size = 5;
    dw.target_layer_count = 3;
    ds4_context_memory mem;
    memset(&mem, 0, sizeof(mem));
    mem.prefill_cap = 2048;
    mem.raw_cap = 2304;
    /* The reference Flash capture state (about 111 MiB) bounds from above. */
    const uint64_t one = tp_dspark_split_reserve_bytes(&mem, &dw, 1);
    assert(one >= 4 * gib + 111 * mib && one <= 4 * gib + 113 * mib);
    const uint64_t capture = one - 4 * gib;
    mem.total_bytes = 3 * gib;
    assert(tp_dspark_split_reserve_bytes(&mem, &dw, 1) == 7 * gib + capture);
    assert(tp_dspark_split_reserve_bytes(&mem, &dw, 8) == 4 * gib + 8 * (3 * gib + capture));
    assert(tp_dspark_split_reserve_bytes(&mem, &dw, 0) ==
           tp_dspark_split_reserve_bytes(&mem, &dw, 1));
    mem.total_bytes = UINT64_MAX / 2;
    assert(tp_dspark_split_reserve_bytes(&mem, &dw, 3) == UINT64_MAX);
    /* Larger prefill or raw caps only grow it. */
    mem.total_bytes = 0;
    mem.prefill_cap = 4096;
    const uint64_t wider = tp_dspark_split_reserve_bytes(&mem, &dw, 1);
    assert(wider > one);
    mem.raw_cap = 4608;
    assert(tp_dspark_split_reserve_bytes(&mem, &dw, 1) > wider);
    g_ds4_shape = saved_shape;
}

static void test_mistral5_sampling(void) {
    ds4_shape saved = g_ds4_shape;
    const ds4_shape *models[] = {&DS4_SHAPE_MISTRAL5_NANO, &DS4_SHAPE_MISTRAL5_FLASH};
    for (size_t i = 0; i < sizeof(models) / sizeof(*models); i++) {
        g_ds4_shape = *models[i];
        ds4_sampling_options o = {.min_p = DS4_DEFAULT_MIN_P};
        ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_HIGH, &o);
        assert(o.min_p == 0.005f && !o.min_p_set);
        o.min_p = 0.05f;
        o.min_p_set = true;
        ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_HIGH, &o);
        assert(o.min_p == 0.05f);
        o.min_p = 0;
        ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_NONE, &o);
        assert(o.min_p == 0);
    }
    g_ds4_shape = saved;
}

static void test_qwen4_sampling(void) {
    ds4_shape saved = g_ds4_shape;
    ds4_sampling_options o = {0};
    g_ds4_shape = DS4_SHAPE_QWEN4_35B;
    ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_HIGH, &o);
    assert(o.temperature == 1 && o.top_p == 0.95f && o.top_k == 20);
    assert(o.min_p == 0 && o.presence_penalty == 0);
    ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_NONE, &o);
    assert(o.temperature == 0.7f && o.top_p == 0.8f && o.top_k == 20);
    assert(o.min_p == 0 && o.presence_penalty == 1.5f);
    o = (ds4_sampling_options){.temperature_set = true, .top_k_set = true,
        .presence_penalty_set = true, .top_p_set = true, .min_p_set = true,
        .top_p = 1, .min_p = 0.04f};
    ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_NONE, &o);
    assert(o.temperature == 0 && o.top_p == 1 && o.top_k == 0);
    assert(o.min_p == 0.04f && o.presence_penalty == 0);

    ds4_session s = {.checkpoint_valid = true};
    s.logits = calloc(DS4_N_VOCAB, sizeof(float));
    assert(s.logits);
    s.logits[1] = 3; s.logits[2] = 2;
    uint64_t rng = 1;
    ds4_session_begin_sampling(&s, 1.5f);
    assert(ds4_session_sample(&s, 0, 0, 1, 0, &rng) == 1);
    ds4_session_note_output(&s, 1);
    ds4_session_note_output(&s, 1);
    assert(ds4_session_sample(&s, 0, 0, 1, 0, &rng) == 2);
    const int pending[] = {2, 1};
    const float *row = session_sampling_logits(&s, s.logits, pending, 2);
    assert(row[1] == 1.5f && row[2] == 0.5f);
    assert(ds4_session_sample(&s, 0, 0, 1, 0, &rng) == 2);
    assert(s.logits[1] == 3 && s.logits[2] == 2);
    ds4_session_begin_sampling(&s, 1.5f);
    assert(ds4_session_sample(&s, 0, 0, 1, 0, &rng) == 1);
    ds4_session_begin_sampling(&s, 0);
    assert(session_sampling_logits(&s, s.logits, pending, 2) == s.logits);
    free(s.logits);
    free(s.penalized_logits);
    free(s.presence_bias);
    g_ds4_shape = DS4_SHAPE_QWEN4_EXP;
    o = (ds4_sampling_options){.temperature = 0.4f, .top_k = 13};
    ds4_apply_qwen4_sampling_defaults(NULL, DS4_THINK_HIGH, &o);
    assert(o.temperature == 0.4f && o.top_k == 13 && o.top_p == 0);
    g_ds4_shape = saved;
}

/* A text-only tool conversation has no image state on either side, so the
 * vision checks have nothing to compare.  The terminal rewind invalidates the
 * KV checkpoint, and the client's following request carries only the tool
 * output -- which is the shape that must still be served.  Gate these on
 * checkpoint_valid and the continuation is refused with a 409 even though the
 * history it replays is correct. */
static void test_text_only_continuation_after_rewind(void) {
    ds4_engine e = { .backend = DS4_BACKEND_CPU };
    ds4_session *s = calloc(1, sizeof(*s));
    assert(s);
    s->engine = &e;
    s->ctx_size = 1024;
    for (int i = 0; i < 260; i++) ds4_tokens_push(&s->checkpoint, i);
    s->checkpoint_valid = true;
    assert(s->checkpoint_image_count == 0);
    assert(ds4_session_rebase_vision_state(s, NULL, 0));
    assert(ds4_session_vision_prefix_matches(s, NULL, 0));

    ds4_session_rewind(s, 128);
    assert(!s->checkpoint_valid);
    assert(s->checkpoint_image_count == 0);
    assert(ds4_session_rebase_vision_state(s, NULL, 0));
    assert(ds4_session_vision_prefix_matches(s, NULL, 0));

    /* The zero-image shortcut must not weaken the guard: a checkpoint that does
     * hold an image still refuses a request that supplies none. */
    ds4_vision_identity stored = {
        .token_start = 200, .token_count = 4, .fingerprint = {7}};
    s->checkpoint_images = &stored;
    s->checkpoint_image_count = 1;
    assert(!ds4_session_rebase_vision_state(s, NULL, 0));
    assert(!ds4_session_vision_prefix_matches(s, NULL, 0));

    /* ...and a request that supplies one is still gated on the checkpoint. */
    ds4_vision_span span = {
        .token_start = 0, .embedding = {.token_count = 4, .fingerprint = {7}}};
    assert(!ds4_session_rebase_vision_state(s, &span, 1));
    assert(!ds4_session_vision_prefix_matches(s, &span, 1));

    s->checkpoint_images = NULL;
    s->checkpoint_image_count = 0;
    ds4_session_free(s);
}

int main(int argc, char **argv) {
#if defined(__APPLE__) && !defined(DS4_NO_GPU)
    if (argc == 2 && strcmp(argv[1], "--m5-short-q2-down-jobs") == 0) {
        test_m5_short_q2_down_jobs();
        puts("Mistral short Q2_K down jobs: ok");
        return 0;
    }
#else
    (void)argc;
    (void)argv;
#endif
    test_mistral5_sampling();
    test_m5_mixer_aux_layout();
    test_qwen4_sampling();
    test_dspark_tp_verify_flags();
    test_dspark_tp_split_reserve();
    test_mistral5_area_patches();
    test_vision_prefix();
    test_vision_fingerprint_prefix();
    test_text_only_continuation_after_rewind();
    test_rewind();
    test_m5_mtp_rewind();
#ifdef DS4_HAS_MISTRAL5_GPU
    test_m5_greedy_scores();
#endif
    test_session_memory();
    test_payload_tokens();
    test_snapshot_bytes();
    test_payload_f16_snapshot_conversion();
    test_vision_payload();
    test_text_observations();
    test_m5_lookup_draft();
#ifndef DS4_NO_GPU
    test_dspark_rollback_misses();
    test_dspark_rollback_replay_fits();
    test_glm_attention_budget();
    test_glm_mtp_boundary();
#ifdef __APPLE__
    test_m5_sparse_up();
    test_m5_prefill_expert_direct();
    test_m5_short_q2_down_jobs();
    test_glm_mixed_ssd_prefill();
#endif
    test_glm_spec_rollback();
    test_mistral5_greedy_logits();
#endif
#if !defined(DS4_NO_GPU) && !defined(__APPLE__) && !defined(DS4_ROCM_BUILD)
    test_spark_dspark_policy();
#endif
    puts("session state tests: ok");
    return 0;
}
