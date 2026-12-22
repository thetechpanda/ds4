#!/usr/bin/env python3
"""Exercise queued/prefill and decode-stream cancellation on Mistral's HTTP API.

The workload warms one deterministic reference response, starts twelve
identical requests together, drops one connection immediately after sending
its body, drops another after the first streamed token, verifies the other ten
against each other, then verifies a fresh request after the cancellations.
Use --prompt-tokens 1024 to increase prefill work for packed-request checks.
"""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import re
import threading
import time
from urllib.parse import urlsplit


PROMPT = "Write a 40 word paragraph about a quiet forest at dawn."
SYSTEM = "Follow the request and answer directly."


def build_prompt(target_tokens):
    if target_tokens <= 25:
        return PROMPT
    # Mistral tokenizes this repeated short word close to one token each. The
    # value is a target, not a tokenizer guarantee; report actual server usage.
    return PROMPT + "\n" + "tree " * (target_tokens - 25)


def payload(user, max_tokens, seed, prompt):
    return {
        "model": "mistral-5-nano-chat",
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "seed": seed,
        "stream": True,
        "stream_options": {"include_usage": True},
        # The server ignores this OpenAI metadata field, while --trace keeps
        # the raw body so a cancellation can be tied to its workload role.
        "user": user,
    }


def fingerprint(text, reasoning):
    h = hashlib.sha256()
    h.update(b"reasoning\0")
    h.update(reasoning.encode("utf-8"))
    h.update(b"\0content\0")
    h.update(text.encode("utf-8"))
    return h.hexdigest()


def canonical_usage(usage):
    keys = ("prompt_tokens", "completion_tokens", "total_tokens")
    if any(key not in usage for key in keys):
        raise RuntimeError(f"missing canonical usage counts: {usage}")
    return {key: int(usage[key]) for key in keys}


def endpoint(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"expected an http(s) URL, got {url!r}")
    if parsed.scheme == "https":
        cls = http.client.HTTPSConnection
    else:
        cls = http.client.HTTPConnection
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    path = (parsed.path.rstrip("/") + "/v1/chat/completions")
    if parsed.query:
        path += "?" + parsed.query
    return cls, parsed.hostname, port, path


def connect(url, body, timeout):
    cls, host, port, path = endpoint(url)
    conn = cls(host, port, timeout=timeout)
    conn.request("POST", path, body=body,
                 headers={"Content-Type": "application/json",
                          "Accept": "text/event-stream",
                          "Connection": "close"})
    response = conn.getresponse()
    if response.status != 200:
        detail = response.read(4096).decode("utf-8", "replace")
        conn.close()
        raise RuntimeError(f"HTTP {response.status}: {detail}")
    return conn, response


def parse_sse(url, request_payload, timeout, stop_after_first=False):
    body = json.dumps(request_payload, separators=(",", ":")).encode("utf-8")
    start = time.monotonic()
    conn, response = connect(url, body, timeout)
    content = []
    reasoning = []
    finish = None
    usage = {}
    first_delta = None
    try:
        while True:
            raw = response.readline()
            if not raw:
                break
            if not raw.startswith(b"data: "):
                continue
            data = raw[6:].strip()
            if data == b"[DONE]":
                break
            event = json.loads(data)
            if event.get("error"):
                raise RuntimeError(f"stream error: {event['error']}")
            usage = event.get("usage") or usage
            for choice in event.get("choices", []):
                delta = choice.get("delta") or {}
                value = delta.get("reasoning_content")
                if value is None:
                    value = delta.get("reasoning")
                if isinstance(value, str) and value:
                    reasoning.append(value)
                    first_delta = first_delta or time.monotonic()
                value = delta.get("content") or ""
                if value:
                    content.append(value)
                    first_delta = first_delta or time.monotonic()
                finish = choice.get("finish_reason") or finish
            if stop_after_first and first_delta is not None:
                elapsed = time.monotonic() - start
                conn.close()
                return {"disconnected": True, "first_delta": True,
                        "elapsed_seconds": elapsed}
    finally:
        conn.close()
    if not usage or not finish:
        raise RuntimeError(f"stream ended without finish/usage: finish={finish}, usage={usage}")
    text = "".join(content)
    thoughts = "".join(reasoning)
    return {
        "text": text,
        "reasoning": thoughts,
        "finish": finish,
        "usage": usage,
        "usage_counts": canonical_usage(usage),
        "reasoning_sha256": hashlib.sha256(thoughts.encode("utf-8")).hexdigest(),
        "response_sha256": fingerprint(text, thoughts),
        "elapsed_seconds": time.monotonic() - start,
        "ttft_seconds": None if first_delta is None else first_delta - start,
    }


def disconnect_before_response(url, request_payload, timeout, delay_ms):
    body = json.dumps(request_payload, separators=(",", ":")).encode("utf-8")
    cls, host, port, path = endpoint(url)
    conn = cls(host, port, timeout=timeout)
    start = time.monotonic()
    conn.request("POST", path, body=body,
                 headers={"Content-Type": "application/json",
                          "Accept": "text/event-stream",
                          "Connection": "close"})
    sent = time.monotonic()
    if delay_ms:
        time.sleep(delay_ms / 1000.0)
    conn.close()
    return {"disconnected": True, "body_sent": True,
            "response_read": False, "disconnect_stage": "queued_or_prefill",
            "delay_after_send_ms": delay_ms,
            "send_to_close_ms": (time.monotonic() - sent) * 1000.0,
            "elapsed_seconds": time.monotonic() - start}


def trace_summary(path):
    if not path:
        return None
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    # trace_begin writes a request header and its raw body under one mutex, but
    # trace_event writes a global event stream with no request id. Concurrent
    # request bodies and cancellation events therefore cannot be joined into
    # per-request blocks. Count the stage events globally and retain user
    # markers separately for client identity.
    prefill_count = len(re.findall(
        r"(?m)^--- trace: cancelled during prefill ---$", text))
    after_prefill_count = len(re.findall(
        r"(?m)^--- trace: cancelled after prefill ---$", text))
    generation_tokens = [int(value) for value in re.findall(
        r"(?m)^--- trace: cancelled during generation after (\d+) tokens ---$", text)]
    users = sorted(set(re.findall(r'"user"\s*:\s*"([^"\\]+)"', text)))
    request_headers = len(re.findall(r"(?m)^===== request \d+ .*? =====$", text))
    return {
        "users_seen": users,
        "request_headers": request_headers,
        "prefill_cancellations": prefill_count,
        "after_prefill_cancellations": after_prefill_count,
        "generation_cancellations_tokens": generation_tokens,
    }


def validate_trace(summary, success_users):
    if summary is None:
        return {"checked": False, "reason": "no --trace-file supplied"}
    cancel_prefill_user = "phase6-cancel-00"
    cancel_generation_user = "phase6-cancel-01"
    present = set(summary["users_seen"])
    missing_success = [user for user in success_users if user not in present]
    if missing_success:
        raise RuntimeError(f"trace has no raw request marker for completed users: {missing_success}")
    if cancel_generation_user not in present:
        raise RuntimeError(f"trace has no raw request marker for {cancel_generation_user}")

    prefill_count = summary["prefill_cancellations"]
    prefill_user_seen = cancel_prefill_user in present
    if prefill_count > 1 or summary["after_prefill_cancellations"]:
        raise RuntimeError(
            "trace aggregate does not show exactly one prefill-stage cancellation "
            f"or a queued request absent from trace: {summary}")
    if prefill_user_seen and prefill_count != 1:
        raise RuntimeError(
            f"{cancel_prefill_user} was traced but aggregate has {prefill_count} prefill cancellations")
    if not prefill_user_seen and prefill_count != 0:
        raise RuntimeError(
            f"prefill cancellation event exists but {cancel_prefill_user} is absent from trace")

    generation_tokens = summary["generation_cancellations_tokens"]
    if len(generation_tokens) != 1 or generation_tokens[0] < 1:
        raise RuntimeError(
            f"expected one generation cancellation after at least one token; got {generation_tokens}")
    return {
        "checked": True,
        "prefill_cancel": {
            "client_user": cancel_prefill_user,
            "client_request_traced": prefill_user_seen,
            "classification": ("cancelled_during_prefill" if prefill_user_seen else
                               "cancelled_while_queued_before_trace"),
            "aggregate_event_count": prefill_count,
        },
        "generation_cancel": {
            "client_user": cancel_generation_user,
            "client_request_traced": True,
            "classification": "cancelled_during_generation",
            "aggregate_event_count": len(generation_tokens),
            "generated_tokens": generation_tokens[0],
        },
        "trace_summary": summary,
        "limitations": (
            "trace_event records are global and omit request ids. The raw user markers "
            "identify request bodies, while cancellation stages are validated as exact "
            "global counts against the two client-side cancellation actions; the trace "
            "cannot independently attribute an event to a particular request body."),
    }


def compare_response(actual, expected):
    return {
        "text_exact": actual["text"] == expected["text"],
        "finish_exact": actual["finish"] == expected["finish"],
        "usage_counts_exact": actual["usage_counts"] == expected["usage_counts"],
        "reasoning_exact": actual["reasoning_sha256"] == expected["reasoning_sha256"],
        "response_hash_exact": actual["response_sha256"] == expected["response_sha256"],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--concurrency", type=int, default=12)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--prompt-tokens", type=int, default=25,
                    help="approximate prompt size; use 1024 for a roughly 1K-token packed-prefill stress")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--prefill-disconnect-delay-ms", type=float, default=1.0,
                    help="wait after sending the queued-cancel request body")
    ap.add_argument("--no-cancel", action="store_true", help="same burst without disconnects for output comparison")
    ap.add_argument("--trace-file",
                    help="server --trace output; validate prefill and generation stages")
    args = ap.parse_args()
    if args.concurrency != 12:
        ap.error("this phase-6 workload is defined for exactly 12 concurrent requests")
    if args.max_tokens < 8 or args.timeout <= 0 or args.prefill_disconnect_delay_ms < 0 or args.prompt_tokens < 25:
        ap.error("max-tokens must be >=8, timeout >0, prefill delay >=0, prompt-tokens >=25")

    prompt = build_prompt(args.prompt_tokens)
    barrier = threading.Barrier(args.concurrency)
    def run_one(index):
        user = f"phase6-cancel-{index:02d}"
        request_payload = payload(user, args.max_tokens, args.seed, prompt)
        barrier.wait(timeout=args.timeout)
        started = time.monotonic()
        if index == 0 and not args.no_cancel:
            result = disconnect_before_response(
                args.url, request_payload, args.timeout,
                args.prefill_disconnect_delay_ms)
            role = "queued_or_prefill_cancel"
        elif index == 1 and not args.no_cancel:
            result = parse_sse(args.url, request_payload, args.timeout,
                               stop_after_first=True)
            role = "generation_cancel"
            if not result.get("first_delta"):
                raise RuntimeError("generation-cancel stream ended before any token delta")
        else:
            result = parse_sse(args.url, request_payload, args.timeout)
            role = "success"
        result.update({"index": index, "user": user, "role": role,
                       "wall_seconds": time.monotonic() - started})
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(run_one, index) for index in range(args.concurrency)]
        concurrent_results = [future.result() for future in futures]

    successes = [item for item in concurrent_results if item["role"] == "success"]
    expected_successes = args.concurrency if args.no_cancel else args.concurrency - 2
    if len(successes) != expected_successes:
        raise RuntimeError(f"expected {expected_successes} completed requests, got {len(successes)}")
    reference = successes[0]
    if not reference["text"]:
        raise RuntimeError("reference response was empty")
    for item in successes:
        item["exact"] = compare_response(item, reference)

    followup = parse_sse(args.url, payload("phase6-followup", args.max_tokens, args.seed, prompt),
                         args.timeout)
    followup_exact = compare_response(followup, reference)

    summary = trace_summary(args.trace_file)
    success_users = [item["user"] for item in concurrent_results if item["role"] == "success"]
    trace_error = None
    try:
        if args.no_cancel:
            if summary and (summary["prefill_cancellations"] or summary["after_prefill_cancellations"] or summary["generation_cancellations_tokens"]):
                raise RuntimeError("unexpected cancellation during uninterrupted control")
            trace_checks = {"checked": bool(summary), "trace_summary": summary}
        else:
            trace_checks = validate_trace(summary, success_users)
    except RuntimeError as exc:
        trace_error = str(exc)
        trace_checks = {"checked": False, "error": trace_error, "trace_summary": summary}
    result = {
        "passed": trace_error is None and all(all(item["exact"].values()) for item in successes) and all(followup_exact.values()),
        "url": args.url,
        "concurrency": args.concurrency,
        "requested_prompt_tokens": args.prompt_tokens,
        "reference": {key: reference[key] for key in
                      ("text", "finish", "usage_counts", "response_sha256")},
        "requests": concurrent_results,
        "successful_count": len(successes),
        "successful_exact_count": sum(all(item["exact"].values()) for item in successes),
        "cancelled_count": sum(item["role"] != "success" for item in concurrent_results),
        "followup": {"exact": followup_exact,
                     "text": followup["text"],
                     "reasoning": followup["reasoning"],
                     "response_sha256": followup["response_sha256"],
                     "usage_counts": followup["usage_counts"]},
        "trace_checks": trace_checks,
    }
    if result["successful_count"] != expected_successes or result["cancelled_count"] != args.concurrency - expected_successes:
        raise RuntimeError("unexpected success/cancellation count")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
