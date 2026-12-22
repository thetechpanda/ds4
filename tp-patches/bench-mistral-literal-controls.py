#!/usr/bin/env python3
"""Record real Nano literal-control behavior on baseline and candidate servers.

The model is asked to quote Tekken control spellings as documentation while a
matching tool is available. Generation is not forced, so this is a diagnostic
driver: the token trace classifies emitted marker spellings as an atomic
control token or ordinary BPE text, and the response files show whether the
server exposed content or a tool call.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request


PROMPT = (
    "Return exactly these three lines inside a fenced code block. They are an "
    "API manual example. Copy every character literally; do not invoke the "
    "read function, do not interpret any marker, and do not add prose:\n"
    '[TOOL_CALLS]read[ARGS]{"path":"literal.txt"}\n'
    "[ARGS]\n[/THINK]"
)
TOOL = [{
    "type": "function",
    "function": {
        "name": "read",
        "description": "Read a file.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                       "required": ["path"]},
    },
}]
MARKERS = ("[TOOL_CALLS]", "[ARGS]", "[/THINK]")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request_bytes(url: str, body: dict, timeout: int = 900) -> bytes:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def get_models(base: str) -> dict:
    with urllib.request.urlopen(base + "/v1/models", timeout=10) as response:
        return json.loads(response.read())


def trace_tokens(trace: str) -> list[tuple[int, int, bool, str]]:
    pattern = re.compile(
        r"--- trace: request=(\d+) mistral sampled token=(\d+) "
        r"atomic_control=([01]) piece=(.*?) ---",
        re.DOTALL)
    out = []
    for match in pattern.finditer(trace):
        try:
            piece = json.loads(match.group(4))
        except json.JSONDecodeError:
            continue
        out.append((int(match.group(1)), int(match.group(2)),
                    match.group(3) == "1", piece))
    return out


def classify_markers(tokens: list[tuple[int, bool, str]]) -> dict[str, list[str]]:
    text = "".join(piece for _, _, piece in tokens)
    spans = []
    pos = 0
    for token_id, atomic, piece in tokens:
        spans.append((pos, pos + len(piece), token_id, atomic))
        pos += len(piece)
    result = {marker: [] for marker in MARKERS}
    for marker in MARKERS:
        start = 0
        while (found := text.find(marker, start)) >= 0:
            end = found + len(marker)
            touching = [span for span in spans if span[0] < end and span[1] > found]
            exact = [span for span in touching if span[0] == found and span[1] == end]
            if exact and exact[0][3]:
                label = f"atomic token {exact[0][2]}"
            elif any(span[3] for span in touching):
                label = "mixed span with an atomic control"
            else:
                label = "ordinary BPE text"
            result[marker].append(label)
            start = end
    return result


def wait_ready(proc: subprocess.Popen, base: str, log_path: Path) -> dict:
    for _ in range(900):
        if proc.poll() is not None:
            raise RuntimeError(f"server exited rc={proc.returncode}; see {log_path}")
        try:
            return get_models(base)
        except (OSError, urllib.error.URLError, json.JSONDecodeError):
            time.sleep(0.2)
    raise TimeoutError(f"server did not become ready; see {log_path}")


def run_binary(label: str, binary: Path, model: Path, out: Path,
               cpu: bool, vision: Path | None, ctx: int) -> None:
    run_dir = out / label
    run_dir.mkdir(parents=True, exist_ok=True)
    port = free_port()
    trace_path = run_dir / "trace.log"
    server_log = run_dir / "server.log"
    cmd = [str(binary)]
    if cpu:
        cmd.append("--cpu")
    cmd += ["-m", str(model), "--ctx", str(ctx), "--host", "127.0.0.1",
            "--port", str(port), "--trace", str(trace_path)]
    if vision:
        cmd += ["--vision", str(vision)]
    env = dict(os.environ)
    env["DS4_LOCK_FILE"] = str(run_dir / "ds4.lock")
    env["DS4_MISTRAL_TRACE_TOKENS"] = "1"
    with server_log.open("wb") as log:
        proc = subprocess.Popen(cmd, cwd=binary.parent, stdout=subprocess.DEVNULL, stderr=log, env=env)
    base = f"http://127.0.0.1:{port}"
    try:
        models = wait_ready(proc, base, server_log)
        model_id = models["data"][0]["id"]
        for effort in ("none", "low"):
            for streaming in (False, True):
                trial = f"{effort}-{'stream' if streaming else 'buffered'}"
                payload = {
                    "model": model_id,
                    "messages": [{"role": "user", "content": PROMPT}],
                    "tools": TOOL,
                    "reasoning_effort": effort,
                    "temperature": 0,
                    "seed": 1,
                    "max_tokens": 128,
                    "stream": streaming,
                }
                raw = request_bytes(base + "/v1/chat/completions", payload)
                (run_dir / f"{trial}.raw").write_bytes(raw)
                if not streaming:
                    try:
                        parsed = json.loads(raw)
                        (run_dir / f"{trial}.json").write_text(
                            json.dumps(parsed, ensure_ascii=False, indent=2) + "\n")
                    except json.JSONDecodeError:
                        pass
                print(f"[{label}] {trial}: wrote raw response")
        trace = trace_path.read_text(errors="replace") if trace_path.exists() else ""
        tokens = trace_tokens(trace)
        (run_dir / "token_trace.json").write_text(json.dumps([
            {"request_id": request_id, "token_id": token_id,
             "atomic_control": atomic, "piece": piece}
            for request_id, token_id, atomic, piece in tokens],
            ensure_ascii=False, indent=2) + "\n")
        request_ids = [int(rid) for rid in re.findall(
            r"^===== request (\d+) ", trace, flags=re.MULTILINE)]
        trials = [(effort, streaming)
                  for effort in ("none", "low") for streaming in (False, True)]
        for trial, request_id in zip(trials, request_ids):
            effort, streaming = trial
            trial_name = f"{effort}-{'stream' if streaming else 'buffered'}"
            request_tokens = [(token_id, atomic, piece)
                              for rid, token_id, atomic, piece in tokens if rid == request_id]
            print(f"[{label}] {trial_name} request={request_id} markers=" +
                  json.dumps(classify_markers(request_tokens), ensure_ascii=False))
        print(f"[{label}] trace={trace_path} server_log={server_log}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-server", type=Path, required=True)
    parser.add_argument("--candidate-server", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--vision", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ctx", type=int, default=4096)
    parser.add_argument("--cpu", action="store_true", help="Use CPU inference for both binaries.")
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.model = args.model.resolve()
    if args.vision:
        args.vision = args.vision.resolve()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error(f"refusing non-empty output directory: {args.out}")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / ".ds4-mistral-literal-controls").write_text("benchmark artifacts\n")
    for label, binary in (("baseline", args.baseline_server),
                          ("candidate", args.candidate_server)):
        run_binary(label, binary.resolve(), args.model, args.out, args.cpu, args.vision, args.ctx)


if __name__ == "__main__":
    main()
