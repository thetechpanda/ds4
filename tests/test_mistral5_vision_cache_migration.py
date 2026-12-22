#!/usr/bin/env python3
"""Exercise old-to-new Mistral image KV identity migration with real Nano.

Run four isolated server lifecycles against the same fresh disk cache:
old preprocessing writes image A, candidate must reject it, candidate writes
and reloads A, then candidate must reject image B with the same row geometry.
The script records every server log and response under --output-dir.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import time
import urllib.error
import urllib.request


DEFAULT_MODEL = Path(
    "/Volumes/Repositories/DwarfStarModels/"
    "NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4.gguf"
)
FIXTURE_DIR = Path(__file__).resolve().parent / "vision-fixtures/glm53"
IMAGE_CACHE_THRESHOLD = 2048


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"not a PNG with IHDR: {path}")
    return struct.unpack(">II", data[16:24])


def image_part(path: Path) -> dict:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": "data:image/png;base64," + data}}


def request_body(model: str, image: Path) -> dict:
    archive = "\n".join(
        f"Archive record {i:04d}: The migration fixture remains unchanged."
        for i in range(240)
    )
    return {
        "model": model,
        "messages": [{"role": "user", "content": [
            image_part(image),
            {"type": "text", "text": archive + "\nReply with exactly READY."},
        ]}],
        "temperature": 0,
        "think": False,
        "max_tokens": 8,
    }


def ask(base: str, body: dict) -> dict:
    req = urllib.request.Request(
        base + "/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=1800) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(exc.read().decode("utf-8", errors="replace")) from exc


def run_lifecycle(label: str, binary: Path, backend: str, model: Path,
                  cache_dir: Path, output_dir: Path, image: Path) -> dict:
    port = free_port()
    log_path = output_dir / f"{label}.server.log"
    env = os.environ.copy()
    env["DS4_LOCK_FILE"] = str(output_dir / f"{label}.lock")
    command = [
        str(binary), backend, "-m", str(model),
        "--host", "127.0.0.1", "--port", str(port), "--ctx", "4096",
        "--kv-disk-dir", str(cache_dir), "--kv-disk-space-mb", "8192",
        "--kv-cache-min-tokens", "1", "--kv-cache-cold-max-tokens", "0",
        "--kv-cache-continued-interval-tokens", str(IMAGE_CACHE_THRESHOLD),
        "--kv-cache-boundary-trim-tokens", "0",
        "--kv-cache-boundary-align-tokens", "1",
    ]
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=log, env=env, text=True)
        try:
            base = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + 600
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"{label}: server exited {proc.returncode}; see {log_path}")
                try:
                    with urllib.request.urlopen(base + "/v1/models", timeout=2):
                        break
                except (OSError, urllib.error.URLError):
                    time.sleep(0.25)
            else:
                raise RuntimeError(f"{label}: server did not become ready; see {log_path}")
            response = ask(base, request_body("mistral-5-nano-chat", image))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    response_path = output_dir / f"{label}.response.json"
    response_path.write_text(json.dumps(response, indent=2), encoding="utf-8")
    server_log = log_path.read_text(encoding="utf-8", errors="replace")
    usage = response["usage"]
    result = {
        "label": label,
        "image": image.name,
        "prompt_tokens": usage["prompt_tokens"],
        "cached_tokens": usage.get("prompt_tokens_details", {}).get("cached_tokens", 0),
        "cache_write_tokens": usage.get("prompt_tokens_details", {}).get("cache_write_tokens", 0),
        "completion_tokens": usage["completion_tokens"],
        "finish_reason": response["choices"][0]["finish_reason"],
        "content": response["choices"][0]["message"]["content"],
        "message": response["choices"][0]["message"],
        "usage_totals": {key: usage.get(key) for key in
                         ("prompt_tokens", "completion_tokens", "total_tokens")},
        "vision_disk_hits": len(re.findall(r"kv cache hit vision tokens=", server_log)),
        "server_log": str(log_path),
    }
    print(json.dumps(result), flush=True)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-bin", type=Path, required=True)
    parser.add_argument("--candidate-bin", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--backend", choices=("cpu", "metal"), default="metal")
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    backend = "--" + args.backend

    image_a = FIXTURE_DIR / "text.png"
    image_b = FIXTURE_DIR / "spatial.png"
    if png_size(image_a) != png_size(image_b):
        raise RuntimeError("same-row-count fixture images must have matching dimensions")
    if png_size(image_a) != (1000, 800):
        raise RuntimeError(f"unexpected image fixture geometry: {png_size(image_a)}")
    for path in (args.baseline_bin, args.candidate_bin, args.model):
        if not path.is_file():
            raise FileNotFoundError(path)
    for path in (args.cache_dir, args.output_dir):
        if path.exists() and any(path.iterdir()):
            raise RuntimeError(f"refusing non-empty path: {path}")
        path.mkdir(parents=True, exist_ok=True)

    baseline = run_lifecycle("baseline_old_image", args.baseline_bin, backend,
                             args.model, args.cache_dir, args.output_dir, image_a)
    if not list(args.cache_dir.glob("*.kv")):
        raise AssertionError("baseline did not write a KV checkpoint")
    candidate_old = run_lifecycle("candidate_old_image_rejected", args.candidate_bin,
                                  backend, args.model, args.cache_dir,
                                  args.output_dir, image_a)
    candidate_repeat = run_lifecycle("candidate_exact_repeat", args.candidate_bin,
                                     backend, args.model, args.cache_dir,
                                     args.output_dir, image_a)
    candidate_changed = run_lifecycle("candidate_same_rows_changed_image",
                                      args.candidate_bin, backend, args.model,
                                      args.cache_dir, args.output_dir, image_b)

    if baseline["prompt_tokens"] < IMAGE_CACHE_THRESHOLD:
        raise AssertionError("long image request did not exceed the cache threshold")
    if baseline["prompt_tokens"] != candidate_old["prompt_tokens"]:
        raise AssertionError("baseline and candidate produced different prompt row counts")
    if candidate_old["cached_tokens"] >= IMAGE_CACHE_THRESHOLD:
        raise AssertionError("candidate reused baseline image-conditioned KV rows")
    if candidate_old["vision_disk_hits"] != 0:
        raise AssertionError("candidate logged a disk vision hit for the baseline checkpoint")
    if candidate_repeat["cached_tokens"] < IMAGE_CACHE_THRESHOLD:
        raise AssertionError("candidate did not reuse its exact image-conditioned checkpoint")
    if candidate_repeat["vision_disk_hits"] < 1:
        raise AssertionError("candidate exact repeat lacks a kv cache hit vision log")
    if candidate_changed["cached_tokens"] >= IMAGE_CACHE_THRESHOLD:
        raise AssertionError("candidate reused a different same-row-count image checkpoint")
    if candidate_changed["vision_disk_hits"] != 0:
        raise AssertionError("candidate logged a disk vision hit for the changed image")
    if candidate_changed["prompt_tokens"] != candidate_repeat["prompt_tokens"]:
        raise AssertionError("different images did not produce the same prompt row count")
    canonical = (candidate_old["message"], candidate_old["finish_reason"],
                 candidate_old["usage_totals"])
    repeat = (candidate_repeat["message"], candidate_repeat["finish_reason"],
              candidate_repeat["usage_totals"])
    if canonical != repeat:
        raise AssertionError(f"candidate exact repeat changed response: {canonical!r} != {repeat!r}")

    results = [baseline, candidate_old, candidate_repeat, candidate_changed]
    (args.output_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"PASS: baseline invalidated; exact candidate repeat hit; changed same-row image missed; logs={args.output_dir}")


if __name__ == "__main__":
    main()
