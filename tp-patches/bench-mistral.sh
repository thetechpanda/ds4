#!/usr/bin/env bash
# Run one isolated resident Nano benchmark against a built checkout.
set -euo pipefail
if [[ $# -lt 2 ]]; then
  echo "Usage: $0 CHECKOUT LABEL [additional ds4-server args]" >&2
  exit 2
fi
root=$(cd "$1" && pwd)
label=$2
shift 2
export CONCURRENT=${CONCURRENT:-12}
context=${BENCH_CONTEXT:-65000}
requests=${BENCH_REQUESTS:-$CONCURRENT}
isl=${BENCH_ISL:-1000}
osl=${BENCH_OSL:-1024}
port=${BENCH_PORT:-8000}
model=${BENCH_MODEL:-/Volumes/Repositories/DwarfStarModels/NemoChonk-Nano-95B-A7B-Preview-Q8_0-MXFP4.gguf}
log_root=${BENCH_LOG_ROOT:-/tmp/ds4-bench-logs}
cold_max_tokens=100000
if [[ ${BENCH_DRIVER:-aiperf} == restart ]]; then
  cold_max_tokens=${BENCH_RESTART_COLD_MAX_TOKENS:-100000}
fi
mkdir -p "$log_root"
run_dir=$(mktemp -d "$log_root/$label.XXXXXX")
echo "Benchmark directory: $run_dir"
if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null; then
  echo "Port $port is occupied" >&2
  exit 1
fi
cache_dir="$run_dir/cache"
if [[ ${BENCH_DRIVER:-aiperf} == restart && -n ${BENCH_RESTART_CACHE_DIR:-} ]]; then
  cache_dir=${BENCH_RESTART_CACHE_DIR}
  cache_marker="$cache_dir/.ds4-mistral-restart-bench-cache"
  if [[ -e "$cache_dir" ]]; then
    if [[ ! -d "$cache_dir" || ! -f "$cache_marker" ]] ||
       [[ $(cat "$cache_marker" 2>/dev/null) != ds4-mistral-restart-bench-v1 ]]; then
      echo "Refusing unmarked cache directory; use only a cache created by this benchmark: $cache_dir" >&2
      exit 1
    fi
  else
    mkdir -p "$cache_dir"
    printf 'ds4-mistral-restart-bench-v1\n' > "$cache_marker"
  fi
  cache_dir=$(cd "$cache_dir" && pwd -P)
  if [[ ${BENCH_RESTART_REPLAY_ONLY:-0} == 1 && -z ${BENCH_RESTART_CHECKPOINT:-} ]]; then
    echo "BENCH_RESTART_REPLAY_ONLY requires BENCH_RESTART_CHECKPOINT" >&2
    exit 2
  fi
elif [[ ${BENCH_DRIVER:-aiperf} == restart && ${BENCH_RESTART_REPLAY_ONLY:-0} == 1 ]]; then
  echo "BENCH_RESTART_REPLAY_ONLY requires BENCH_RESTART_CACHE_DIR" >&2
  exit 2
else
  mkdir "$cache_dir"
  if [[ ${BENCH_DRIVER:-aiperf} == restart ]]; then
    printf 'ds4-mistral-restart-bench-v1\n' > "$cache_dir/.ds4-mistral-restart-bench-cache"
  fi
fi
if [[ ${BENCH_DRIVER:-aiperf} == restart && ${BENCH_RESTART_REPLAY_ONLY:-0} == 1 &&
      ! -f ${BENCH_RESTART_CHECKPOINT:-} ]]; then
  echo "Restart replay checkpoint does not exist: ${BENCH_RESTART_CHECKPOINT:-}" >&2
  exit 1
fi
server_pid=''
cleanup() {
  if [[ -n "$server_pid" ]]; then
    kill -INT "$server_pid" 2>/dev/null || true
    wait "$server_pid" || true
    server_pid=''
  fi
  if [[ ${BENCH_KEEP_CACHE:-0} != 1 && "$cache_dir" == "$run_dir/cache" ]]; then
    rm -rf -- "$run_dir/cache"
  fi
}
trap cleanup EXIT
export DS4_MAX_REQUEST_GATE=$CONCURRENT DS4_MAX_REQUEST_GATE_POLICY=delay
export DS4_CONCURRENT_PP=${DS4_CONCURRENT_PP:-1} DS4_CONCURRENT_TG=$CONCURRENT
export DS4_PP_CHUNK_STEPS=1 DS4_SCHEDULER=polite DS4_SCHDULER_EXCLUSIVE_MS=0
export DS4_QWEN4_PREFILL_CHUNK=8192 DS4_ACTIVE_DECODE_PREFILL_QUANTUM=4096
export DS4_PREFILL_DECODE_GRACE_MS=0 DS4_VISION_KEEP_IMAGES=48 DS4_DISABLE_EMBEDDINGS=1
if [[ ${DS4_MTP_SPEC_DISABLE:-0} == 0 ]]; then unset DS4_MTP_SPEC_DISABLE; fi
mtp_args=()
if [[ ${BENCH_MTP:-1} == 1 ]]; then mtp_args=(--mtp --mtp-timing); fi
server_args=(--host 0.0.0.0 --port "$port" --chdir "$root" --kv-disk-dir "$cache_dir"
  --kv-disk-space-mb 196608 --cors -c "$context" -t 16 -m "$model"
  --batched-session "$CONCURRENT" --warm-weights --kv-cache-cold-max-tokens "$cold_max_tokens"
  "${mtp_args[@]}" "$@")
if [[ ${BENCH_DRIVER:-aiperf} == cancel ]]; then
  server_args+=(--trace "$run_dir/cancel.trace")
fi
{
  git -C "$root" rev-parse HEAD
  env | sort | grep -E '^(DS4_|BENCH_|CONCURRENT=)' || true
  printf 'server command:'; printf ' %q' "$root/ds4-server" "${server_args[@]}"; printf '\n'
} > "$run_dir/config.log"
# Process substitution retains a real server PID for graceful shutdown.
"$root/ds4-server" "${server_args[@]}" > >(tee "$run_dir/launch.log") 2>&1 &
server_pid=$!
ready=0
for ((i=0;i<120;i++)); do
  if curl -fsS --max-time 2 "http://127.0.0.1:$port/v1/models" > "$run_dir/models.json" 2>/dev/null; then ready=1; break; fi
  kill -0 "$server_pid" || exit 1
  sleep 2
done
[[ $ready == 1 ]]
if [[ ${BENCH_DRIVER:-aiperf} == restart ]]; then
  printf 'restart benchmark cache: %s\n' "$cache_dir" >> "$run_dir/config.log"
  if [[ ${BENCH_RESTART_REPLAY_ONLY:-0} == 1 ]]; then
    python3 "$(dirname "$0")/bench-mistral-continuation.py" \
      --url "http://127.0.0.1:$port" --concurrency 1 \
      --checkpoint-replay "$BENCH_RESTART_CHECKPOINT" \
      --server-log "$run_dir/launch.log" \
      --restore-results "$run_dir/restore.json" \
      --min-restored-tokens "${BENCH_RESTART_MIN_RESTORED_TOKENS:-60000}" \
      2>&1 | tee "$run_dir/checkpoint-restore.jsonl"
    exit 0
  fi
  continuation_args=(--url "http://127.0.0.1:$port" --targets "${BENCH_RESTART_TARGETS:-64000}"
    --output "${BENCH_RESTART_OUTPUT:-128}" --concurrency 1
    --min-checkpoint-tokens "${BENCH_RESTART_MIN_CHECKPOINT_TOKENS:-60000}")
  if [[ ${BENCH_RESTART_INCLUDE_LIVE:-0} == 1 ]]; then
    continuation_args+=(--include-cached-generation)
  fi
  python3 "$(dirname "$0")/bench-mistral-continuation.py" "${continuation_args[@]}" \
    --checkpoint-out "$run_dir/checkpoint.json" 2>&1 | tee "$run_dir/checkpoint-create.jsonl"
  kill -INT "$server_pid" 2>/dev/null || true
  wait "$server_pid" || true
  server_pid=''
  "$root/ds4-server" "${server_args[@]}" > >(tee "$run_dir/restore-server.log") 2>&1 &
  server_pid=$!
  ready=0
  for ((i=0;i<120;i++)); do
    if curl -fsS --max-time 2 "http://127.0.0.1:$port/v1/models" > "$run_dir/restore-models.json" 2>/dev/null; then ready=1; break; fi
    kill -0 "$server_pid" || exit 1
    sleep 2
  done
  [[ $ready == 1 ]]
  python3 "$(dirname "$0")/bench-mistral-continuation.py" \
    --url "http://127.0.0.1:$port" --concurrency 1 \
    --checkpoint-replay "$run_dir/checkpoint.json" \
    --server-log "$run_dir/restore-server.log" \
    --restore-results "$run_dir/restore.json" \
    --min-restored-tokens "${BENCH_RESTART_MIN_RESTORED_TOKENS:-60000}" \
    2>&1 | tee "$run_dir/checkpoint-restore.jsonl"
  exit 0
fi
if [[ ${BENCH_DRIVER:-aiperf} == continuation ]]; then
  python3 "$(dirname "$0")/bench-mistral-continuation.py" \
    --url "http://127.0.0.1:$port" --targets "${BENCH_TARGETS:-16000,64000,128000,240000}" \
    --concurrency "$CONCURRENT" --output "$osl" 2>&1 | tee "$run_dir/continuation.jsonl"
  exit 0
fi
if [[ ${BENCH_DRIVER:-aiperf} == tool-turn ]]; then
  python3 "$(dirname "$0")/bench-mistral-tool-turn.py" \
    --url "http://127.0.0.1:$port" --lines "${BENCH_TOOL_LINES:-1500}" \
    2>&1 | tee "$run_dir/tool-turn.jsonl"
  exit 0
fi
if [[ ${BENCH_DRIVER:-aiperf} == cancel ]]; then
  cancel_args=()
  if [[ ${BENCH_CANCEL_NO_CANCEL:-0} == 1 ]]; then cancel_args+=(--no-cancel); fi
  python3 "$(dirname "$0")/bench-mistral-cancel.py" \
    --url "http://127.0.0.1:$port" --trace-file "$run_dir/cancel.trace" \
    --prompt-tokens "${BENCH_CANCEL_PROMPT_TOKENS:-25}" "${cancel_args[@]}" \
    2>&1 | tee "$run_dir/cancel.jsonl"
  exit 0
fi
if [[ ${BENCH_DRIVER:-aiperf} == history ]]; then
  history_args=(--url "http://127.0.0.1:$port"
    --mode "${BENCH_HISTORY_MODE:-repeat}" --concurrency "$CONCURRENT"
    --turns "${BENCH_HISTORY_TURNS:-8}" --output "${BENCH_HISTORY_OUTPUT:-128}"
    --short-output "${BENCH_HISTORY_SHORT_OUTPUT:-32}"
    --long-output "${BENCH_HISTORY_LONG_OUTPUT:-128}"
    --short-lines "${BENCH_HISTORY_SHORT_LINES:-4}"
    --long-lines "${BENCH_HISTORY_LONG_LINES:-128}"
    --stagger-ms "${BENCH_HISTORY_STAGGER_MS:-250}"
    --seed "${BENCH_HISTORY_SEED:-42}"
    --label "${BENCH_HISTORY_LABEL:-${DS4_M5_MTP_LOOKUP:-unset}}"
    --results "$run_dir/history.json")
  if [[ -n ${BENCH_HISTORY_REFERENCE:-} ]]; then
    history_args+=(--compare "$BENCH_HISTORY_REFERENCE")
  fi
  python3 "$(dirname "$0")/bench-mistral-history.py" "${history_args[@]}" \
    2>&1 | tee "$run_dir/history.log"
  exit 0
fi
aiperf_timeout=()
if [[ -n ${BENCH_TIMEOUT:-} ]]; then aiperf_timeout+=(--request-timeout-seconds "$BENCH_TIMEOUT"); fi
docker run --rm --entrypoint aiperf nvcr.io/nvidia/ai-dynamo/aiperf:0.13.0 profile \
  --model mistral-5-nano --tokenizer builtin --url "http://host.docker.internal:$port" \
  --endpoint-type chat --streaming --concurrency "$CONCURRENT" --request-count "$requests" \
  --isl "$isl" --isl-stddev 0 --osl "$osl" --osl-stddev 0 --prompt-corpus coding \
  --random-seed 42 --extra-inputs seed:42 "${aiperf_timeout[@]}" 2>&1 | tee "$run_dir/aiperf.log"
