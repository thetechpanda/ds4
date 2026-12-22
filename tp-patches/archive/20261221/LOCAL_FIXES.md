# Retained local bug fixes

These fixes are part of the experimental code tree even when they are not a clean upstream PR patch. The step column shows where each is carried. The larger `local-bundle` patches also contain feature and performance work; a future rebase must preserve the net behavior of every listed fix, rather than treating the bundle as disposable merge scaffolding.

| Original commit | Fix | Recipe step |
| --- | --- | --- |
| `4c8757e8a664` | fix: tool recovery on incomplete call, more logs | `0001-rebase-on-main.patch` |
| `9e6ee4eff83e` | server: rewind stop-boundary draft tokens instead of leaking them | `0001-rebase-on-main.patch` |
| `db930259e9d7` | server: serve a text-only continuation after a terminal rewind | `0001-rebase-on-main.patch` |
| `cf6fb026813d` | Harden DSpark rewind fast path against stale handles | `0001-rebase-on-main.patch` |
| `cdecef751ce1` | tests: fix eviction victim accounting in the live-state probe | `0001-rebase-on-main.patch` |
| `2f02e84ee615` | Fix batched prefill decode starvation | `0001-rebase-on-main.patch` |
| `13c30abf1de3` | Keep chat marker strings in message content out of the special-token path | `0001-rebase-on-main.patch` |
| `a2e700323938` | Fix PNG decode variants and multimodal tool cache reuse | `0001-rebase-on-main.patch` |
| `ec3010b85af8` | server: recover text prefixes after history rewrites | `0001-rebase-on-main.patch` |
| `62efcd9fdfcf` | server: unterminated tool call defers to parse-failure recovery | `0001-rebase-on-main.patch` |
| `4a07ccab61d1` | Replace invalid UTF-8 with U+FFFD in server JSON output | `0001-rebase-on-main.patch` |
| `0c2c47cdd28d` | Avoid nearest_int overflow after a collapsed weighted quant fit | `0001-rebase-on-main.patch` |
| `06f5de7bed84` | Preserve bounded cold cache prefixes for long API prompts | `0001-rebase-on-main.patch` |
| `7c2b1a3d0fb6` | agent: stop a turn after repeated invalid tool calls | `0001-rebase-on-main.patch` |
| `498b4facb315` | Fix Qwen tool-turn disk keys for reasoning-echo histories | `0001-rebase-on-main.patch` |
| `1c248fd234a4` | server: let the memory-text tier survive images (fixes #1214) | `0001-rebase-on-main.patch` |
| `fff9c632ef63` | Keep the disk KV checkpoint the next request loads when storing an evict snapshot | `0001-rebase-on-main.patch` |
| `7db0ad8e312e` | Drop the evict-snapshot grace period and tighten protection tests | `0001-rebase-on-main.patch` |
| `685d231d2e09` | server: preserve Qwen Responses final-answer cache reuse | `0001-rebase-on-main.patch` |
| `1cfd53075d57` | fix(qwen4): keep CUDA builds linking with the deferred HC write | `0001-rebase-on-main.patch` |
| `dfdffb63cb25` | Fix post-rebase test integration | `0001-rebase-on-main.patch` |
| `8769aab3e770` | Keep MTP boundary before prefetched Qwen input staging | Upstream `f2e60304a` repairs the tail before staging, including the prefetched path |
| `669977dd9f05` | Link Qwen memory test with Darwin image frameworks | `0001-rebase-on-main.patch` |
| `68bf2b2eed34` | kv cache: load the longer of the prompt-text and rendered-token disk hits | `0001-rebase-on-main.patch` |
| `4f75c543f017` | Restore queued V4.1 decode paths after the main rebase | `0005-restore-v41-decode-paths.patch` |

| `3fb1075b` | Restore merged Metal shader helpers and rotated attention variant | `0007-repair-merged-metal-shaders.patch` |

The active integration patch carries 23 of the 24 original fixes. Upstream
handles the Qwen MTP staging boundary. The V4.1 restoration and Metal shader
repair are separate steps. Earlier recipes and their tree pins remain in
`archive/20261031/`, `archive/20261109/`, and the Edge history at `25af7254`.
