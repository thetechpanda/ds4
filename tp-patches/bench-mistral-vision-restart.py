#!/usr/bin/env python3
"""Restart test for image-conditioned disk KV reuse with the Mistral Nano GGUF.

This script starts three fresh ds4-server processes against one newly created
marked cache directory. It sends the same deterministic image+text request to
processes 1 and 2, gracefully stops each server, and checks that process 2
loads the image-conditioned disk checkpoint and returns canonically identical
message/usage. Process 3 gets the same text with different image bytes and
must not use a disk-vision checkpoint from the original image.

No requests are sent by importing this file. Run it explicitly on the GPU host.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

DEFAULT_MODEL = "/Volumes/Repositories/DwarfStarModels/NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4.gguf"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def http_json(url: str, body: dict | None = None, timeout: float = 3600) -> dict:
    data = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail}") from exc


def tail(path: Path, limit: int = 80) -> str:
    if not path.exists():
        return "<no server log>"
    return "\n".join(path.read_text(errors="replace").splitlines()[-limit:])


def make_request(fixture_path: Path, model_id: str) -> dict:
    # The long pre-image archive puts the image after the cache's 512-token
    # minimum. A second archive after the image guarantees the multimodal input
    # frontier crosses a further 512-token boundary, so the pre-generation
    # continued checkpoint itself contains the image identity.
    archive = "\n".join(
        f"Archive record {i:03d}: This fixed note belongs to a visual cache regression transcript. "
        f"The note is unrelated to the ticket image and must not supply its code. "
        f"Record marker {i:03d} remains in its original order."
        for i in range(48)
    )
    post_archive = "\n".join(
        f"Post-image record {i:03d}: Keep this fixed transcript text after the visual block. "
        f"It is unrelated to the access code and exists to make the input frontier reusable."
        for i in range(32)
    )
    raw = fixture_path.read_bytes()
    mime = mimetypes.guess_type(fixture_path.name)[0]
    if mime not in ("image/png", "image/jpeg"):
        raise ValueError(f"unsupported image MIME type for {fixture_path}: {mime}")
    data_uri = f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")
    return {
        "model": model_id,
        "messages": [
            {"role": "system", "content": "You are a careful OCR assistant. Follow the requested output format exactly."},
            {"role": "user", "content": [
                {"type": "text", "text": archive},
                {"type": "image_url", "image_url": {"url": data_uri}},
                {"type": "text", "text": post_archive +
                    "\nRead the access code shown in the ticket image. Reply with only the code."},
            ]},
        ],
        "temperature": 0,
        "top_p": 1,
        "max_tokens": 16,
        "stream": False,
    }


def canonical_reply(reply: dict) -> dict:
    """Ignore request IDs and cache accounting, compare actual output and work."""
    choices = []
    for choice in reply.get("choices", []):
        choices.append({
            "message": choice.get("message"),
            "finish_reason": choice.get("finish_reason"),
        })
    usage = dict(reply.get("usage", {}))
    prompt_detail = dict(usage.pop("prompt_tokens_details", {}) or {})
    prompt_detail.pop("cached_tokens", None)
    prompt_detail.pop("cache_write_tokens", None)
    return {
        "model": reply.get("model"),
        "choices": choices,
        "usage": usage,
        "prompt_tokens_details_without_cache_accounting": prompt_detail,
    }


def trace_decisions(path: Path) -> list[dict]:
    if not path.exists():
        return []
    decisions = []
    for block in path.read_text(errors="replace").split("--- cache decision ---")[1:]:
        row = {}
        for line in block.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            if key.strip() in {"cache_source", "cached_tokens", "disk_cached_tokens", "prompt_tokens"}:
                row[key.strip()] = value.strip()
        if row:
            decisions.append(row)
    return decisions


def start_server(args: argparse.Namespace, work: Path, phase: str) -> tuple[subprocess.Popen, int, Path, Path]:
    port = free_port()
    log_path = work / f"server-{phase}.log"
    trace_path = work / f"trace-{phase}.log"
    lock_path = work / f"lock-{phase}"
    command = [
        str(args.server), "--metal", "--model", str(args.model),
        "--host", "127.0.0.1", "--port", str(port), "--ctx", str(args.ctx),
        "--kv-disk-dir", str(work / "kv"),
        "--kv-disk-space-mb", str(args.cache_mb),
        "--kv-cache-min-tokens", "512",
        "--kv-cache-continued-interval-tokens", "512",
        "--kv-cache-boundary-trim-tokens", "0",
        "--kv-cache-boundary-align-tokens", "0",
        "--trace", str(trace_path),
        *args.extra_server_arg,
    ]
    (work / f"server-{phase}.command.json").write_text(
        json.dumps({"cwd": str(args.repo), "argv": command}, indent=2) + "\n")
    env = os.environ.copy()
    env["DS4_LOCK_FILE"] = str(lock_path)
    with log_path.open("wb") as log:
        proc = subprocess.Popen(command, cwd=args.repo, stdout=log, stderr=subprocess.STDOUT, env=env)
    deadline = time.monotonic() + args.startup_timeout
    base = f"http://127.0.0.1:{port}"
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"{phase}: server exited with {proc.returncode}\n{tail(log_path)}")
        try:
            http_json(base + "/v1/models", timeout=5)
            return proc, port, log_path, trace_path
        except Exception:
            time.sleep(1)
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    raise RuntimeError(f"{phase}: server did not become ready\n{tail(log_path)}")


def stop_server(proc: subprocess.Popen, log_path: Path, timeout: float) -> None:
    if proc.poll() is None:
        proc.send_signal(signal.SIGTERM)
    try:
        code = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise RuntimeError(f"server failed to stop gracefully; killed after timeout\n{tail(log_path)}")
    if code != 0:
        raise RuntimeError(f"server exited with {code} on graceful stop\n{tail(log_path)}")


def ask(base: str, body: dict, path: Path, timeout: float) -> dict:
    path.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n")
    reply = http_json(base + "/v1/chat/completions", body, timeout=timeout)
    path.with_suffix(".response.json").write_text(json.dumps(reply, indent=2, ensure_ascii=False) + "\n")
    return reply


def create_work_dir(requested: Path | None) -> Path:
    if requested is None:
        path = Path(tempfile.mkdtemp(prefix="ds4-nano-vision-kv-restart.", dir="/tmp"))
    else:
        path = requested.resolve()
        tmp_root = Path("/tmp").resolve()
        if os.path.commonpath((str(tmp_root), str(path))) != str(tmp_root):
            raise RuntimeError(f"work directory must be under /tmp: {path}")
        if path.exists() and not path.is_dir():
            raise RuntimeError(f"work directory is not a directory: {path}")
        if path.exists() and any(path.iterdir()):
            raise RuntimeError(f"refusing non-empty work directory: {path}")
        path.mkdir(parents=True, exist_ok=True)
    marker = path / ".ds4-nano-vision-kv-restart-marker"
    if marker.exists():
        raise RuntimeError(f"refusing an already marked work directory: {path}")
    marker.write_text(json.dumps({"run_id": str(uuid.uuid4()), "created_unix": time.time()}, indent=2) + "\n")
    (path / "kv").mkdir()
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="repository root (Metal sources are resolved from here)")
    parser.add_argument("--server", type=Path, default=None, help="ds4-server binary; defaults to REPO/ds4-server")
    parser.add_argument("--model", type=Path, default=Path(os.environ.get("DS4_TEST_MODEL", DEFAULT_MODEL)))
    parser.add_argument("--image", type=Path, default=None, help="initial image; defaults to REPO/tests/vision-fixtures/glm53/text.png")
    parser.add_argument("--changed-image", type=Path, default=None, help="changed image; defaults to REPO/tests/vision-fixtures/glm53/earth.jpg")
    parser.add_argument("--work-dir", type=Path, default=None, help="new or empty directory under /tmp for marked cache/log artifacts")
    parser.add_argument("--ctx", type=int, default=8192)
    parser.add_argument("--cache-mb", type=int, default=8192)
    parser.add_argument("--startup-timeout", type=int, default=1800)
    parser.add_argument("--request-timeout", type=int, default=7200)
    parser.add_argument("--shutdown-timeout", type=int, default=900)
    parser.add_argument("--extra-server-arg", action="append", default=[], help="extra ds4-server argument; repeat as needed")
    args = parser.parse_args()
    args.repo = args.repo.resolve()
    args.server = (args.server or (args.repo / "ds4-server")).resolve()
    args.model = args.model.resolve()
    fixture_dir = args.repo / "tests/vision-fixtures/glm53"
    args.image = (args.image or fixture_dir / "text.png").resolve()
    args.changed_image = (args.changed_image or fixture_dir / "earth.jpg").resolve()
    for path, name in ((args.server, "server binary"), (args.model, "model"), (args.image, "initial image"), (args.changed_image, "changed image")):
        if not path.exists():
            raise SystemExit(f"missing {name}: {path}")
    if args.image.read_bytes() == args.changed_image.read_bytes():
        raise SystemExit("initial and changed image bytes must differ")
    if args.ctx < 2048:
        raise SystemExit("--ctx must be at least 2048 for the long pre-image request")
    work = create_work_dir(args.work_dir)
    print(f"work_dir={work}", flush=True)
    print(f"marked_kv_dir={work / 'kv'}", flush=True)
    report = {
        "work_dir": str(work),
        "model": str(args.model),
        "image": str(args.image),
        "image_sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
        "changed_image": str(args.changed_image),
        "changed_image_sha256": hashlib.sha256(args.changed_image.read_bytes()).hexdigest(),
    }
    try:
        # Model ID is read once and reused byte-for-byte in every request body.
        proc, port, log_path, trace_path = start_server(args, work, "1")
        try:
            model_list = http_json(f"http://127.0.0.1:{port}/v1/models", timeout=30)
            models = model_list.get("data", [])
            if not models or not models[0].get("id"):
                raise RuntimeError(f"unexpected /v1/models response: {model_list}")
            model_id = models[0]["id"]
            body = make_request(args.image, model_id)
            first = ask(f"http://127.0.0.1:{port}", body, work / "request-1.json", args.request_timeout)
        finally:
            stop_server(proc, log_path, args.shutdown_timeout)
        first_usage = first.get("usage", {})
        if int(first_usage.get("prompt_tokens", 0)) <= 512:
            raise RuntimeError(f"request did not exceed 512 prompt tokens: {first_usage}")
        first_trace = trace_decisions(trace_path)
        if not first_trace:
            raise RuntimeError(f"missing first-run trace decision: {trace_path}")
        first_log = log_path.read_text(errors="replace")
        if not re.search(r"kv cache stored tokens=\d+ trimmed=\d+ reason=shutdown", first_log):
            raise RuntimeError(f"first server did not persist a shutdown checkpoint\n{tail(log_path)}")
        anchor = re.search(r"image prefix snapshot saved tokens=(\d+)", first_log)
        if not anchor or int(anchor.group(1)) < 512:
            raise RuntimeError(
                "fixture did not place the image after a reusable 512-token text prefix\n"
                + tail(log_path))
        if not re.search(r"kv cache stored tokens=\d+ trimmed=\d+ reason=continued", first_log):
            raise RuntimeError(
                "no pre-generation continued checkpoint was written; restart replay would include generated text\n"
                + tail(log_path))
        report["first"] = {"usage": first_usage, "message": first["choices"][0]["message"],
                           "trace": first_trace[-1], "server_log": str(log_path), "trace_log": str(trace_path)}

        # Same bytes and body, in a new process, with the durable KV directory.
        proc, port, log_path, trace_path = start_server(args, work, "2")
        try:
            second = ask(f"http://127.0.0.1:{port}", body, work / "request-2.json", args.request_timeout)
        finally:
            stop_server(proc, log_path, args.shutdown_timeout)
        second_trace = trace_decisions(trace_path)
        if not second_trace:
            raise RuntimeError(f"missing second-run trace decision: {trace_path}")
        if (work / "request-1.json").read_bytes() != (work / "request-2.json").read_bytes():
            raise RuntimeError("identical replay request body changed across server restart")
        second_decision = second_trace[-1]
        if second_decision.get("cache_source") != "disk-vision" or int(second_decision.get("disk_cached_tokens", "0")) <= 0:
            raise RuntimeError(f"identical image request did not restore an image-conditioned checkpoint: {second_decision}\n{tail(log_path)}")
        if canonical_reply(first) != canonical_reply(second):
            raise RuntimeError("response/usage changed after restart\nfirst=" +
                               json.dumps(canonical_reply(first), ensure_ascii=False) + "\nsecond=" +
                               json.dumps(canonical_reply(second), ensure_ascii=False))
        report["second"] = {"usage": second.get("usage", {}), "message": second["choices"][0]["message"],
                            "trace": second_decision, "server_log": str(log_path), "trace_log": str(trace_path)}

        # A separate fresh process has no live state; only the persisted image
        # checkpoint could cause a forbidden reuse. Text before the image may
        # still hit a text checkpoint, so reject disk-vision specifically.
        changed_body = make_request(args.changed_image, model_id)
        if [part.get("text") for part in body["messages"][1]["content"] if part.get("type") == "text"] != [
                part.get("text") for part in changed_body["messages"][1]["content"] if part.get("type") == "text"]:
            raise RuntimeError("changed-image request altered its text prompt")
        proc, port, log_path, trace_path = start_server(args, work, "3")
        try:
            changed = ask(f"http://127.0.0.1:{port}", changed_body, work / "request-3-changed-image.json", args.request_timeout)
        finally:
            stop_server(proc, log_path, args.shutdown_timeout)
        changed_trace = trace_decisions(trace_path)
        if not changed_trace:
            raise RuntimeError(f"missing changed-image trace decision: {trace_path}")
        changed_decision = changed_trace[-1]
        if changed_decision.get("cache_source") == "disk-vision":
            raise RuntimeError(f"changed image reused the old image-conditioned checkpoint: {changed_decision}\n{tail(log_path)}")
        # A matching text-only prefix before the image is valid reuse. The
        # kv-store log exposes both the load token count and first image offset;
        # if such a prefix was loaded, it must stop before the changed image.
        changed_log = log_path.read_text(errors="replace")
        prefix_hits = []
        for line in changed_log.splitlines():
            if "kv cache image-prefix hit" not in line:
                continue
            fields = dict(re.findall(r"([a-z-]+)=([0-9]+)", line))
            if "tokens" in fields and "first-image" in fields:
                prefix_hits.append((int(fields["tokens"]), int(fields["first-image"])))
        if int(changed_decision.get("disk_cached_tokens", "0")) > 0:
            if not prefix_hits or any(tokens > first_image for tokens, first_image in prefix_hits):
                raise RuntimeError(f"changed image cache was not limited to text before image: {changed_decision}\n{tail(log_path)}")
        report["changed_image"] = {"usage": changed.get("usage", {}), "message": changed["choices"][0]["message"],
                                   "trace": changed_decision, "server_log": str(log_path), "trace_log": str(trace_path)}
        report["canonical_equal_after_restart"] = True
        report["changed_image_rejected_from_disk_vision"] = True
        (work / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        print("PASS: exact response and core usage restored from disk-vision; changed image did not hit disk-vision", flush=True)
        print(f"report={work / 'report.json'}", flush=True)
        return 0
    except Exception as exc:
        report["error"] = str(exc)
        (work / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        print(f"FAIL: {exc}", file=sys.stderr, flush=True)
        print(f"artifacts retained: {work}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
