import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from backend.app.services.ai_service import evaluate_candidate_answer


class TestAnswerEvaluator(unittest.TestCase):
    def test_empty_and_default_phrases_score_zero(self):
        res = evaluate_candidate_answer("Explain Redis caching.", "No answer provided")
        self.assertEqual(res["overall"], 0.0)
        self.assertEqual(res["evaluation_method"], "non_answer_guard")

    def test_exact_screenshot_question_echo_rejected(self):
        q = (
            "Discuss production observability: How do you design structured logging, "
            "distributed tracing (OpenTelemetry), and metrics aggregation to monitor "
            "microservices developed with Linux?"
        )
        echoed = (
            "Discuss production observability how do you design Structure logging "
            "distributed tracing and metric matrices aggregation to monitor microservices "
            "developed with Linux"
        )
        res = evaluate_candidate_answer(q, echoed)
        self.assertLessEqual(res["overall"], 8.0)
        self.assertEqual(res["quality_tier"], "invalid_echo_or_empty")

    def test_audio_check_and_filler_rejected(self):
        q = "What is the CAP theorem and PACELC theorem?"
        res = evaluate_candidate_answer(q, "Hello hello am I audible can you hear me testing mic")
        self.assertLessEqual(res["overall"], 10.0)
        self.assertEqual(res["quality_tier"], "invalid_echo_or_empty")

    def test_off_topic_buzzwords_penalized(self):
        q = "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels."
        ans = "We deploy PyTorch models using Docker containers, Kubernetes pods, Redis pubsub, and JWT tokens."
        res = evaluate_candidate_answer(q, ans)
        self.assertLessEqual(res["overall"], 25.0)
        self.assertEqual(res["quality_tier"], "wrong_or_offtopic")

    def test_technical_misconception_penalized(self):
        q = "Explain indexing strategies (B-Tree vs Hash) and transaction isolation levels."
        ans = "Hash indexes are best for range queries and sorting because B-Tree is O(1) lookup."
        res = evaluate_candidate_answer(q, ans)
        self.assertLessEqual(res["overall"], 35.0)
        self.assertEqual(res["quality_tier"], "wrong_or_offtopic")

    def test_strong_answer_with_brief_prompt_setup_scores_high(self):
        q = (
            "Discuss production observability: How do you design structured logging, "
            "distributed tracing (OpenTelemetry), and metrics aggregation to monitor "
            "microservices developed with Linux?"
        )
        ans = (
            "To design production observability for Linux microservices, I emit JSON structured logs "
            "to stdout and journald containing timestamp, service, severity, and trace_id so Fluent Bit "
            "forwards them to Loki. For distributed tracing I propagate W3C traceparent headers via "
            "OpenTelemetry SDKs and export OTLP spans through a Collector with tail sampling to Jaeger. "
            "For metrics aggregation Prometheus scrapes counters and histograms plus node_exporter cgroup "
            "stats to trigger Grafana alerts on p99 latency and SLO error budgets."
        )
        res = evaluate_candidate_answer(q, ans)
        self.assertGreaterEqual(res["overall"], 75.0)
        self.assertEqual(res["quality_tier"], "strong")

    def test_partial_answer_scores_moderately(self):
        q = "How do you design caching layers (Redis) and prevent Cache Stampede and Cache Avalanche?"
        ans = "We cache database reads in Redis with a TTL expiration and delete keys when records update."
        res = evaluate_candidate_answer(q, ans)
        self.assertGreaterEqual(res["overall"], 40.0)
        self.assertLessEqual(res["overall"], 72.0)
        self.assertEqual(res["quality_tier"], "partial")

    def test_coding_stub_and_working_solution(self):
        q = "Write a production-grade LRU (Least Recently Used) Cache class in Python supporting get(key) and put(key, value) in O(1) average time complexity."
        starter = (
            "class LRUCache:\n"
            "    def __init__(self, capacity: int):\n"
            "        self.capacity = capacity\n"
            "    def get(self, key: int) -> int:\n"
            "        pass\n"
            "    def put(self, key: int, value: int) -> None:\n"
            "        pass\n"
        )
        stub_res = evaluate_candidate_answer(q, starter, starter_code=starter)
        self.assertLessEqual(stub_res["overall"], 5.0)

        working = (
            "from collections import OrderedDict\n"
            "class LRUCache:\n"
            "    def __init__(self, capacity: int):\n"
            "        self.capacity = capacity\n"
            "        self.cache = OrderedDict()\n"
            "    def get(self, key: int) -> int:\n"
            "        if key not in self.cache:\n"
            "            return -1\n"
            "        self.cache.move_to_end(key)\n"
            "        return self.cache[key]\n"
            "    def put(self, key: int, value: int) -> None:\n"
            "        if key in self.cache:\n"
            "            self.cache.move_to_end(key)\n"
            "        self.cache[key] = value\n"
            "        if len(self.cache) > self.capacity:\n"
            "            self.cache.popitem(last=False)\n"
        )
        good_res = evaluate_candidate_answer(q, working, starter_code=starter)
        self.assertGreaterEqual(good_res["overall"], 75.0)
        self.assertEqual(good_res["quality_tier"], "strong")


if __name__ == "__main__":
    unittest.main()
