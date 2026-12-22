#!/usr/bin/env python3
"""Model-free correctness tests for the live evaluation runner."""
import base64
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run_embedding_evaluation as evaluation


class WordTokenizer:
    def count(self, text):
        return len(text.split())

    def ids(self, text):
        return text.split()


class EvaluationTests(unittest.TestCase):
    def runner(self, directory):
        args = SimpleNamespace(out=str(Path(directory) / 'results'),
            url='http://unused', timeout=1, cap=8, context=16, sizes=[2, 4], seed=42)
        return evaluation.Runner(args, WordTokenizer(), 'model', 2)

    def test_http_token_counts_include_rejected_inputs(self):
        calls = []
        def post(url, payload, timeout):
            calls.append(payload["input"])
            if payload["input"] == "too long":
                return 400, b"", {"error": {"message":
                    "embedding input[0] has 8193 tokens; expected 1..8192"}}
            return 200, b"", {"usage": {"prompt_tokens": 2}}
        with patch.object(evaluation, "post_embedding", post):
            tokenizer = evaluation.Tokenizer("http://unused", "model", 1)
            self.assertEqual(tokenizer.count("hello world"), 2)
            self.assertEqual(tokenizer.count("hello world"), 2)
            self.assertEqual(tokenizer.count("too long"), 8193)
            self.assertEqual(tokenizer.count(""), 0)
        self.assertEqual(calls, ["hello world", "too long"])

    def test_independent_filler_is_seeded_and_keeps_length_prefix(self):
        filler = "First topic has several words. Second subject has different words. Third subject is different again.".split()
        a = evaluation.filler_words(filler, 256, 42, 0, "a")
        b = evaluation.filler_words(filler, 256, 42, 0, "b")
        self.assertNotEqual(a, b)
        self.assertEqual(a, evaluation.filler_words(filler, 256, 42, 0, "a"))
        self.assertEqual(a, evaluation.filler_words(filler, 512, 42, 0, "a")[:len(a)])

    def test_ranking_ties_and_multiple_relevant_documents(self):
        ranked = evaluation.ranking((1, 0), {'z': (1, 0), 'a': (1, 0), 'b': (0, 1)})
        self.assertEqual([key for key, _ in ranked], ['a', 'z', 'b'])
        metrics = evaluation.retrieval_metrics(['a', 'z', 'b'], ['z', 'b'])
        self.assertEqual(metrics['recall_1'], 0)
        self.assertEqual(metrics['recall_5'], 1)
        self.assertEqual(metrics['mrr_10'], 0.5)

    def test_chunks_cover_source_and_enforce_limit(self):
        text = ' '.join('w%d' % i for i in range(17))
        chunks = evaluation.chunks(text, 4, WordTokenizer(), overlap=0.25)
        self.assertTrue(all(0 < len(c.split()) <= 4 for c in chunks))
        recovered = chunks[0].split()
        for chunk in chunks[1:]:
            words = chunk.split()
            self.assertEqual(recovered[-1], words[0])
            recovered += words[1:]
        self.assertEqual(recovered, text.split())

    def test_required_passage_cannot_be_silently_truncated(self):
        with self.assertRaises(ValueError):
            evaluation.fit_words(WordTokenizer(), ['filler'], 1,
                                 lambda s: 'required passage ' + s)

    def test_bootstrap_requires_multiple_sources_and_is_repeatable(self):
        self.assertIsNone(evaluation.paired_interval({'a': [0.1]}))
        data = {'a': [-0.1, 0], 'b': [0.2], 'c': [0.1, 0.3]}
        self.assertEqual(evaluation.paired_interval(data), evaluation.paired_interval(data))
        self.assertEqual(evaluation.paired_interval({'a': [0], 'b': [0]}), [0, 0])

    def fake_http(self, cap, usage_offset=0):
        def post(url, payload, timeout):
            inputs = payload['input']
            if isinstance(inputs, str):
                inputs = [inputs]
            counts = [len(s.split()) for s in inputs]
            if any(n > cap for n in counts):
                data = {'error': {'message': 'input cap'}}
                return 400, json.dumps(data).encode(), data
            vector = base64.b64encode(struct.pack('<2f', 1, 0)).decode()
            data = {'model': 'model', 'usage': {'prompt_tokens': sum(counts) + usage_offset},
                    'data': [{'index': i, 'embedding': vector} for i in range(len(inputs))]}
            return 200, json.dumps(data).encode(), data
        return post

    def test_boundary_batch_checks_and_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = self.runner(tmp)
            with patch.object(evaluation, 'post_embedding', self.fake_http(8)):
                runner.correctness()
            self.assertEqual(runner.finish(), 0)
            report = json.loads((runner.out / 'summary.json').read_text())
            self.assertEqual(report['correctness_failures'], [])
            self.assertEqual(report['http_requests'], 5)
            self.assertTrue((runner.out / 'cases.jsonl').read_text())

    def test_old_server_that_accepts_over_cap_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = self.runner(tmp)
            with patch.object(evaluation, 'post_embedding', self.fake_http(100)):
                runner.correctness()
            self.assertEqual(runner.finish(), 1)
            self.assertIn('boundary-9', runner.failures)
            self.assertIn('mixed-batch-rejected', runner.failures)

    def test_wrong_gguf_usage_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = self.runner(tmp)
            try:
                with patch.object(evaluation, 'post_embedding', self.fake_http(8, 1)):
                    with self.assertRaisesRegex(AssertionError, 'usage mismatch'):
                        runner.embed('some text')
            finally:
                runner.finish()

    def test_corpus_ranks_parents_once_and_exports_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = self.runner(tmp)
            dataset = {'documents': [{'id': 'a', 'text': 'cat cat cat cat cat'},
                                     {'id': 'b', 'text': 'dog dog dog dog dog'}],
                       'queries': [{'id': 'q1', 'text': 'cat', 'relevant': ['a']},
                                   {'id': 'q2', 'text': 'dog', 'relevant': ['b']}]}
            path = Path(tmp) / 'corpus.json'
            path.write_text(json.dumps(dataset))
            runner.embed = lambda text: (1, 0) if 'cat' in text else (0, 1)
            runner.corpus(path)
            self.assertTrue(all(row['recall_1'] == 1 for row in runner.rows))
            self.assertEqual(runner.finish(), 0)
            self.assertTrue((runner.out / 'metrics.csv').read_text())


if __name__ == '__main__':
    unittest.main()
