# Qwen3.8 GGUF assembly notes

This directory contains helper scripts used while assembling local Qwen3.8
Flash Next GGUF files for DS4.

## Native BF16 tensors

`qwen4_native_ngrams.py` repacks a quantized qwen4exp GGUF while preserving
selected tensors from the original Hugging Face safetensors checkpoint. In
addition to the native BF16 PLE n-gram table, it now copies:

- `token_embd.weight` from `model.language_model.embed_tokens.weight`
- `output.weight` from `lm_head.weight`

Those tensors are kept in BF16 because the runtime uses them as high-quality
lookup/projection tables around the quantized body of the model. Reusing the
original payloads avoids quality loss from an already-quantized template and
makes the generated GGUF self-contained: the token embedding, output head, and
PLE n-gram table all come from the same immutable source revision.

The script validates source offsets and payload sizes, writes the tensors with
GGUF alignment, records SHA-256 hashes for every copied payload, rereads the
finished file header, and emits a JSON manifest beside the output file.

## Joining split GGUF files

`join_gguf.py` is a local streaming join helper for llama.cpp-style multipart
GGUF files. It copies metadata from the first part, removes split-specific keys,
then streams tensor payloads from all parts into a single GGUF without loading
the full model into memory.

This is useful when downstream DS4 tools expect a single model file but the
available quantized artifact was published as several GGUF shards.
