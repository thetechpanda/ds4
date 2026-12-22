#!/usr/bin/env python3
"""Compare Mistral 5 `think:false` chat behavior before and after #1472.

The driver sends seven fixed greedy requests to each server binary: four
ordinary turns, a completed tool-history turn, and buffered/streamed tool
calls. It records all replies and traces; candidate checks require no exposed
reasoning and valid tool calls for the two call cases.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any


MARKER_NAME = ".ds4-mistral-nothink-ab-owned"
MARKER_BYTES = b"bench-mistral-nothink-ab.py benchmark directory v1\n"


def under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def prepare_work_dir(requested: Path | None) -> Path:
    temp_roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve()}
    if requested is None:
        root = Path(tempfile.mkdtemp(prefix="ds4-m5-nothink-ab-")).resolve()
    else:
        if requested.is_symlink():
            raise ValueError(f"work directory must not be a symlink: {requested}")
        root = requested.expanduser().resolve()
        if not any(under(root, base) for base in temp_roots):
            raise ValueError(f"work directory must be under the system temporary area: {root}")
        if root.exists():
            if not root.is_dir() or any(root.iterdir()):
                raise ValueError(f"work directory must be a new or empty directory: {root}")
        else:
            root.mkdir(parents=True, exist_ok=False)
    with (root / MARKER_NAME).open("xb") as fp:
        fp.write(MARKER_BYTES)
    return root


def remove_owned_work_dir(root: Path) -> None:
    resolved = root.resolve()
    temp_roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve()}
    marker = root / MARKER_NAME
    if root.is_symlink() or not any(under(resolved, base) for base in temp_roots):
        raise RuntimeError(f"refusing cleanup outside the temporary area: {root}")
    if marker.is_symlink() or not marker.is_file() or marker.read_bytes() != MARKER_BYTES:
        raise RuntimeError(f"refusing cleanup without the benchmark ownership marker: {root}")
    shutil.rmtree(root)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_ready(proc: subprocess.Popen[bytes], log_path: Path, timeout: float) -> None:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise RuntimeError(
                f"server exited with {proc.returncode}; see {log_path}\n"
                + log_path.read_text(encoding="utf-8", errors="replace")[-5000:])
        if log_path.exists() and "listening on" in log_path.read_text(
                encoding="utf-8", errors="replace"):
            return
        time.sleep(0.1)
    raise TimeoutError(f"server did not become ready; see {log_path}")


def start_server(binary: Path, model: Path, ctx: int, label: str,
                 root: Path, startup_timeout: float):
    port = free_port()
    log_path = root / f"{label}.log"
    trace_path = root / f"{label}.trace"
    lock_path = root / f"{label}.lock"
    command = [str(binary), "-m", str(model), "--host", "127.0.0.1",
               "--port", str(port), "--ctx", str(ctx), "--trace", str(trace_path)]
    env = os.environ.copy()
    env["DS4_LOCK_FILE"] = str(lock_path)
    env["DS4_M5_PREFILL_BATCH"] = "0"
    log = log_path.open("wb")
    proc = subprocess.Popen(command, cwd=binary.parent, stdout=log,
                            stderr=subprocess.STDOUT, env=env)
    try:
        wait_ready(proc, log_path, startup_timeout)
    except Exception:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
        log.close()
        raise
    return proc, log, port, log_path, trace_path, command


def stop_server(proc: subprocess.Popen[bytes], log) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
    log.close()


def weather_tool() -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": "lookup_weather",
            "description": "Look up weather for one city on one date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"},
                    "date": {"type": "string"},
                },
                "required": ["city", "date"],
                "additionalProperties": False,
            },
        },
    }


def make_cases(model_name: str) -> list[dict[str, Any]]:
    schema = [weather_tool()]
    cases = [
        {
            "name": "arithmetic_buffered",
            "stream": False,
            "messages": [{"role": "user", "content":
                          "What is 19 plus 23? Reply with only the integer."}],
        },
        {
            "name": "translation_streamed",
            "stream": True,
            "messages": [{"role": "user", "content":
                          "Translate ‘The train leaves at noon’ into French. Give one sentence."}],
        },
        {
            "name": "format_buffered",
            "stream": False,
            "messages": [{"role": "user", "content":
                          "Return exactly this JSON shape with values: {\"ok\":true,\"count\":3}."}],
        },
        {
            "name": "concise_streamed",
            "stream": True,
            "messages": [{"role": "user", "content":
                          "In one short sentence, say why plants need sunlight."}],
        },
        {
            "name": "tool_history_buffered",
            "stream": False,
            "tools": schema,
            "messages": [
                {"role": "user", "content":
                 "Use lookup_weather for the weather in Melbourne on 2026-12-22."},
                {"role": "assistant", "content": "", "tool_calls": [{
                    "id": "call_previous_weather", "type": "function",
                    "function": {"name": "lookup_weather",
                                 "arguments": "{\"city\":\"Melbourne\",\"date\":\"2026-12-22\"}"},
                }]},
                {"role": "tool", "tool_call_id": "call_previous_weather",
                 "name": "lookup_weather",
                 "content": "Melbourne, 2026-12-22: 22 C and clear."},
                {"role": "user", "content":
                 "Summarize the returned weather in one sentence."},
            ],
        },
        {
            "name": "tool_buffered",
            "stream": False,
            "tools": schema,
            "messages": [{"role": "user", "content":
                          "Call lookup_weather exactly once for Paris on 2026-12-22. "
                          "Return no prose; use city Paris and that exact date."}],
            "expect_tool": True,
        },
        {
            "name": "tool_streamed",
            "stream": True,
            "tools": schema,
            "messages": [{"role": "user", "content":
                          "Call lookup_weather exactly once for Tokyo on 2026-12-23. "
                          "Return no prose; use city Tokyo and that exact date."}],
            "expect_tool": True,
        },
    ]
    for index, case in enumerate(cases, start=1):
        case["request"] = {
            "model": model_name,
            "messages": case["messages"],
            "temperature": 0,
            "seed": 1472 + index,
            "max_tokens": 96,
            "think": False,
            "reasoning_effort": "none",
            "stream": case["stream"],
        }
        if case.get("tools"):
            case["request"]["tools"] = case["tools"]
        if case["stream"]:
            case["request"]["stream_options"] = {"include_usage": True}
    return cases


def append_tool_delta(merged: dict[int, dict[str, Any]], delta: list[dict[str, Any]]) -> None:
    for item in delta:
        index = int(item.get("index", 0))
        tool = merged.setdefault(index, {
            "id": "", "type": "function",
            "function": {"name": "", "arguments": ""},
        })
        if item.get("id"):
            tool["id"] = item["id"]
        function = item.get("function") or {}
        if function.get("name"):
            tool["function"]["name"] += function["name"]
        if function.get("arguments"):
            tool["function"]["arguments"] += function["arguments"]


def read_sse(response) -> dict[str, Any]:
    content: list[str] = []
    reasoning: list[str] = []
    tools: dict[int, dict[str, Any]] = {}
    usage = None
    finish = ""
    raw_events = []
    saw_done = False
    for raw_line in response:
        line = raw_line.decode("utf-8", errors="replace").strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            saw_done = True
            break
        event = json.loads(data)
        raw_events.append(event)
        if event.get("usage") is not None:
            usage = event["usage"]
        for choice in event.get("choices", []):
            if choice.get("finish_reason") is not None:
                finish = choice["finish_reason"]
            delta = choice.get("delta") or {}
            if delta.get("content") is not None:
                content.append(delta["content"])
            if delta.get("reasoning_content") is not None:
                reasoning.append(delta["reasoning_content"])
            if delta.get("tool_calls"):
                append_tool_delta(tools, delta["tool_calls"])
    return {
        "content": "".join(content),
        "reasoning_content": "".join(reasoning),
        "tool_calls": [tools[index] for index in sorted(tools)],
        "finish_reason": finish,
        "usage": usage,
        "saw_done": saw_done,
        "raw_events": raw_events,
    }


def send_request(port: int, body: dict[str, Any], timeout: float) -> tuple[dict[str, Any], float]:
    payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Connection": "close"},
        method="POST",
    )
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if body["stream"]:
            result = read_sse(response)
        else:
            raw = json.loads(response.read())
            choice = raw["choices"][0]
            message = choice.get("message") or {}
            result = {
                "content": message.get("content") or "",
                "reasoning_content": message.get("reasoning_content") or "",
                "tool_calls": message.get("tool_calls") or [],
                "finish_reason": choice.get("finish_reason") or "",
                "usage": raw.get("usage"),
                "raw_response": raw,
            }
    return result, time.monotonic() - started


def run_binary(label: str, binary: Path, model: Path, model_name: str,
               ctx: int, root: Path, cases: list[dict[str, Any]],
               startup_timeout: float, request_timeout: float) -> dict[str, Any]:
    proc, log, port, log_path, trace_path, command = start_server(
        binary, model, ctx, label, root, startup_timeout)
    print(f"{label}_server=" + " ".join(command))
    outcomes = []
    try:
        for index, case in enumerate(cases, start=1):
            request = case["request"]
            request_path = root / f"{label}-request-{index:02d}-{case['name']}.json"
            request_bytes = json.dumps(request, ensure_ascii=False, indent=2).encode("utf-8")
            request_path.write_bytes(request_bytes)
            try:
                result, elapsed = send_request(port, request, request_timeout)
                error = None
            except Exception as exc:
                result, elapsed = {}, 0.0
                error = f"{type(exc).__name__}: {exc}"
            reasoning = result.get("reasoning_content", "")
            outcome = {
                "name": case["name"],
                "stream": case["stream"],
                "request_file": str(request_path),
                "request_sha256": hashlib.sha256(request_bytes).hexdigest(),
                "elapsed_seconds": elapsed,
                "error": error,
                "reasoning_bytes": len(reasoning.encode("utf-8")),
                "has_reasoning": bool(reasoning),
                "contains_think_markers": "[THINK]" in result.get("content", "") or
                                           "[/THINK]" in result.get("content", ""),
                "content": result.get("content", ""),
                "reasoning_content": reasoning,
                "finish_reason": result.get("finish_reason", ""),
                "tool_calls": result.get("tool_calls", []),
                "usage": result.get("usage"),
                "saw_done": result.get("saw_done"),
                "raw_response": result.get("raw_response"),
                "raw_events": result.get("raw_events"),
            }
            outcomes.append(outcome)
            print(f"{label} {index}/7 {case['name']} stream={case['stream']} "
                  f"reasoning_bytes={outcome['reasoning_bytes']} "
                  f"finish={outcome['finish_reason']!r} calls={len(outcome['tool_calls'])} "
                  f"time={elapsed:.3f}s" + (f" error={error}" if error else ""))
    finally:
        stop_server(proc, log)
    return {
        "binary": str(binary),
        "server_command": command,
        "server_log": str(log_path),
        "server_trace": str(trace_path),
        "outcomes": outcomes,
    }


def candidate_failures(outcomes: list[dict[str, Any]], cases: list[dict[str, Any]]) -> list[str]:
    failures = []
    for outcome, case in zip(outcomes, cases):
        name = outcome["name"]
        if outcome["error"]:
            failures.append(f"{name}: request failed: {outcome['error']}")
            continue
        if outcome["reasoning_bytes"]:
            failures.append(f"{name}: exposed {outcome['reasoning_bytes']} reasoning bytes")
        if outcome["contains_think_markers"]:
            failures.append(f"{name}: response content contains Mistral think markers")
        if case.get("expect_tool"):
            calls = outcome["tool_calls"]
            if len(calls) != 1:
                failures.append(f"{name}: expected one tool call, got {len(calls)}")
                continue
            call = calls[0]
            function = call.get("function") or {}
            if function.get("name") != "lookup_weather":
                failures.append(f"{name}: unexpected tool name {function.get('name')!r}")
            try:
                arguments = json.loads(function.get("arguments", ""))
            except (TypeError, json.JSONDecodeError):
                failures.append(f"{name}: invalid tool arguments {function.get('arguments')!r}")
            else:
                expected_city = "Paris" if name == "tool_buffered" else "Tokyo"
                expected_date = "2026-12-22" if name == "tool_buffered" else "2026-12-23"
                if arguments != {"city": expected_city, "date": expected_date}:
                    failures.append(f"{name}: unexpected arguments {arguments!r}")
        elif not outcome["content"] and not outcome["tool_calls"]:
            failures.append(f"{name}: response had no content or tool call")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("--control-server", type=Path, required=True,
                        help="server built before the #1472 prompt-closure change")
    parser.add_argument("--candidate-server", type=Path, required=True,
                        help="server built with the #1472 prompt-closure change")
    parser.add_argument("--model-name", default="mistral-5-nano-chat")
    parser.add_argument("--ctx", type=int, default=32768)
    parser.add_argument("--startup-timeout", type=float, default=1800)
    parser.add_argument("--request-timeout", type=float, default=1800)
    parser.add_argument("--work-dir", type=Path,
                        help="new or empty directory under the system temporary area")
    parser.add_argument("--cleanup", action="store_true",
                        help="remove the marked benchmark directory after a successful run")
    args = parser.parse_args()

    model = args.model.resolve()
    control = args.control_server.resolve()
    candidate = args.candidate_server.resolve()
    if not model.is_file():
        parser.error(f"model file not found: {model}")
    for binary in (control, candidate):
        if not binary.is_file() or not os.access(binary, os.X_OK):
            parser.error(f"server executable not found: {binary}")
    if args.ctx <= 0:
        parser.error("context must be positive")
    try:
        root = prepare_work_dir(args.work_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    cases = make_cases(args.model_name)
    print(f"work_dir={root}")
    print(f"model={model}\ncontrol={control}\ncandidate={candidate}\nctx={args.ctx}")
    control_run = run_binary("control", control, model, args.model_name, args.ctx,
                             root, cases, args.startup_timeout, args.request_timeout)
    candidate_run = run_binary("candidate", candidate, model, args.model_name, args.ctx,
                               root, cases, args.startup_timeout, args.request_timeout)
    failures = candidate_failures(candidate_run["outcomes"], cases)
    for control_outcome, candidate_outcome in zip(control_run["outcomes"],
                                                   candidate_run["outcomes"]):
        control_outcome["candidate_same_visible_content"] = (
            control_outcome.get("content") == candidate_outcome.get("content"))
        control_outcome["candidate_same_tool_calls"] = (
            control_outcome.get("tool_calls") == candidate_outcome.get("tool_calls"))

    report = {
        "model": str(model),
        "model_name": args.model_name,
        "context": args.ctx,
        "think": False,
        "reasoning_effort": "none",
        "prompt_count": len(cases),
        "cases": [{"name": c["name"], "stream": c["stream"],
                   "expect_tool": bool(c.get("expect_tool"))} for c in cases],
        "control": control_run,
        "candidate": candidate_run,
        "candidate_failures": failures,
        "candidate_passed": not failures,
    }
    report_path = root / "result.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"candidate_passed={not failures} report_json={report_path}")
    for failure in failures:
        print(f"FAIL: {failure}")
    if args.cleanup and not failures:
        remove_owned_work_dir(root)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
