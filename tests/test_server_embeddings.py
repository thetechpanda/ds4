#!/usr/bin/env python3
"""Live parity check for ds4-server /v1/embeddings encoding formats.

Runs against a live server (see --url) and proves:
  * the SDK-default body (encoding_format "base64", which the official
    OpenAI Python SDK always sends) returns 200,
  * the base64 payload is little-endian float32 and decodes to exactly
    the float-mode vector (bit-for-bit),
  * a 3-item batch keeps indices 0..2 with per-item vectors,
  * usage is identical in both modes,
  * "FLOAT" is rejected with 400 and the exact legacy message,
  * the base64 response body is smaller than the float body.

The embedding model id embeds a GGUF hash plus feature suffixes, so it is
discovered from GET /v1/models (the entry carrying embedding_dimensions),
never hardcoded.

Stdlib only (urllib, json, base64, struct); not wired into `make test`.
"""

import argparse
import base64
import json
import struct
import sys
import time
import urllib.error
import urllib.request


def get_json(url, path, timeout):
    req = urllib.request.Request(url.rstrip("/") + path)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read())


def post_embedding(url, payload, timeout):
    """POST one /v1/embeddings body; return (status, raw_bytes, parsed_json).

    The raw bytes are returned so callers can compare response sizes; the
    parsed JSON is None when the body is not valid JSON.
    """
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/embeddings",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            return response.status, raw, json.loads(raw)
    except urllib.error.HTTPError as exc:
        detail = exc.read()
        try:
            parsed = json.loads(detail)
        except ValueError:
            parsed = None
        return exc.code, detail, parsed


def discover_embedding_model(url, timeout, attempts=30, interval=5.0):
    """Return (model_id, dims) from GET /v1/models — never hardcoded.

    The embedding model id contains a background-computed model hash, so the
    /v1/models entry only appears once that hash finishes (minutes for large
    ggufs).  Poll for it instead of failing on the first listing.
    """
    last = []
    for _ in range(attempts):
        models = get_json(url, "/v1/models", timeout)
        last = models.get("data") or []
        for entry in last:
            dims = entry.get("embedding_dimensions")
            if dims:
                return entry["id"], int(dims)
        time.sleep(interval)
    raise RuntimeError(
        "no /v1/models entry advertises embedding_dimensions after %d "
        "attempts; listing: %s" % (attempts, [e.get("id") for e in last])
    )


def decode_vector(b64, dims):
    """base64 -> little-endian float32 bytes -> python floats."""
    raw = base64.b64decode(b64, validate=True)
    if len(raw) != 4 * dims:
        raise AssertionError(
            "base64 vector is %d bytes, want %d" % (len(raw), 4 * dims)
        )
    return struct.unpack("<%df" % dims, raw)


def float_bytes(values):
    """Pack floats as little-endian float32 for a bit-for-bit comparison."""
    return struct.pack("<%df" % len(values), *values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=300.0)
    args = parser.parse_args()

    failures = []

    def check(name, ok, detail=""):
        if not ok:
            failures.append(name)
            print("FAIL %s %s" % (name, detail), file=sys.stderr)

    model, dims = discover_embedding_model(args.url, args.timeout)

    # Single input in both modes.
    status_b64, raw_b64, data_b64 = post_embedding(
        args.url,
        {"model": model, "input": "Hello world", "encoding_format": "base64"},
        args.timeout,
    )
    check("base64-status-200", status_b64 == 200, "status=%d" % status_b64)
    status_f32, raw_f32, data_f32 = post_embedding(
        args.url,
        {"model": model, "input": "Hello world", "encoding_format": "float"},
        args.timeout,
    )
    check("float-status-200", status_f32 == 200, "status=%d" % status_f32)
    if status_b64 != 200 or status_f32 != 200:
        print(
            json.dumps(
                {"status": "FAIL", "failures": failures}, sort_keys=True
            )
        )
        return 1

    item_b64 = data_b64["data"][0]
    item_f32 = data_f32["data"][0]
    check("shape-object-list", data_b64.get("object") == "list")
    check("shape-model", data_b64.get("model") == model
          and data_f32.get("model") == model)
    check("index-0", item_b64.get("index") == 0 and item_f32.get("index") == 0)
    check("b64-embedding-is-str", isinstance(item_b64.get("embedding"), str))
    check("float-embedding-is-list",
          isinstance(item_f32.get("embedding"), list))

    # Decoded length must be exactly 4 x embedding_dimensions.
    raw = base64.b64decode(item_b64["embedding"], validate=True)
    check("b64-decoded-length", len(raw) == 4 * dims,
          "len=%d want=%d" % (len(raw), 4 * dims))

    # Bit-for-bit equality with the float-mode vector. %.9g round-trips
    # float32 exactly, so repacking the parsed doubles as float32 recovers
    # the original bits.
    b64_values = decode_vector(item_b64["embedding"], dims)
    float_values = item_f32["embedding"]
    check("float-length", len(float_values) == dims,
          "len=%d" % len(float_values))
    check("b64-equals-float-bits",
          float_bytes(b64_values) == float_bytes(float_values))

    # Usage must be identical in both modes.
    check("usage-identical", data_b64.get("usage") == data_f32.get("usage"),
          "b64=%s float=%s" % (data_b64.get("usage"), data_f32.get("usage")))

    # The base64 body must be smaller than the float body.
    check("b64-body-smaller", len(raw_b64) < len(raw_f32),
          "b64=%d float=%d" % (len(raw_b64), len(raw_f32)))

    # A 3-item batch keeps indices 0..2 with per-item vectors.
    inputs = ["alpha one", "beta two", "gamma three"]
    status_b64b, raw_b64b, data_b64b = post_embedding(
        args.url,
        {"model": model, "input": inputs, "encoding_format": "base64"},
        args.timeout,
    )
    status_f32b, raw_f32b, data_f32b = post_embedding(
        args.url,
        {"model": model, "input": inputs, "encoding_format": "float"},
        args.timeout,
    )
    check("batch-status-200",
          status_b64b == 200 and status_f32b == 200,
          "b64=%d float=%d" % (status_b64b, status_f32b))
    if status_b64b == 200 and status_f32b == 200:
        check("batch-count",
              len(data_b64b["data"]) == 3 and len(data_f32b["data"]) == 3)
        check("batch-indices",
              [d.get("index") for d in data_b64b["data"]] == [0, 1, 2])
        per_item_ok = True
        for i, (b64d, f32d) in enumerate(
            zip(data_b64b["data"], data_f32b["data"])
        ):
            bv = decode_vector(b64d["embedding"], dims)
            fv = f32d["embedding"]
            if len(fv) != dims or float_bytes(bv) != float_bytes(fv):
                per_item_ok = False
                print("FAIL batch-item-%d vectors differ" % i, file=sys.stderr)
        check("batch-per-item-vectors", per_item_ok)
        # Per-item vectors are item-specific, not a shared vector.
        check("batch-vectors-distinct",
              len({d["embedding"] for d in data_b64b["data"]}) == 3)
        check("batch-usage-identical",
              data_b64b.get("usage") == data_f32b.get("usage"))

    # Omitted encoding_format (raw client) still serves the float array,
    # byte-compatible with the explicit float mode for the same input.
    status_omitted, raw_omitted, data_omitted = post_embedding(
        args.url, {"model": model, "input": "Hello world"}, args.timeout
    )
    check("omitted-status-200", status_omitted == 200,
          "status=%d" % status_omitted)
    if status_omitted == 200:
        omitted_values = data_omitted["data"][0]["embedding"]
        check("omitted-float-array",
              isinstance(omitted_values, list)
              and float_bytes(omitted_values) == float_bytes(float_values))

    # Every other encoding_format value keeps the exact legacy 400.
    status_bad, raw_bad, data_bad = post_embedding(
        args.url,
        {"model": model, "input": "Hello world", "encoding_format": "FLOAT"},
        args.timeout,
    )
    check("FLOAT-status-400", status_bad == 400, "status=%d" % status_bad)
    check("FLOAT-message",
          isinstance(data_bad, dict)
          and (data_bad.get("error") or {}).get("message")
          == "only float encoding_format is supported",
          "body=%s" % raw_bad[:200])

    summary = {
        "status": "PASS" if not failures else "FAIL",
        "model": model,
        "embedding_dimensions": dims,
        "base64_body_bytes": len(raw_b64),
        "float_body_bytes": len(raw_f32),
        "failures": failures,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
