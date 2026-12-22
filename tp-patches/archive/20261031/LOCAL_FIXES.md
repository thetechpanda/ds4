# Retained local bug fixes

These fixes are part of the experimental code tree even when they are not a clean upstream PR patch. The step column shows where each is carried. The larger `local-bundle` patches also contain feature and performance work; a future rebase must preserve the net behavior of every listed fix, rather than treating the bundle as disposable merge scaffolding.

| Original commit | Fix | Recipe step |
| --- | --- | --- |
| `4c8757e8a664` | fix: tool recovery on incomplete call, more logs | `0001-local-bundle-before-pr1147.patch` |
| `9e6ee4eff83e` | server: rewind stop-boundary draft tokens instead of leaking them | `0001-local-bundle-before-pr1147.patch` |
| `db930259e9d7` | server: serve a text-only continuation after a terminal rewind | `0001-local-bundle-before-pr1147.patch` |
| `cf6fb026813d` | Harden DSpark rewind fast path against stale handles | `0001-local-bundle-before-pr1147.patch` |
| `cdecef751ce1` | tests: fix eviction victim accounting in the live-state probe | `0001-local-bundle-before-pr1147.patch` |
| `2f02e84ee615` | Fix batched prefill decode starvation | `0001-local-bundle-before-pr1147.patch` |
| `13c30abf1de3` | Keep chat marker strings in message content out of the special-token path | `0001-local-bundle-before-pr1147.patch` |
| `a2e700323938` | Fix PNG decode variants and multimodal tool cache reuse | `0003-local-bundle-before-pr1177.patch` |
| `ec3010b85af8` | server: recover text prefixes after history rewrites | `0003-local-bundle-before-pr1177.patch` |
| `62efcd9fdfcf` | server: unterminated tool call defers to parse-failure recovery | `0007-local-bundle-before-pr1175.patch` |
| `4a07ccab61d1` | Replace invalid UTF-8 with U+FFFD in server JSON output | `0009-local-bundle-before-pr1169.patch` |
| `0c2c47cdd28d` | Avoid nearest_int overflow after a collapsed weighted quant fit | `0009-local-bundle-before-pr1169.patch` |
| `06f5de7bed84` | Preserve bounded cold cache prefixes for long API prompts | `0009-local-bundle-before-pr1169.patch` |
| `7c2b1a3d0fb6` | agent: stop a turn after repeated invalid tool calls | `0009-local-bundle-before-pr1169.patch` |
| `498b4facb315` | Fix Qwen tool-turn disk keys for reasoning-echo histories | `0009-local-bundle-before-pr1169.patch` |
| `1c248fd234a4` | server: let the memory-text tier survive images (fixes #1214) | `0009-local-bundle-before-pr1169.patch` |
| `fff9c632ef63` | Keep the disk KV checkpoint the next request loads when storing an evict snapshot | `0009-local-bundle-before-pr1169.patch` |
| `7db0ad8e312e` | Drop the evict-snapshot grace period and tighten protection tests | `0009-local-bundle-before-pr1169.patch` |
| `685d231d2e09` | server: preserve Qwen Responses final-answer cache reuse | `0009-local-bundle-before-pr1169.patch` |
| `1cfd53075d57` | fix(qwen4): keep CUDA builds linking with the deferred HC write | `0009-local-bundle-before-pr1169.patch` |
| `dfdffb63cb25` | Fix post-rebase test integration | `0011-fix-post-rebase-tests.patch` |
| `8769aab3e770` | Keep MTP boundary before prefetched Qwen input staging | `0013-fix-mtp-prefetch-boundary.patch` |
| `669977dd9f05` | Link Qwen memory test with Darwin image frameworks | `0014-fix-qwen-memory-link.patch` |
| `68bf2b2eed34` | kv cache: load the longer of the prompt-text and rendered-token disk hits | `0017-fix-longer-disk-cache-hit.patch` |

The individually named fix patches near the end of the recipe cover post-rebase test integration, MTP prefetch boundary order, Darwin Qwen memory test linking, and selection of the deeper disk-cache hit. Their tree checks ensure they are not accidentally dropped.
