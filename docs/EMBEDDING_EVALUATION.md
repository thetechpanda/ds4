# Embedding dilution and input-cap evaluation

Status: evaluation protocol with a Python runner for cap checks, controlled
synthetic sweeps and document-level labelled-corpus retrieval. The runner does
not implement answer-span metrics or automatic cap selection. The default cap of 8192 is an operational ceiling, not an
established optimal chunk size.

## Questions and evidence

Test these claims separately:

1. All accepted input tokens contribute, including tokens after position 2560.
2. The configured per-input limit is enforced without silent truncation.
3. Adding irrelevant content can reduce retrieval quality for a relevant passage.
4. A particular chunk size offers a useful quality/storage tradeoff on our corpus.

A synthetic experiment can establish the first two and illustrate the third.
Only a representative, labelled retrieval evaluation can support the fourth.
Do not require every query's cosine score to decrease monotonically with length.

## Fixed setup

- Record the server revision, recipe target tree, full embedding model ID,
  GGUF filename/quantization, dimensions, context and
  `DS4_EMBEDDING_INPUT_CAP`. Do not compare scores across model IDs.
- Reuse one running model server. Do not load another full model alongside it.
  Restart sequentially if a different context or cap is needed.
- Use `encoding_format: "base64"`, decode little-endian float32, and verify
  dimension, finite values and L2 norm within 1e-5 of one.
- Use fixed corpus snapshots and seed 42 for sampling. Store generated inputs,
  token IDs/counts, labels, queries, scores, ranks and response status as artifacts.
- The Python runner gets counts from the loaded server's successful
  `usage.prompt_tokens` or explicit overflow error. It never opens a GGUF or
  launches another executable. This avoids a concurrent model mapping, but is
  not an independent tokenizer-parity test. Position fixtures use repeated
  space-prefixed words; HTTP does not expose IDs, so multiset equality remains
  a recorded fixture assumption rather than an independently verified fact.


## A. Correctness and cap checks

Run against a rebuilt server with context at least 8193 and cap 8192. Construct
ordinary text fixtures with exactly the counts below, verified by tokenization.
Adjust text until the count matches; never infer counts from repetition alone.

| Input | Expected result |
| --- | --- |
| 8191 tokens | HTTP 200; usage 8191 |
| 8192 tokens | HTTP 200; usage 8192 |
| 8193 tokens | HTTP 400; no embedding vector |
| Batch of two 5000-token inputs | HTTP 200; two vectors; total usage 10000 |
| Batch containing 8192 and 8193 tokens | HTTP 400; no partial success response |

After sequential restarts, repeat with cap 2048/context 8192 and cap 8192/context
4096: the effective limits must be 2048 and 4096 respectively. Check their exact
limit and limit+1. Verify unset cap defaults to 8192 and invalid values (`0`,
`-1`, `abc`, integer overflow) fail startup before loading the inference engine.
Existing model-free `test_embedding_input_limit` covers the parser and bounds;
these HTTP cases cover configuration wiring, tokenization and request handling.

For tail contribution, create a shared prefix exceeding 2560 tokens and two
same-length, clearly different suffixes (for example cooking versus networking).
Keep total counts at or below 8192. Assert the token IDs before the suffix are
identical and the suffix token IDs differ. Compare the full vectors and compare
query scores against each suffix alone. The full vectors must differ in float32
bytes; record L2 distance and query-score changes. This rejects prefix-only
truncation for these fixtures, without asserting which query must rank higher.

Also generate two different permutations of exactly the same token multiset,
with the distinctive topic first versus after token 2560. Verify token multiset
equality after tokenizing the complete texts; otherwise repair the fixtures.
Their vectors must agree within L2 distance 1e-5. Raw token-mean pooling has no
position dependence; a material difference indicates a correctness problem.
Use several distinct prefix/suffix pairs so a single degenerate fixture cannot
be mistaken for broad evidence.

## B. Controlled dilution experiment

Select at least 30 passages spanning different topics, each approximately 128
or 256 tokens, and write two queries per passage: one with lexical overlap and
one paraphrase without copying a distinctive phrase. Include hard negatives
sharing query terms but lacking the answer. Have labels reviewed before scoring.

For each passage, create total lengths 256, 512, 1024, 2048, 4096 and 8192 tokens,
where the passage fits. Fill the remaining space with seeded samples of real
unrelated paragraphs, using at least five filler draws. Place the passage at the
start, middle and end. Use identical filler content across positions. Verify
actual counts and token multisets; record any boundary-induced differences.
Use repeated filler only as an additional algebra sanity check, never as the
sole retrieval benchmark.

For every query and length, compare its positive document against the same
number of negatives, constructed with the same length/position/filler policy.
Do not vary candidate count with length. Record:

- Positive cosine, hardest-negative cosine and their margin.
- Positive rank, reciprocal rank, Recall@1 and Recall@5 (or all labelled positives
  when there is more than one).
- The positive's similarity to its passage-only vector and filler-only vector.
- Actual total tokens and relevant-span tokens; raw vector and response sizes.

For a positive document, also embed a paired control replacing the relevant
passage with unrelated text of matched token length. Report the query-score
difference between the positive and its paired control. This measures the
passage's incremental effect rather than conflating it with filler similarity.

Plot the metrics against actual token count, grouped by lexical/paraphrase query
and target position. Use paired differences across lengths and bootstrap 95%
confidence intervals by source document (keep its queries, positions and filler
draws together). A falling relevance margin or Recall@k supports dilution on
this sample. Stable or improved results are valid findings; do not discard them.
Position alone should not affect a token-mean vector when token multisets match.

## What the dilution number means

Let R be the sum of relevant token vectors and F the sum of filler token vectors.
For this implementation, the returned vector is:

    e(document) = (R + F) / ||R + F||
    cosine(query, document) = q . (R + F) / ||R + F||

Here q is the unit query vector. Dividing the sum by the number of tokens before
normalizing gives the same result. If the relevant span contains m of N tokens,
its share of the unnormalized mean's token weights is m/N:

| Total tokens N | 256-token passage share |
| --- | ---: |
| 512 | 50% |
| 1024 | 25% |
| 2048 | 12.5% |
| 4096 | 6.25% |
| 8192 | 3.125% |

This is not a retained-meaning percentage or a predicted cosine drop. Token
norms, directions, repetition and filler/query similarity determine the actual
score. The normalized passage-only and filler-only API vectors have lost their
original sum magnitudes: do not weight and add those unit vectors to claim an
exact reconstruction of the whole-document vector.

## C. Choose a cap with held-out corpus retrieval

Use at least 200 independently labelled queries over a representative document
corpus, grouped by source document and topic. Include lexical, paraphrase,
short-fact and multi-sentence queries, with relevant spans at different document
positions. Split tuning and held-out evaluation by source document; keep related
or duplicate documents together. Do not select the cap using held-out results.

On the tuning set, sweep maximum chunk lengths 256, 512, 1024, 2048, 4096 and
8192 tokens, plus passage-only gold chunks as a diagnostic reference.
Split at paragraph/sentence boundaries where possible, then verify and enforce
the true token maximum. Use 12.5% overlap for every size, rounded to whole tokens.
Preserve document IDs and source spans. Embed each chunk separately, using the
same unchanged query embeddings for every run. Include an unchunked baseline
only for documents that fit, reporting any excluded documents explicitly.

Retrieve chunks, deduplicate by parent document for document-level metrics, and
also report passage hit rate (a retrieved chunk must contain the labelled answer
span). Evaluate the same source documents at every size. Report Recall@5,
Recall@10, MRR@10, vector count, total embedded tokens, raw index-vector bytes,
embedding time and query/search latency. Report per-query-category results so
high lexical recall cannot hide poor paraphrase retrieval.

Pre-register these selection rules before scoring:

1. Primary metric: document Recall@5. Reject sizes more than two percentage
   points below the best tuning result (an application tolerance, not a physical
   constant); require passage Recall@5 to meet the same tolerance and inspect
   category-specific regressions.
2. Among remaining sizes, select the one with the smallest measured index bytes
   that meets the application's explicit latency budget. Break ties with MRR@10.
3. Validate the single selected size on held-out queries, comparing it with the
   predeclared 8192 baseline using a paired, document-cluster bootstrap. To claim
   noninferiority, the lower 95% confidence bound for the Recall@5 difference
   must exceed -0.02. An inconclusive interval calls for more labelled data, not
   a claim of equivalence. Report both document and passage outcomes.

A global cap prevents excessive averaging; the chosen retrieval chunk size is
an indexing policy and may be smaller. Returning HTTP 400 does not perform that
chunking for the caller. If no size yields acceptable paraphrase retrieval,
record that the raw token-mean method is inadequate for that use case rather
than attempting to repair it solely by changing the cap.

## Result artifact and completion criteria

Save `manifest.json` with setup and dataset hashes, `cases.jsonl` with actual
inputs/token counts and per-case scores/ranks, and `summary.csv` with:

    model_id, split, chunk_max_tokens, actual_tokens_mean, query_category,
    document_recall_5, passage_recall_5, mrr_10, margin_mean,
    vector_count, vector_bytes, embedded_tokens, embed_seconds, search_p95_ms

Retain query/document IDs, relevant spans, candidate sets, seeds and tie-breaking
rules (stable document/chunk ID order) so results can be independently recomputed.
Keep correctness pass/fail separate from quality measurements. Publish confidence
intervals and exclusion counts with the summary. Do not claim an ideal cap until
part C has been run; do not describe this design document as a completed benchmark.


## Run the Python evaluation

Use an already running server with this embedding patch. No additional model
process is started. The full sweep uses five filler draws; start with one:

```sh
python3 tests/run_embedding_evaluation.py --url http://127.0.0.1:8000 --context 204000 --draws 1 --out /tmp/embedding-evaluation
```

Use `--independent-filler` for the harder variant: each candidate document gets
its own seeded background, held fixed across positions and nested across token
budgets. The default shared-background run isolates signal dilution but makes
ranking unusually easy. Independent backgrounds add distractor variation; both
remain synthetic stress tests, not production-quality estimates.

For a server already configured with cap 65536 and context at least 65537:

```sh
python3 tests/run_embedding_evaluation.py --url http://127.0.0.1:18000 --cap 65536 --context 65537 --sizes 8192,16384,32768,65536 --draws 1 --independent-filler --out /tmp/embedding-evaluation-64k
```

The larger server cap is an isolated process setting, not a change to the default.
The script does not start/restart servers or change their environment.

Pass the server's actual `--context` and `--cap` values. For just cap and tail
checks, add `--skip-synthetic`. Output directories must not already exist.
The script saves `manifest.json`, `cases.jsonl` (including responses/vectors),
`metrics.csv` and `summary.json`. Token-count helper requests are not counted
in the summary's `http_requests` total. Correctness failures exit nonzero;
quality measurements do not require monotonic degradation. The six synthetic
topics and controlled filler illustrate behavior; they are not the representative
labelled corpus described above. Recall@5 is easy with only six synthetic topics;
inspect Recall@1, MRR, margin and paired-control score as well.

To evaluate a real corpus, use `--skip-synthetic --corpus corpus.json` with:

```json
{
  "documents": [
    {"id": "network", "text": "Routers forward packets between networks."},
    {"id": "bread", "text": "Yeast produces gas that makes bread rise."}
  ],
  "queries": [
    {"id": "q1", "text": "Why does bread rise?", "relevant": ["bread"], "category": "lexical"},
    {"id": "q2", "text": "What directs traffic between networks?", "relevant": ["network"], "category": "paraphrase"}
  ]
}
```

Corpus chunking uses whitespace boundaries, verified token upper bounds and
approximately 12.5% token overlap. It fails clearly if a single word exceeds the
cap. Retrieval deduplicates chunks by document. Confidence intervals resample
source-document clusters (queries sharing relevant documents stay together),
comparing each size with the largest requested size. A single source produces
no confidence interval. Run tuning and held-out files separately with fixed
sizes; the script makes no automatic cap recommendation. It does not manage
server restarts, startup-invalid-setting tests, answer-span recall or latency
budget selection; those remain the additional protocol steps above.

Model-free runner tests:

```sh
python3 -m unittest discover -s tests -p test_embedding_evaluation.py
```


## Recorded long-input stress run (11 November 2026)

Model: `Swift-1.5-Qwen3.8-Flash-Next-DS4.gguf`, 2560 dimensions, base/no vision.
Apple M5 Max, 128 GiB RAM; isolated server context 65537, prefill chunk 512,
process-local cap 65536. The default 8192 cap was not changed. Model ID:

`ds4-token-mean-v1-e23c6f7d8e45f6c1252fd5a658b7e3ba7daf828eeb06caca830bf981c381fa39_base_novision`

Independent filler, seed 42, one draw, six topics, two queries per topic
(lexical and paraphrase), three passage positions. Each row contains 36 query/
position observations; these are repetitions of 12 queries, not 36 independent
samples. The relevant passage is short (the built-in topic paragraph), not a
256-token gold chunk. Candidates all have matching length budgets.

| Token budget | Actual tokens | Lexical top-1 | Paraphrase top-1 | Combined top-1 | MRR@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| 8192 | 8191–8192 | 33.3% | 0.0% | 16.7% | 0.475 |
| 16384 | 16383–16384 | 33.3% | 33.3% | 33.3% | 0.522 |
| 32768 | 32767–32768 | 44.4% | 16.7% | 30.6% | 0.472 |
| 65536 | 65535–65536 | 16.7% | 0.0% | 8.3% | 0.417 |

The matched-control incremental score approximately halves for each doubling of
input length. Rank metrics are noisy and do not decline monotonically. The 64k
run retrieves the correct document first for only 8.3% of these observations;
uniform random top-1 among six candidates would average 16.7%. This is descriptive,
not a statistically established below-chance claim. These results demonstrate
vulnerability to unrelated background variation, not a production quality estimate
or proof that 16k/32k is optimal. A representative held-out corpus is still needed.

Cap boundary (65536 accepted/65537 rejected), batch cap, tail contribution and
position smoke checks all passed. Token counts came from server usage/errors;
no model file was opened by the Python runner. The isolated server was stopped
after the run. Raw HTTP cases, manifest, CSV and summary were saved under
`/tmp/ds4-embedding-64k-independent/` on the test machine.
