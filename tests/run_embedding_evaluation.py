#!/usr/bin/env python3
"""Measure token-mean embedding dilution; stdlib only. See --help and docs.

Synthetic results illustrate behavior, not an optimal production cap. The runner
never restarts a server or loads a second inference engine. HTTP failures and
correctness failures exit nonzero; quality scores are observations, not gates.
"""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys
import time

from test_server_embeddings import decode_vector, discover_embedding_model, post_embedding


class Tokenizer:
    """Use the loaded server's token counts; never open a model or run a CLI.

    Counts come from successful usage or the server's explicit overflow error.
    This tests server behavior, not independent tokenizer implementation parity.
    """
    def __init__(self, url, model, timeout):
        self.url, self.model, self.timeout = url, model, timeout
        self.cache = {}

    def count(self, text):
        if not text:
            return 0
        if text not in self.cache:
            status, _, data = post_embedding(self.url,
                {"model": self.model, "input": text, "encoding_format": "base64"},
                self.timeout)
            if status == 200:
                count = data["usage"]["prompt_tokens"]
            else:
                message = (data or {}).get("error", {}).get("message", "")
                match = re.search(r"embedding input\[0\] has (\d+) tokens;", message)
                if status != 400 or not match:
                    raise RuntimeError(f"cannot obtain server token count: {status} {data}")
                count = int(match.group(1))
            self.cache[text] = count
        return self.cache[text]


def dot(a, b):
    if len(a) != len(b):
        raise ValueError("vector dimensions differ")
    return math.fsum(x * y for x, y in zip(a, b))


def ranking(query, candidates):
    return sorted(((key, dot(query, vector)) for key, vector in candidates.items()),
                  key=lambda item: (-item[1], item[0]))


def retrieval_metrics(ranked_ids, relevant):
    relevant = set(relevant)
    if not relevant:
        raise ValueError("query requires at least one relevant item")
    first = next((i for i, key in enumerate(ranked_ids, 1) if key in relevant), None)
    return {"recall_1": len(set(ranked_ids[:1]) & relevant) / len(relevant),
            "recall_5": len(set(ranked_ids[:5]) & relevant) / len(relevant),
            "recall_10": len(set(ranked_ids[:10]) & relevant) / len(relevant),
            "mrr_10": 1 / first if first and first <= 10 else 0.0,
            "rank": first}


def paired_interval(differences, seed=42, draws=1000):
    """Cluster bootstrap: resample source groups, retaining all their query rows."""
    if len(differences) < 2:
        return None  # One source cannot estimate between-source uncertainty.
    groups = sorted(differences)
    rng = random.Random(seed)
    values = []
    for _ in range(draws):
        sampled = [x for key in rng.choices(groups, k=len(groups)) for x in differences[key]]
        values.append(statistics.mean(sampled))
    values.sort()
    return [values[int(0.025 * (draws - 1))], values[int(0.975 * (draws - 1))]]


def filler_words(filler, size, seed, draw, source=None):
    offset = int.from_bytes(hashlib.sha256(source.encode()).digest()[:8], "big") if source else 0
    rng = random.Random(seed + draw + offset)
    sentences = " ".join(filler).split(". ")
    return " ".join(rng.choice(sentences).rstrip(".") + "."
                    for _ in range(size // 4 + 20)).split()


def fit_words(tokenizer, words, budget, build=lambda s: s):
    """Return a verified fitting prefix; token counts need not equal word counts."""
    lo, hi = 0, len(words)
    if tokenizer.count(build("")) > budget:
        raise ValueError("required passage exceeds requested token budget")
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if tokenizer.count(build(" ".join(words[:mid]))) <= budget:
            lo = mid
        else:
            hi = mid - 1
    text = build(" ".join(words[:lo]))
    if tokenizer.count(text) > budget:
        raise AssertionError("fixture exceeds token budget")
    return text, lo


def chunks(text, cap, tokenizer, overlap=0.125):
    """Whitespace chunks with approximate token overlap and exact upper bounds."""
    words = text.split()
    result, start = [], 0
    while start < len(words):
        chunk, used = fit_words(tokenizer, words[start:], cap)
        if used == 0:
            raise ValueError("a whitespace-delimited word exceeds chunk cap")
        result.append(chunk)
        if start + used == len(words):
            break
        target = int(cap * overlap)
        # Keep a suffix whose *measured* tokens fit the overlap budget.
        _, keep = fit_words(tokenizer, list(reversed(words[start:start + used])),
                            target, lambda s: " ".join(reversed(s.split())))
        start += max(1, used - keep)
    return result


class Runner:
    def __init__(self, args, tokenizer, model, dims):
        self.args, self.tokenizer, self.model, self.dims = args, tokenizer, model, dims
        self.cache = {}
        self.failures = []
        self.rows = []
        self.calls = 0
        self.out = Path(args.out)
        self.out.mkdir(parents=True, exist_ok=False)
        self.cases = (self.out / "cases.jsonl").open("w", encoding="utf-8")

    def record(self, **case):
        self.cases.write(json.dumps(case, ensure_ascii=False, allow_nan=False) + "\n")
        self.cases.flush()

    def check(self, name, condition, **detail):
        self.record(kind="correctness", name=name, passed=bool(condition), **detail)
        print(("PASS " if condition else "FAIL ") + name, flush=True)
        if not condition:
            self.failures.append(name)

    def request(self, texts):
        status, raw, data = post_embedding(self.args.url,
            {"model": self.model, "input": texts, "encoding_format": "base64"},
            self.args.timeout)
        counts = [self.tokenizer.count(s) for s in (texts if isinstance(texts, list) else [texts])]
        self.calls += 1
        self.record(kind="http", inputs=texts, token_counts=counts, status=status,
                    response=data, response_bytes=len(raw))
        if status == 200:
            if data["model"] != self.model or data["usage"]["prompt_tokens"] != sum(counts):
                raise AssertionError("model/token usage mismatch: use the server's matching GGUF")
            items = data["data"]
            if [x["index"] for x in items] != list(range(len(counts))):
                raise AssertionError("embedding response indices/count differ")
            for item in items:
                v = decode_vector(item["embedding"], self.dims)
                if not all(math.isfinite(x) for x in v) or abs(dot(v, v) - 1) > 2e-5:
                    raise AssertionError("nonfinite or non-unit embedding")
        return status, data

    def embed(self, text):
        if text not in self.cache:
            started = time.perf_counter()
            status, data = self.request(text)
            if status != 200:
                raise RuntimeError(f"embedding returned {status}: {data}")
            self.cache[text] = decode_vector(data["data"][0]["embedding"], self.dims)
            self.record(kind="timing", text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                        seconds=time.perf_counter() - started)
        return self.cache[text]

    def exact(self, n):
        # Validate this fixture rather than assuming how the GGUF tokenizes it.
        text = " x" * n
        if self.tokenizer.count(text) != n:
            raise ValueError("this tokenizer does not map repeated ' x' to one token; "
                             "use --skip-cap and supply model-specific boundary fixtures")
        return text

    def correctness(self):
        limit = min(self.args.cap, self.args.context)
        for n in sorted({max(1, limit - 1), limit, limit + 1}):
            status, data = self.request(self.exact(n))
            self.check(f"boundary-{n}", status == (200 if n <= limit else 400)
                       and (n <= limit or "data" not in data), status=status)
        each = limit // 2 + 1
        if each <= limit:
            status, data = self.request([self.exact(each)] * 2)
            self.check("cap-is-per-input", status == 200, status=status)
        status, data = self.request([self.exact(limit), self.exact(limit + 1)])
        self.check("mixed-batch-rejected", status == 400 and "data" not in data, status=status)

    def tail(self):
        if min(self.args.cap, self.args.context) < 2700:
            self.record(kind="skip", name="tail-after-2560", reason="effective limit below 2700")
            return
        prefix = self.exact(2600)
        a = prefix + " Cooking soup requires onions carrots and simmering broth." * 3
        b = prefix + " Network routing requires packets switches and firewall configuration." * 3
        if self.tokenizer.count(prefix) <= 2560:
            raise AssertionError("tail fixture prefix is too short")
        va, vb = self.embed(a), self.embed(b)
        self.check("tail-after-2560-contributes", va != vb,
                   distance=math.sqrt(math.fsum((x-y)**2 for x, y in zip(va, vb))))
        # Ordinary repeated space-prefixed words permit a multiset-controlled permutation.
        first = " kitchen" * 50 + prefix
        last = prefix + " kitchen" * 50
        if self.tokenizer.count(first) != self.tokenizer.count(last):
            raise AssertionError("position fixtures have unequal token counts")
        self.record(kind="fixture_assumption", name="position-token-multiset",
                    note="Repeated space-prefixed words; token IDs are not exposed by HTTP.")
        distance = math.sqrt(math.fsum((x-y)**2 for x, y in zip(self.embed(first), self.embed(last))))
        self.check("mean-is-position-invariant", distance <= 1e-5, distance=distance)

    def synthetic(self):
        samples = [
            ("network", "Network routers forward packets between subnets. A firewall filters incoming connections using security rules.", "How does a router forward network packets?", "What directs traffic between separate computer networks?"),
            ("bread", "Bread dough rises because yeast ferments sugars and releases carbon dioxide. Kneading develops gluten for structure.", "Why does yeast make bread dough rise?", "What creates gas bubbles in a loaf before baking?"),
            ("battery", "A lithium battery stores energy through reversible chemical reactions. Excessive heat accelerates degradation and shortens its useful life.", "How does heat affect lithium battery degradation?", "Why does a rechargeable cell wear out faster at high temperature?"),
            ("garden", "Tomato plants need sunlight and well drained soil. Consistent watering prevents stress while mulch reduces evaporation from the roots.", "Why use mulch when watering tomato plants?", "What keeps moisture around vegetable roots from escaping?"),
            ("database", "A database index speeds up lookups by storing ordered keys. Additional indexes consume disk space and increase the cost of writes.", "How do database indexes affect writes and lookups?", "What is the storage tradeoff for faster record searches?"),
            ("telescope", "A telescope collects light using a lens or mirror. A larger aperture gathers more light and improves observation of faint stars.", "How does telescope aperture affect faint stars?", "Why can a wider astronomical instrument reveal dimmer objects?"),
        ]
        filler = ("The committee reviewed the annual schedule and arranged another meeting. "
                  "Visitors followed the marked walkway past the exhibition building. "
                  "The delivery arrived on Tuesday with boxes and printed forms. "
                  "A report described seasonal attendance and routine maintenance. ").split()
        baseline = {key: self.embed(passage) for key, passage, _, _ in samples}
        queries = [(key, category, self.embed(q)) for key, _, lex, para in samples
                   for category, q in [("lexical", lex), ("paraphrase", para)]]
        for size in self.args.sizes:
            for draw in range(self.args.draws):
                shared_words = filler_words(filler, size, self.args.seed, draw)
                for position in ["start", "middle", "end"]:
                    vectors, controls, texts = {}, {}, {}
                    for key, passage, _, _ in samples:
                        words = (filler_words(filler, size, self.args.seed, draw, key)
                                 if self.args.independent_filler else shared_words)
                        def build(s, passage=passage):
                            w = s.split(); mid = len(w)//2
                            return {"start": passage + " " + s,
                                    "middle": " ".join(w[:mid]) + " " + passage + " " + " ".join(w[mid:]),
                                    "end": s + " " + passage}[position]
                        text, _ = fit_words(self.tokenizer, words, size, build)
                        texts[key] = text
                        vectors[key] = self.embed(text)
                        # Replace it with unrelated prose; enforce equal total token counts.
                        replacement, _ = fit_words(self.tokenizer, words,
                                                   self.tokenizer.count(passage))
                        control = text.replace(passage, replacement, 1)
                        target = self.tokenizer.count(text)
                        if self.tokenizer.count(control) > target:
                            control, _ = fit_words(self.tokenizer, control.split(), target)
                        for _ in range(16):
                            delta = target - self.tokenizer.count(control)
                            if delta == 0:
                                break
                            if delta < 0:
                                raise ValueError("matched control padding overshot token count")
                            control += " x" * delta
                        if self.tokenizer.count(control) != target:
                            raise ValueError("could not construct token-matched paired control")
                        controls[key] = self.embed(control)
                    for key, category, query in queries:
                        ranked = ranking(query, vectors)
                        metrics = retrieval_metrics([x[0] for x in ranked], [key])
                        positive = dot(query, vectors[key])
                        row = dict(suite="synthetic", chunk_max_tokens=size, draw=draw,
                            position=position, source_id=key, query_category=category,
                            actual_tokens=self.tokenizer.count(texts[key]),
                            passage_tokens=self.tokenizer.count(next(s[1] for s in samples if s[0] == key)),
                            positive_cosine=positive,
                            margin=positive-max(score for doc, score in ranked if doc != key),
                            incremental_score=positive-dot(query, controls[key]),
                            passage_similarity=dot(vectors[key], baseline[key]), **metrics)
                        self.rows.append(row)
                        self.record(kind="retrieval", candidates=ranked, **row)
                    print(f"synthetic size={size} draw={draw} position={position}", flush=True)
        print("Synthetic filler is deliberately controlled; use --corpus for cap selection.", flush=True)

    def corpus(self, path):
        data = json.loads(Path(path).read_text())
        documents = {x["id"]: x["text"] for x in data["documents"]}
        if len(documents) != len(data["documents"]) or not documents:
            raise ValueError("document IDs must be unique and nonempty")
        self.record(kind="corpus", dataset=data)
        queries = data["queries"]
        if not queries or len({q["id"] for q in queries}) != len(queries):
            raise ValueError("queries must be nonempty with unique IDs")
        for q in queries:
            if not q["relevant"] or not set(q["relevant"]) <= documents.keys():
                raise ValueError("query relevance labels must reference existing documents")
        # Queries sharing a relevant source stay together in the bootstrap.
        connected = {key: key for key in documents}
        def root(key):
            while connected[key] != key:
                key = connected[key]
            return key
        for q in queries:
            for key in q["relevant"][1:]:
                connected[root(key)] = root(q["relevant"][0])
        for size in self.args.sizes:
            candidates, parents = {}, {}
            started = time.perf_counter()
            for doc_id, text in documents.items():
                for index, chunk in enumerate(chunks(text, size, self.tokenizer)):
                    key = f"{doc_id}:{index:08d}"
                    candidates[key] = self.embed(chunk)
                    parents[key] = doc_id
                    self.record(kind="chunk", chunk_max_tokens=size, chunk_id=key,
                                source_id=doc_id, text=chunk, tokens=self.tokenizer.count(chunk))
            index_seconds = time.perf_counter() - started
            for q in queries:
                query = self.embed(q["text"])
                started = time.perf_counter()
                ranked = ranking(query, candidates)
                unique = list(dict.fromkeys(parents[key] for key, _ in ranked))
                search_seconds = time.perf_counter() - started
                row = dict(suite="corpus", chunk_max_tokens=size,
                    query_id=q["id"], source_id=root(q["relevant"][0]),
                    query_category=q.get("category", "unspecified"),
                    vector_count=len(candidates), vector_bytes=len(candidates)*self.dims*4,
                    index_seconds=index_seconds, search_seconds=search_seconds,
                    **retrieval_metrics(unique, q["relevant"]))
                self.rows.append(row)
                self.record(kind="retrieval", candidates=ranked, parents=parents, **row)
            print(f"corpus size={size} vectors={len(candidates)}", flush=True)

    def finish(self):
        fields = sorted({k for row in self.rows for k in row})
        with (self.out / "metrics.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fields)
            writer.writeheader(); writer.writerows(self.rows)
        grouped = defaultdict(list)
        for row in self.rows:
            grouped[(row["suite"], row["chunk_max_tokens"], row["query_category"])].append(row)
        summary = []
        for (suite, size, category), rows in sorted(grouped.items()):
            record = dict(suite=suite, chunk_max_tokens=size, query_category=category, cases=len(rows))
            for metric in ["recall_1", "recall_5", "recall_10", "mrr_10", "margin", "incremental_score"]:
                values = [r[metric] for r in rows if metric in r]
                if values:
                    record[metric] = statistics.mean(values)
            baseline = [r for r in self.rows if r["suite"] == suite
                        and r["chunk_max_tokens"] == max(self.args.sizes)
                        and r["query_category"] == category]
            def identity(row):
                return (row.get("query_id"), row["source_id"], row.get("draw"), row.get("position"))
            reference = {identity(r): r for r in baseline}
            for metric in ["recall_5", "mrr_10"]:
                differences = defaultdict(list)
                for row in rows:
                    base = reference.get(identity(row))
                    if base is not None:
                        differences[row["source_id"]].append(row[metric] - base[metric])
                record[metric + "_difference_ci95_vs_largest"] = paired_interval(
                    differences, self.args.seed)
            summary.append(record)
        with (self.out / "summary.json").open("w") as out:
            json.dump(dict(correctness_failures=self.failures, http_requests=self.calls,
                           quality=summary, recommendation=None,
                           note="No automatic cap recommendation. CIs compare paired source clusters to the largest size; synthetic topics are only a demonstration. Corpus metrics are document-level, not answer-span recall."),
                      out, indent=2, allow_nan=False)
        self.cases.close()
        return 1 if self.failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--out", required=True, help="new output directory (never overwritten)")
    parser.add_argument("--sizes", default="256,512,1024,2048,4096,8192")
    parser.add_argument("--cap", type=int, default=8192, help="server's configured cap")
    parser.add_argument("--context", type=int, default=32768, help="server's actual context")
    parser.add_argument("--draws", type=int, default=5)
    parser.add_argument("--independent-filler", action="store_true",
                        help="use independent filler per document instead of a shared background")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--skip-cap", action="store_true")
    parser.add_argument("--skip-synthetic", action="store_true")
    parser.add_argument("--skip-tail", action="store_true")
    parser.add_argument("--corpus", help="JSON with documents and labelled queries (see docs)")
    args = parser.parse_args()
    try:
        args.sizes = sorted(set(map(int, args.sizes.split(","))))
        if not args.sizes or min(args.sizes) < 1 or min(args.cap, args.context, args.draws) < 1:
            parser.error("sizes, cap, context and draws must be positive")
        if max(args.sizes) > min(args.cap, args.context):
            parser.error("sizes must fit both cap and context")
        model, dims = discover_embedding_model(args.url, args.timeout)
        tokenizer = Tokenizer(args.url, model, args.timeout)
        runner = Runner(args, tokenizer, model, dims)
        manifest = dict(arguments=vars(args), model_id=model, dimensions=dims,
                        dataset_sha256=(hashlib.sha256(Path(args.corpus).read_bytes()).hexdigest()
                                        if args.corpus else None),
                        synthetic_is_demonstration=True,
                        boundary_configuration_is_user_declared=True,
                        token_count_source="server usage / explicit overflow errors",
                        token_ids_independently_verified=False)
        (runner.out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        try:
            if not args.skip_cap:
                runner.correctness()
            if not args.skip_tail:
                runner.tail()
            if not args.skip_synthetic:
                runner.synthetic()
            if args.corpus:
                runner.corpus(args.corpus)
        except Exception as exc:
            runner.failures.append(str(exc))
            runner.record(kind="error", message=str(exc))
            raise
        finally:
            status = runner.finish()
        print(f"Saved {runner.out}; correctness failures: {len(runner.failures)}")
        return status
    except (ValueError, OSError, RuntimeError, AssertionError) as exc:
        print(f"evaluation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
