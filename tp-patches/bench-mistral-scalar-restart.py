#!/usr/bin/env python3
"""A/B scalar Mistral 5 continued checkpoints across server restarts."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from collections import deque
from pathlib import Path


OWNERSHIP_MARKER = ".ds4-m5-scalar-kv-restart-owned"
OWNERSHIP_CONTENT = b"ds4_m5_scalar_kv_restart.py benchmark directory v1\n"


def _is_under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def prepare_work_dir(requested: Path | None) -> Path:
    temp_roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve()}
    if requested is None:
        root = Path(tempfile.mkdtemp(prefix="ds4-m5-scalar-ab-")).resolve()
    else:
        if requested.is_symlink():
            raise ValueError(f"work directory must not be a symlink: {requested}")
        root = requested.expanduser().resolve()
        if not any(_is_under(root, temp_root) for temp_root in temp_roots):
            raise ValueError(f"work directory must be under the system temporary area: {root}")
        if root.exists():
            if not root.is_dir():
                raise ValueError(f"work directory is not a directory: {root}")
            if any(root.iterdir()):
                raise ValueError(f"work directory must be empty before the run: {root}")
        else:
            root.mkdir(parents=True, exist_ok=False)

    marker = root / OWNERSHIP_MARKER
    try:
        with marker.open("xb") as fp:
            fp.write(OWNERSHIP_CONTENT)
    except FileExistsError as exc:
        raise ValueError(f"work directory already has an ownership marker: {root}") from exc
    return root


def remove_owned_work_dir(root: Path) -> None:
    resolved = root.resolve()
    temp_roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve()}
    if root.is_symlink() or not any(_is_under(resolved, temp_root) for temp_root in temp_roots):
        raise RuntimeError(f"refusing cleanup outside the temporary area: {root}")
    marker = root / OWNERSHIP_MARKER
    if marker.is_symlink() or not marker.is_file() or marker.read_bytes() != OWNERSHIP_CONTENT:
        raise RuntimeError(f"refusing cleanup without this benchmark's ownership marker: {root}")
    shutil.rmtree(root)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class LogTail:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.offset = 0
        self.pending: deque[str] = deque()
        self.fragment = ""

    def wait(self, pattern: str, timeout: float) -> str:
        end = time.monotonic() + timeout
        compiled = re.compile(pattern)
        while time.monotonic() < end:
            for index, line in enumerate(self.pending):
                if compiled.search(line):
                    for _ in range(index + 1):
                        self.pending.popleft()
                    return line
            if self.path.exists():
                with self.path.open("r", encoding="utf-8", errors="replace") as fp:
                    fp.seek(self.offset)
                    data = fp.read()
                    self.offset = fp.tell()
                if data:
                    lines = (self.fragment + data).splitlines(keepends=True)
                    self.fragment = ""
                    if lines and not lines[-1].endswith(("\n", "\r")):
                        self.fragment = lines.pop()
                    self.pending.extend(line.rstrip("\r\n") for line in lines)
            time.sleep(0.05)
        raise TimeoutError(f"timed out waiting for /{pattern}/ in {self.path}")


def server_start(binary: Path, model: Path, ctx: int, log_path: Path,
                 lock_path: Path, trace_path: Path, kv_dir: Path | None,
                 timeout: float, interval: int):
    port = free_port()
    cmd = [str(binary), "-m", str(model), "--host", "127.0.0.1",
           "--port", str(port), "--ctx", str(ctx), "--trace", str(trace_path)]
    if kv_dir is not None:
        cmd += [
            "--kv-disk-dir", str(kv_dir),
            "--kv-disk-space-mb", "8192",
            "--kv-cache-min-tokens", str(interval),
            "--kv-cache-cold-max-tokens", "0",
            "--kv-cache-continued-interval-tokens", str(interval),
            "--kv-cache-boundary-trim-tokens", "0",
            "--kv-cache-boundary-align-tokens", "1",
        ]
    env = os.environ.copy()
    env["DS4_M5_PREFILL_BATCH"] = "0"
    env["DS4_LOCK_FILE"] = str(lock_path)
    log = log_path.open("w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=binary.parent, stdout=log,
                            stderr=subprocess.STDOUT, env=env, text=True)
    tail = LogTail(log_path)
    try:
        tail.wait(r"listening on", timeout)
    except Exception:
        proc.terminate()
        proc.wait(timeout=10)
        log.close()
        raise
    return proc, log, tail, port, cmd


def server_stop(proc: subprocess.Popen, log, *, graceful: bool = True) -> None:
    if proc.poll() is None:
        if graceful:
            proc.terminate()
        else:
            # The continued file is already published. Avoid a shutdown save
            # that could mask a failed continued checkpoint in the control.
            proc.kill()
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
    log.close()


def body_for(model_name: str, prompt: str) -> bytes:
    body = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 8,
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()


def complete(port: int, payload: bytes, timeout: float) -> tuple[dict, float]:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Connection": "close"},
        method="POST",
    )
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as response:
        result = json.loads(response.read())
    return result, time.monotonic() - started


def interrupt_at_frontier(port: int, payload: bytes, tail: LogTail,
                          trace_tail: LogTail, frontier: int, settle_ms: int,
                          timeout: float) -> tuple[int, str, str, bool]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    conn.request("POST", "/v1/chat/completions", body=payload,
                 headers={"Content-Type": "application/json", "Connection": "close"})
    progress_line = ""
    progress_tokens = 0
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        line = tail.wait(r"prefill chunk \d+/\d+.*chunk=", end - time.monotonic())
        match = re.search(r"prefill chunk (\d+)/(\d+)", line)
        # The first real prefill_chunk callback is logged with chunk=0.00
        # because there is no previous callback from which to calculate a
        # rate. Display-only callbacks are filtered in server_progress_cb and
        # do not reach this log format as durable chunk events.
        if match and int(match.group(1)) >= frontier:
            progress_line = line
            progress_tokens = int(match.group(1))
            break
    if not progress_line:
        conn.close()
        raise TimeoutError(f"no completed prefill progress reached {frontier} tokens")

    # Close shortly after observing durable progress. The prefill callback
    # performs its continued-store attempt synchronously, so trace cancellation
    # below confirms that callback and the backend-safe stop have both finished.
    time.sleep(max(0, settle_ms) / 1000.0)
    conn.close()
    try:
        cancel_trace = trace_tail.wait(r"cancelled during prefill", timeout)
    except TimeoutError:
        cancel_trace = ""
    disconnected = bool(cancel_trace)
    return progress_tokens, progress_line, cancel_trace, disconnected


def prompt_text(records: int) -> str:
    rows = [
        f"Archive record {i:05d}: the north station reported steady rain, "
        "routine maintenance, and ordinary shipping traffic."
        for i in range(records)
    ]
    return "Use this deterministic archive for a short summary.\n" + "\n".join(rows)


def canonical(result: dict) -> tuple[str, str, int, int, int]:
    choice = result["choices"][0]
    usage = result["usage"]
    return (
        choice["message"].get("content", ""),
        choice.get("finish_reason", ""),
        int(usage["prompt_tokens"]),
        int(usage["completion_tokens"]),
        int(usage["total_tokens"]),
    )


def parse_hit_tokens(log_path: Path) -> tuple[int, str]:
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    lines = re.findall(r"^.*kv cache hit text .*tokens=(\d+).*$", log, flags=re.MULTILINE)
    if not lines:
        return 0, ""
    hit_lines = re.findall(r"^.*kv cache hit text .*tokens=\d+.*$", log, flags=re.MULTILINE)
    return max(map(int, lines)), hit_lines[-1]


def run_interrupted_replay(label: str, binary: Path, model: Path, ctx: int,
                           payload: bytes, root: Path, interval: int,
                           timeout: float, frontier: int, settle_ms: int) -> dict:
    cache_dir = root / f"{label}-kv"
    cache_dir.mkdir()
    interrupted_log = root / f"{label}-interrupted.log"
    interrupted_trace = root / f"{label}-interrupted.trace"
    proc, log, tail, port, cmd = server_start(
        binary, model, ctx, interrupted_log, root / f"{label}-interrupted.lock",
        interrupted_trace, cache_dir, timeout, interval)
    print(f"{label}_interrupt_server=" + " ".join(cmd))
    try:
        progress_tokens, progress_line, cancel_trace_line, cancel_observed = interrupt_at_frontier(
            port, payload, tail, LogTail(interrupted_trace), frontier,
            settle_ms, timeout)
    finally:
        server_stop(proc, log, graceful=False)
    if not cancel_observed:
        raise RuntimeError(
            f"{label} prefill cancellation was not observed in the trace after closing the request")

    interrupted_text = interrupted_log.read_text(encoding="utf-8", errors="replace")
    store_matches = re.findall(r"kv cache stored tokens=(\d+).*reason=continued", interrupted_text)
    stored_tokens = max(map(int, store_matches)) if store_matches else 0
    outcome_lines = re.findall(
        r"^.*kv cache (?:stored tokens=.*reason=continued|store failed \(continued\)|"
        r"skipped tokens=.*reason=continued).*$", interrupted_text, flags=re.MULTILINE)
    outcome_line = outcome_lines[-1] if outcome_lines else "no continued-store outcome logged"
    progress_lines = re.findall(
        r"^.*prefill chunk (\d+)/(\d+).*chunk=([0-9.]+) t/s.*$",
        interrupted_text, flags=re.MULTILINE)
    completed_progress = [int(current) for current, _total, _rate in progress_lines]
    last_progress_tokens = completed_progress[-1] if completed_progress else 0
    cache_files = sorted(str(path) for path in cache_dir.glob("*.kv"))

    restore_log = root / f"{label}-restored.log"
    restore_trace = root / f"{label}-restored.trace"
    proc, log, _tail, port, cmd = server_start(
        binary, model, ctx, restore_log, root / f"{label}-restored.lock",
        restore_trace, cache_dir, timeout, interval)
    print(f"{label}_restore_server=" + " ".join(cmd))
    try:
        restored, restored_s = complete(port, payload, timeout)
    finally:
        server_stop(proc, log)
    hit_tokens, hit_line = parse_hit_tokens(restore_log)
    return {
        "binary": str(binary),
        "cache_dir": str(cache_dir),
        "interrupted_progress_tokens": progress_tokens,
        "interrupted_progress_log": progress_line,
        "post_frontier_settle_ms": settle_ms,
        "last_logged_completed_frontier": last_progress_tokens,
        "continued_store_outcome": outcome_line,
        "continued_store_tokens": stored_tokens,
        "client_disconnect_observed": cancel_observed,
        "interrupted_trace": str(interrupted_trace),
        "interrupted_trace_cancel": cancel_trace_line,
        "cache_files_after_interrupt": cache_files,
        "restored_cache_hit_tokens": hit_tokens,
        "restored_replayed_suffix_tokens": max(0, int(restored["usage"]["prompt_tokens"]) - hit_tokens),
        "restore_seconds": restored_s,
        "restore_hit_log": hit_line,
        "response": restored,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("--control-server", type=Path, required=True,
                        help="pre-fix scalar server binary")
    parser.add_argument("--candidate-server", type=Path, required=True,
                        help="server binary with continued-frontier fix")
    parser.add_argument("--model-name", default="mistral-5-nano-chat")
    parser.add_argument("--ctx", type=int, default=32768)
    parser.add_argument("--records", type=int, default=768)
    parser.add_argument("--interval", type=int, default=2048)
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--frontier", type=int, default=2048)
    parser.add_argument("--settle-ms", type=int, default=100,
                        help="bounded delay after the first completed frontier before closing the client")
    parser.add_argument("--work-dir", type=Path,
                        help="new or empty directory under the system temporary area")
    parser.add_argument("--cleanup", action="store_true",
                        help="remove logs, caches, and result JSON after a successful run")
    args = parser.parse_args()

    control = args.control_server.resolve()
    candidate = args.candidate_server.resolve()
    model = args.model.resolve()
    for binary in (control, candidate):
        if not binary.is_file() or not os.access(binary, os.X_OK):
            parser.error(f"server executable not found: {binary}")
    if not model.is_file():
        parser.error(f"model file not found: {model}")
    if args.interval <= 0 or args.frontier <= 0 or args.settle_ms < 0:
        parser.error("interval/frontier must be positive and settle-ms must be nonnegative")

    prompt = prompt_text(args.records)
    payload = body_for(args.model_name, prompt)
    try:
        root = prepare_work_dir(args.work_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    request_path = root / "request-body.json"
    request_path.write_bytes(payload)
    print(f"work_dir={root}")
    print(f"prompt_chars={len(prompt)} records={args.records} ctx={args.ctx}")
    print(f"control={control}\ncandidate={candidate}\ninterval={args.interval} frontier={args.frontier}")

    # Cold reference uses the candidate binary with disk caching disabled.
    p, log, tail, port, cmd = server_start(
        candidate, model, args.ctx, root / "baseline.log", root / "baseline.lock",
        root / "baseline.trace", None, args.timeout, args.interval)
    print("baseline_server=" + " ".join(cmd))
    try:
        baseline, baseline_s = complete(port, payload, args.timeout)
    finally:
        server_stop(p, log)

    control_run = run_interrupted_replay(
        "control", control, model, args.ctx, payload, root, args.interval,
        args.timeout, args.frontier, args.settle_ms)
    candidate_run = run_interrupted_replay(
        "candidate", candidate, model, args.ctx, payload, root, args.interval,
        args.timeout, args.frontier, args.settle_ms)
    if control_run["interrupted_progress_tokens"] != candidate_run["interrupted_progress_tokens"]:
        raise RuntimeError(
            "control/candidate canceled at different completed prefill frontiers: "
            f"{control_run['interrupted_progress_tokens']} vs "
            f"{candidate_run['interrupted_progress_tokens']}"
        )
    if control_run["last_logged_completed_frontier"] != candidate_run["last_logged_completed_frontier"]:
        raise RuntimeError(
            "control/candidate canceled at different last logged completed frontiers: "
            f"{control_run['last_logged_completed_frontier']} vs "
            f"{candidate_run['last_logged_completed_frontier']}"
        )

    expected = canonical(baseline)
    for label, result in (("control", control_run), ("candidate", candidate_run)):
        result["exact_against_cold_baseline"] = canonical(result["response"]) == expected
        if not result["exact_against_cold_baseline"]:
            raise RuntimeError(f"{label} cold/restart response mismatch")
    if candidate_run["continued_store_tokens"] < args.frontier:
        raise RuntimeError("candidate did not persist a continued checkpoint at the requested frontier")
    if candidate_run["restored_cache_hit_tokens"] < candidate_run["continued_store_tokens"]:
        raise RuntimeError("candidate restart did not load its interrupted-prefill checkpoint")

    report = {
        "model": str(model),
        "model_name": args.model_name,
        "context": args.ctx,
        "records": args.records,
        "interval_tokens": args.interval,
        "frontier_tokens": args.frontier,
        "batched_session": False,
        "m5_prefill_batch": 0,
        "request_body_file": str(request_path),
        "request_body_sha256": hashlib.sha256(payload).hexdigest(),
        "baseline_seconds": baseline_s,
        "baseline_response": baseline,
        "baseline_canonical": expected,
        "control": control_run,
        "candidate": candidate_run,
    }
    report_path = root / "result.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"baseline_seconds={baseline_s:.3f}")
    for label, result in (("control", control_run), ("candidate", candidate_run)):
        print(f"{label}_store_tokens={result['continued_store_tokens']}")
        print(f"{label}_cache_hit_tokens={result['restored_cache_hit_tokens']}")
        print(f"{label}_replayed_suffix_tokens={result['restored_replayed_suffix_tokens']}")
        print(f"{label}_restore_seconds={result['restore_seconds']:.3f}")
        print(f"{label}_exact={result['exact_against_cold_baseline']}")
    print(f"report_json={report_path}")
    if args.cleanup:
        remove_owned_work_dir(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
