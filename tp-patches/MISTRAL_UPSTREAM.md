# Mistral Nano upstream submission plan

Use one PR from `mistral+main` to `antirez/ds4:main`. Keep the Edge series
and this directory local to the integration branch.

The [source audit and commit map](MISTRAL_REVIEW.md) cover the original review
candidate; the [PR draft](MISTRAL_PR.md) and [validation procedure](MISTRAL_VALIDATION.md)
cover the current head.
The [Metal results](validation-20261223/README.md) document a packed prefill
parity failure. The current branch adds a serial mode for the independent
session API, but a quality-mode cancellation comparison remains outside the
existing tolerance. Resolve or explicitly scope this limitation and repeat
the affected checks before submission.

1. Fetch upstream main and confirm the base is still `dd23541a`. If it moved,
   replay the review commits in order, resolve changes in the owning commit,
   regenerate the combined patch and repeat the Edge rebuild.
2. Review each commit against nearby upstream code. Keep the existing C naming,
   indentation, error handling and Metal fallback paths. Check provenance and
   current upstream disposition for every borrowed PR before submission.
   Pay particular attention to BF16 dispatch, checkpoint and parser
   changes that can affect other models.
3. Review the standalone adaptations. Direct KV writes from #1471 stay in Edge. The native prefill API is present, while the initial
   burst scheduler depends on Edge. Check EOS retention against upstream
   rewind semantics and confirm live vision fingerprint isolation. Disk image migration is Edge-only.
4. Build both endpoints and run model-free checks.
   Compare parity, speculative rollback, sampled controls, image sessions,
   cancellation and cache restart against main. Check individual commits
   for buildability before asking for review.
5. Benchmark main and the candidate on the same hardware, model, quantization
   and prompts. Report repetitions and variance for prompt processing,
   first token, single-session decode and batched throughput. Separate
   regressions and memory costs from gains. Keep historical Edge measurements
   separate from standalone results.
6. Verify the patch tree against the branch and the rebuilt Edge tree against
   its pin. Push only the review branch to the fork when ready. Open one PR
   describing the measured gains, tradeoffs, fallback controls, contributor
   credits and outstanding platform coverage.
