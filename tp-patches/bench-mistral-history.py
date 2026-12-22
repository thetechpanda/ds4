#!/usr/bin/env python3
"""Benchmark deterministic Mistral 5 repeated edits or staggered mixed arrivals.

Run this against a server that has already been started with DS4_M5_MTP_LOOKUP
set to either 0 or 1. Save each run with --results; pass the baseline file to
--compare on the candidate run to check exact response equality and report the
aggregate throughput ratio.
"""
import argparse
import concurrent.futures
import json
import statistics
import time
import urllib.request
from pathlib import Path


EDIT_REQUEST = (
    "Edit this Go function so it returns the sum of its arguments. "
    "Keep the signature and output only the source code.\n\n"
    "package main\n\n"
    "func add(a, b int) int {\n"
    "    return 0\n"
    "}\n"
)


def make_prompt(worker, long_lines):
    if not long_lines:
        return EDIT_REQUEST
    project_notes = "\n".join(
        f"// project note {i:04d}: keep public APIs stable and preserve existing callers."
        for i in range(long_lines)
    )
    return f"Project notes for worker {worker}:\n{project_notes}\n\n{EDIT_REQUEST}"


def chat(url, model, messages, limit, seed, timeout):
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": limit,
        "temperature": 0,
        "seed": seed,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    request = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.monotonic()
    first = None
    answer = []
    reasoning = []
    finish = None
    usage = {}
    with urllib.request.urlopen(request, timeout=timeout) as response:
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
                value = delta.get("content") or ""
                thought = delta.get("reasoning_content") or ""
                if thought:
                    if first is None:
                        first = time.monotonic()
                    reasoning.append(thought)
                if value:
                    if first is None:
                        first = time.monotonic()
                    answer.append(value)
                finish = choice.get("finish_reason") or finish
    ended = time.monotonic()
    if not usage or finish not in ("stop", "length"):
        raise RuntimeError(f"missing usage or unsuccessful finish: {finish}, {usage}")
    return "".join(answer), {
        "reasoning": "".join(reasoning),
        "seconds": ended - started,
        "ttft_seconds": None if first is None else first - started,
        "finish": finish,
        "prompt_tokens": int(usage.get("prompt_tokens", 0)),
        "completion_tokens": int(usage.get("completion_tokens", 0)),
    }


def run_worker(args, worker):
    if args.mode == "staggered":
        time.sleep(args.stagger_ms * worker / 1000.0)
        long_worker = worker % 2 == 1
        long_lines = args.long_lines if long_worker else args.short_lines
        output_limit = args.long_output if long_worker else args.short_output
        prompt_class = "long" if long_worker else "short"
    else:
        long_lines = 0
        output_limit = args.output
        prompt_class = "repeat"

    prompt = make_prompt(worker, long_lines)
    messages = [{"role": "system", "content": "You are a concise code editor. Follow the edit request exactly."}]
    turns = []
    worker_started = time.monotonic()
    for turn in range(args.turns):
        messages.append({"role": "user", "content": prompt})
        answer, metrics = chat(
            args.url,
            args.model,
            messages,
            output_limit,
            args.seed + worker,
            args.timeout,
        )
        messages.append({"role": "assistant", "content": answer})
        turns.append({
            "worker": worker,
            "turn": turn,
            "prompt_class": prompt_class,
            "output_limit": output_limit,
            "answer": answer,
            **metrics,
        })
    return {"worker": worker, "turns": turns, "seconds": time.monotonic() - worker_started}


def reference_mismatches(reference, current):
    mismatch = []
    ref_config = reference.get("config", {})
    cur_config = current.get("config", {})
    fields = ("mode", "concurrency", "turns", "seed", "output", "short_output", "long_output",
              "short_lines", "long_lines", "stagger_ms", "model")
    for field in fields:
        if ref_config.get(field) != cur_config.get(field):
            mismatch.append(f"config {field}: {ref_config.get(field)!r} != {cur_config.get(field)!r}")
    ref_turns = {
        (item["worker"], item["turn"]): item
        for worker in reference.get("workers", []) for item in worker.get("turns", [])
    }
    cur_turns = {
        (item["worker"], item["turn"]): item
        for worker in current.get("workers", []) for item in worker.get("turns", [])
    }
    if ref_turns.keys() != cur_turns.keys():
        mismatch.append("worker/turn sets differ")
    for key in sorted(ref_turns.keys() & cur_turns.keys()):
        old, new = ref_turns[key], cur_turns[key]
        if old["answer"] != new["answer"] or old.get("reasoning") != new.get("reasoning"):
            mismatch.append(f"worker {key[0]} turn {key[1]} response differs")
        if (old["finish"] != new["finish"] or
                old["prompt_tokens"] != new["prompt_tokens"] or
                old["completion_tokens"] != new["completion_tokens"]):
            mismatch.append(f"worker {key[0]} turn {key[1]} token usage or finish boundary differs")
    return mismatch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--model", default="mistral-5-nano-chat")
    parser.add_argument("--mode", choices=("repeat", "staggered"), default="repeat")
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--turns", type=int, default=8)
    parser.add_argument("--output", type=int, default=128)
    parser.add_argument("--short-output", type=int, default=32)
    parser.add_argument("--long-output", type=int, default=128)
    parser.add_argument("--short-lines", type=int, default=4)
    parser.add_argument("--long-lines", type=int, default=128)
    parser.add_argument("--stagger-ms", type=int, default=250)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--label", default="")
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    if args.concurrency < 1 or args.turns < 1:
        parser.error("concurrency and turns must be positive")
    if min(args.output, args.short_output, args.long_output) < 2:
        parser.error("all output limits must be at least 2 to exercise speculation")
    if min(args.short_lines, args.long_lines, args.stagger_ms) < 0:
        parser.error("line counts and stagger must be non-negative")
    if args.mode == "staggered" and args.long_lines <= args.short_lines:
        parser.error("staggered mode requires long-lines > short-lines")

    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(run_worker, args, worker) for worker in range(args.concurrency)]
        workers = [future.result() for future in futures]
    elapsed = time.monotonic() - started
    turns = [turn for worker in workers for turn in worker["turns"]]
    completion_tokens = sum(turn["completion_tokens"] for turn in turns)
    ttfts = [turn["ttft_seconds"] for turn in turns if turn["ttft_seconds"] is not None]
    metrics = {
        "wall_seconds": elapsed,
        "requests": len(turns),
        "completion_tokens": completion_tokens,
        "aggregate_tokens_per_second": completion_tokens / elapsed if elapsed > 0 else 0.0,
        "mean_ttft_seconds": statistics.mean(ttfts) if ttfts else None,
        "mean_request_seconds": statistics.mean(turn["seconds"] for turn in turns) if turns else 0.0,
    }
    result = {
        "config": {
            "mode": args.mode,
            "concurrency": args.concurrency,
            "turns": args.turns,
            "seed": args.seed,
            "output": args.output,
            "short_output": args.short_output,
            "long_output": args.long_output,
            "short_lines": args.short_lines,
            "long_lines": args.long_lines,
            "stagger_ms": args.stagger_ms,
            "model": args.model,
            "label": args.label,
        },
        "metrics": metrics,
        "workers": workers,
    }
    if args.results:
        args.results.parent.mkdir(parents=True, exist_ok=True)
        args.results.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"metrics": metrics, "results": str(args.results) if args.results else None}))

    if args.compare:
        reference = json.loads(args.compare.read_text())
        mismatch = reference_mismatches(reference, result)
        baseline_tps = reference.get("metrics", {}).get("aggregate_tokens_per_second", 0.0)
        ratio = metrics["aggregate_tokens_per_second"] / baseline_tps if baseline_tps else None
        comparison = {"exact_outputs": not mismatch, "mismatches": mismatch,
                      "throughput_ratio": ratio, "baseline_tps": baseline_tps,
                      "candidate_tps": metrics["aggregate_tokens_per_second"]}
        print(json.dumps({"comparison": comparison}))
        if mismatch:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
