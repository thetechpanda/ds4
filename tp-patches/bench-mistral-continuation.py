#!/usr/bin/env python3
"""Deterministic, growing Nano conversation benchmark for long-context cache reuse."""
import argparse
import concurrent.futures
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path


def completion_payload(messages, limit, seed):
    return {"model": "mistral-5-nano-chat", "messages": list(messages),
            "max_tokens": limit, "temperature": 0, "seed": seed,
            "stream": True, "stream_options": {"include_usage": True}}


def canonical_hash(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonical_usage(usage):
    keys = ("prompt_tokens", "completion_tokens", "total_tokens")
    missing = [key for key in keys if key not in usage]
    if missing:
        raise RuntimeError(f"usage is missing canonical token counts: {missing}")
    return {key: int(usage[key]) for key in keys}


def chat_payload(url, payload):
    request = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions",
                                     data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
    start = time.monotonic()
    first = None
    answer = []
    reasoning = []
    finish = None
    usage = {}
    with urllib.request.urlopen(request, timeout=3600) as response:
        for raw in response:
            if not raw.startswith(b"data: "):
                continue
            data = raw[6:].strip()
            if data == b"[DONE]":
                break
            event = json.loads(data)
            if event.get("error"):
                raise RuntimeError(event["error"])
            usage = event.get("usage") or usage
            for choice in event.get("choices", []):
                delta = choice.get("delta") or {}
                reasoning_value = delta.get("reasoning_content")
                if reasoning_value is None:
                    reasoning_value = delta.get("reasoning")
                if isinstance(reasoning_value, str) and reasoning_value:
                    reasoning.append(reasoning_value)
                value = delta.get("content") or ""
                if value:
                    first = first if first is not None else time.monotonic()
                    answer.append(value)
                finish = choice.get("finish_reason") or finish
    elapsed = time.monotonic() - start
    if finish == "error" or not usage:
        raise RuntimeError(f"missing usage or unsuccessful finish: {finish}, {usage}")
    answer_text = "".join(answer)
    reasoning_text = "".join(reasoning)
    response_hash = hashlib.sha256()
    response_hash.update(b"reasoning\0")
    response_hash.update(reasoning_text.encode("utf-8"))
    response_hash.update(b"\0content\0")
    response_hash.update(answer_text.encode("utf-8"))
    return answer_text, {"seconds": elapsed, "ttft_seconds": None if first is None else first - start,
                         "finish": finish, "usage": usage,
                         "reasoning_sha256": hashlib.sha256(reasoning_text.encode("utf-8")).hexdigest(),
                         "response_sha256": response_hash.hexdigest()}


def chat(url, messages, limit, seed):
    return chat_payload(url, completion_payload(messages, limit, seed))


def write_checkpoint(path, payload, answer, result, target):
    response = {
        "text": answer,
        "finish": result["finish"],
        "usage": result["usage"],
        "usage_counts": canonical_usage(result["usage"]),
        "reasoning_sha256": result["reasoning_sha256"],
        "response_sha256": result["response_sha256"],
    }
    artifact = {
        "format": "ds4-mistral-continuation-checkpoint-v1",
        "target_prompt_tokens": target,
        "actual_prompt_tokens": int(result["usage"].get("prompt_tokens", 0)),
        "prompt_sha256": canonical_hash(payload["messages"]),
        "request_sha256": canonical_hash(payload),
        "response_sha256": result["response_sha256"],
        "request": payload,
        "response": response,
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n")
    return artifact


def run_conversation(url, targets, limit, worker, checkpoint_out=None,
                    min_checkpoint_tokens=60000,
                    include_cached_generation=False):
    messages = [{"role": "system", "content": "You are a terse code assistant. Follow the latest user request."}]
    line = 0
    consumed = 0
    # Calibrate actual tokenizer length using a small prefix, then grow the
    # same conversation. Distinct worker IDs avoid cross-request cache hits.
    per_line = 21.0
    for stage, target in enumerate([1024, *targets]):
        count = max(1, int((target - consumed - 80) / per_line))
        source = "\n".join(f"// Worker {worker}; sample {i}\nfunc f{i}(x int) int {{ return (x * {i % 97 + 2} + {i % 53}) % 1009 }}"
                           for i in range(line, line + count))
        line += count
        messages.append({"role": "user", "content": source + "\nReply with a short Go function that returns the sum of two integers."})
        request_limit = 1 if stage < len(targets) else limit
        payload = completion_payload(messages, request_limit, 42 + worker)
        answer, result = chat_payload(url, payload)
        prompt = result["usage"]["prompt_tokens"]
        new = prompt - consumed
        if new > 0:
            per_line = max(1.0, (new - 30) / count)
        consumed = prompt + result["usage"]["completion_tokens"]
        messages.append({"role": "assistant", "content": answer})
        stage_result = {"worker": worker, "target": target, "new_lines": count, **result}
        if checkpoint_out and stage == len(targets):
            if int(result["usage"].get("prompt_tokens", 0)) < min_checkpoint_tokens:
                raise RuntimeError(
                    f"checkpoint prompt has {result['usage'].get('prompt_tokens', 0)} tokens; "
                    f"need at least {min_checkpoint_tokens}")
            checkpoint = write_checkpoint(checkpoint_out, payload, answer, result, target)
            stage_result.update({
                "checkpoint": str(checkpoint_out),
                "prompt_sha256": checkpoint["prompt_sha256"],
                "request_sha256": checkpoint["request_sha256"],
                "response_sha256": checkpoint["response_sha256"],
            })
        print(json.dumps(stage_result), flush=True)
    if checkpoint_out and not include_cached_generation:
        return
    # One short new turn measures cached decode after the final long prefix.
    messages.append({"role": "user", "content": "Write a short Go program with a main function and a helper that sorts 20 integers. Output only the source code."})
    _, result = chat(url, messages, limit, 42 + worker)
    print(json.dumps({"worker": worker, "target": "cached-generation", **result}), flush=True)


def dashboard_stats(url):
    request = urllib.request.Request(url.rstrip("/") + "/dashboard/stats")
    with urllib.request.urlopen(request, timeout=30) as response:
        stats = json.loads(response.read())
    if "kv_hits" not in stats or "kv_bytes_read" not in stats:
        raise RuntimeError("server dashboard does not expose KV disk counters")
    return stats


def cache_hit_log(path, wait_seconds=5.0):
    pattern = re.compile(
        r"kv cache hit text.*?tokens=(\d+).*?text=(\d+) quant=(\d+) "
        r"key=([^ ]+) load=([0-9]+(?:\.[0-9]+)?) ms file=(.*)$")
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            lines = Path(path).read_text(errors="replace").splitlines()
        except FileNotFoundError:
            lines = []
        for line in reversed(lines):
            match = pattern.search(line)
            if match:
                return {
                    "line": line,
                    "tokens": int(match.group(1)),
                    "text_bytes": int(match.group(2)),
                    "quant_bits": int(match.group(3)),
                    "key_kind": match.group(4),
                    "load_ms": float(match.group(5)),
                    "file": match.group(6).strip(),
                }
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.1)


def replay_checkpoint(url, path, server_log, restore_results, min_restored_tokens):
    artifact = json.loads(Path(path).read_text())
    if artifact.get("format") != "ds4-mistral-continuation-checkpoint-v1":
        raise RuntimeError(f"unsupported checkpoint artifact: {path}")
    payload = artifact["request"]
    prompt_hash = canonical_hash(payload["messages"])
    request_hash = canonical_hash(payload)
    prompt_exact = prompt_hash == artifact.get("prompt_sha256")
    request_exact = request_hash == artifact.get("request_sha256")
    if not prompt_exact or not request_exact:
        raise RuntimeError("saved checkpoint request hash does not match its payload")

    before = dashboard_stats(url)
    answer, result = chat_payload(url, payload)
    after = dashboard_stats(url)
    hit = cache_hit_log(server_log)
    expected = artifact["response"]
    hit_delta = int(after["kv_hits"]) - int(before["kv_hits"])
    bytes_delta = int(after["kv_bytes_read"]) - int(before["kv_bytes_read"])
    cache_details = result["usage"].get("prompt_tokens_details", {})
    cached_tokens = int(cache_details.get("cached_tokens", 0))
    cache_write_tokens = int(cache_details.get("cache_write_tokens", 0))
    answer_exact = answer == expected.get("text")
    finish_exact = result["finish"] == expected.get("finish")
    restored_usage_counts = canonical_usage(result["usage"])
    expected_usage_counts = expected.get("usage_counts") or canonical_usage(expected.get("usage", {}))
    usage_exact = restored_usage_counts == expected_usage_counts
    usage_details_equal = result["usage"] == expected.get("usage")
    response_hash = result["response_sha256"]
    reasoning_hash_exact = result["reasoning_sha256"] == expected.get("reasoning_sha256")
    response_hash_exact = response_hash == artifact.get("response_sha256")
    failures = []
    if not answer_exact:
        failures.append("response text changed")
    if not finish_exact:
        failures.append("finish reason changed")
    if not usage_exact:
        failures.append("usage changed")
    if not response_hash_exact:
        failures.append("response hash changed")
    if not reasoning_hash_exact:
        failures.append("streamed reasoning hash changed")
    if hit_delta < 1 or bytes_delta <= 0:
        failures.append("dashboard did not confirm a disk cache hit and bytes read")
    if not hit:
        failures.append("server log did not report disk restore latency")
    elif hit["tokens"] < min_restored_tokens:
        failures.append(f"disk hit restored only {hit['tokens']} tokens; need {min_restored_tokens}")
    cache_details_valid = bool(
        hit and cached_tokens == hit["tokens"] and
        cached_tokens + cache_write_tokens == restored_usage_counts["prompt_tokens"])
    if not cache_details_valid:
        failures.append("prompt cache usage details do not match the disk-hit token count")
    restore = {
        "passed": not failures,
        "failures": failures,
        "prompt_sha256": prompt_hash,
        "request_sha256": request_hash,
        "response_sha256": response_hash,
        "prompt_hash_exact": prompt_exact,
        "request_hash_exact": request_exact,
        "answer_exact": answer_exact,
        "response_hash_exact": response_hash_exact,
        "reasoning_hash_exact": reasoning_hash_exact,
        "finish_exact": finish_exact,
        "usage_exact": usage_exact,
        "usage_details_equal": usage_details_equal,
        "cache_details_valid": cache_details_valid,
        "expected_usage": expected.get("usage"),
        "restored_usage": result["usage"],
        "expected_prompt_cache_details": expected.get("usage", {}).get("prompt_tokens_details"),
        "restored_prompt_cache_details": cache_details,
        "expected_usage_counts": expected_usage_counts,
        "restored_usage_counts": restored_usage_counts,
        "request_seconds": result["seconds"],
        "ttft_seconds": result["ttft_seconds"],
        "kv_hits_delta": hit_delta,
        "kv_bytes_read_delta": bytes_delta,
        "restored_tokens": hit["tokens"] if hit else None,
        "disk_cache_text_bytes": hit["text_bytes"] if hit else None,
        "disk_cache_quant_bits": hit["quant_bits"] if hit else None,
        "disk_cache_key_kind": hit["key_kind"] if hit else None,
        "disk_cache_file": hit["file"] if hit else None,
        "disk_restore_ms": hit["load_ms"] if hit else None,
        "disk_hit_log": hit["line"] if hit else None,
    }
    if restore_results:
        Path(restore_results).parent.mkdir(parents=True, exist_ok=True)
        Path(restore_results).write_text(json.dumps(restore, indent=2) + "\n")
    print(json.dumps({"checkpoint_restore": restore}), flush=True)
    if failures:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--targets", default="16000,64000,128000,240000")
    parser.add_argument("--output", type=int, default=128)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--checkpoint-out", type=Path)
    parser.add_argument("--checkpoint-replay", type=Path)
    parser.add_argument("--include-cached-generation", action="store_true",
                        help="after writing --checkpoint-out, run the live cached-generation follow-up")
    parser.add_argument("--server-log", type=Path)
    parser.add_argument("--restore-results", type=Path)
    parser.add_argument("--min-restored-tokens", type=int, default=60000)
    parser.add_argument("--min-checkpoint-tokens", type=int, default=60000)
    args = parser.parse_args()
    if args.checkpoint_out and args.checkpoint_replay:
        parser.error("checkpoint-out and checkpoint-replay cannot be used together")
    if args.include_cached_generation and not args.checkpoint_out:
        parser.error("include-cached-generation requires --checkpoint-out")
    if args.checkpoint_out and args.concurrency != 1:
        parser.error("checkpoint-out requires concurrency 1")
    if args.checkpoint_replay and (args.concurrency != 1 or not args.server_log):
        parser.error("checkpoint-replay requires concurrency 1 and --server-log")
    if min(args.min_restored_tokens, args.min_checkpoint_tokens) < 1:
        parser.error("minimum checkpoint and restored token counts must be positive")
    if args.checkpoint_replay:
        replay_checkpoint(args.url, args.checkpoint_replay, args.server_log,
                          args.restore_results, args.min_restored_tokens)
        return
    targets = [int(x) for x in args.targets.split(",")]
    if not targets or targets != sorted(set(targets)) or targets[0] <= 1024 or args.concurrency < 1:
        parser.error("targets must be unique and increasing above 1024; concurrency must be positive")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        jobs = [pool.submit(run_conversation, args.url, targets, args.output, i,
                            args.checkpoint_out, args.min_checkpoint_tokens,
                            args.include_cached_generation)
                for i in range(args.concurrency)]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
