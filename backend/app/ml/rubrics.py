from typing import Dict, Any, List
import re

TOPIC_RUBRICS: List[Dict[str, Any]] = [
    {
        "id": "memory_gc",
        "is_coding": False,
        "topic_markers": [
            "memory model", "garbage collection", "memory management", "memory leak", "execution lifecycle"
        ],
        "solution_concepts": [
            "reference counting", "generational", "mark and sweep", "cycle", "cyclic", "heap", "stack",
            "gc", "tracemalloc", "profiler", "profiling", "valgrind", "heapdump", "weakref", "weak reference",
            "closure", "global", "cache", "unbounded", "gil", "gil", "allocation", "deallocation", "destructor",
            "finalizer", "object graph", "pymalloc", "arena", "retain", "dangling", "leak"
        ],
        "reference_answer": (
            "Objects are allocated on a private heap managed by reference counting combined with a generational "
            "cyclic garbage collector using mark-and-sweep across generations 0, 1, and 2. Memory leaks occur "
            "from unbounded caches, unclosed resources, global references, or reference cycles with finalizers. "
            "In production we diagnose leaks using heap snapshots, tracemalloc, or memory profilers, and prevent "
            "them with weakref, bounded LRU caches, context managers, and resource limits."
        ),
        "misconceptions": [
            r"\bgarbage collector\s+never\s+runs\b",
            r"\bstack\s+stores\s+all\s+large\s+objects\b",
        ],
    },
    {
        "id": "microservices_scalability",
        "is_coding": False,
        "topic_markers": [
            "distributed microservices", "low latency", "horizontal scalability", "fault tolerance", "traffic spikes"
        ],
        "solution_concepts": [
            "stateless", "load balancer", "autoscaling", "horizontal", "circuit breaker", "retry", "backoff",
            "jitter", "timeout", "bulkhead", "rate limit", "rate limiting", "queue", "kafka", "rabbitmq",
            "async", "cache", "redis", "cdn", "sharding", "partitioning", "replica", "read replica",
            "idempotent", "idempotency", "backpressure", "graceful degradation", "health check", "kubernetes",
            "hpa", "connection pool"
        ],
        "reference_answer": (
            "Keep microservices stateless behind load balancers with horizontal autoscaling, decouple heavy "
            "workloads asynchronously through message queues like Kafka or RabbitMQ, use Redis caching and "
            "database read replicas or sharding to reduce latency, and enforce fault tolerance via timeouts, "
            "exponential backoff retries with jitter, idempotency keys, circuit breakers, bulkheads, and rate limiting."
        ),
        "misconceptions": [
            r"\bvertical\s+scaling\s+alone\s+gives\s+unlimited\b",
            r"\bretry\s+immediately\s+without\s+backoff\b",
        ],
    },
    {
        "id": "concurrency_async",
        "is_coding": False,
        "topic_markers": [
            "synchronous vs asynchronous", "thread-based concurrency", "event-driven", "async event loops", "concurrency"
        ],
        "solution_concepts": [
            "blocking", "non-blocking", "i/o bound", "io bound", "cpu bound", "gil", "context switch",
            "context switching", "overhead", "coroutine", "await", "asyncio", "epoll", "kqueue", "select",
            "race condition", "deadlock", "mutex", "lock", "thread pool", "process pool", "multiprocessing",
            "single thread", "cooperative", "preemptive", "throughput", "starvation"
        ],
        "reference_answer": (
            "Synchronous execution blocks the calling thread until an operation completes, whereas asynchronous "
            "event loops use non-blocking I/O multiplexing (epoll/kqueue) and cooperative coroutines on a single "
            "thread to handle thousands of concurrent I/O-bound connections with minimal memory and context-switching "
            "overhead. Thread-based concurrency uses OS preemptive scheduling and locks/mutexes, risking race "
            "conditions and deadlocks, while CPU-bound tasks require multiprocessing to bypass single-process limits."
        ),
        "misconceptions": [
            r"\basync\s+event\s+loop\s+runs\s+cpu\s+tasks\s+in\s+parallel\s+on\s+one\s+thread\b",
            r"\bthreads\s+have\s+zero\s+memory\s+or\s+context\s+switch\s+overhead\b",
        ],
    },
    {
        "id": "database_indexing",
        "is_coding": False,
        "topic_markers": [
            "indexing strategies", "b-tree", "query execution plans", "transaction isolation", "table locks", "slow queries"
        ],
        "solution_concepts": [
            "range", "equality", "ordered", "logarithmic", "o(log n)", "o(1)", "explain", "analyze",
            "seq scan", "full table scan", "index scan", "covering index", "composite index", "selectivity",
            "cardinality", "read uncommitted", "read committed", "repeatable read", "serializable",
            "dirty read", "phantom", "mvcc", "row-level", "row level", "deadlock", "n+1", "pagination",
            "keyset", "vacuum", "write amplification"
        ],
        "reference_answer": (
            "B-Tree indexes keep keys sorted for O(log n) equality and range queries, sorting, and prefix matching, "
            "whereas hash indexes support only O(1) exact equality lookups. We inspect query execution plans with "
            "EXPLAIN ANALYZE to eliminate full table scans, build selective composite or covering indexes, and "
            "balance transaction isolation levels (Read Committed, Repeatable Read, Serializable) using MVCC and "
            "short transactions with consistent lock ordering to avoid table locks and deadlocks."
        ),
        "misconceptions": [
            r"\bhash\s+index(?:es)?\s+(?:are|is)\s+(?:best|faster|used)\s+for\s+range\b",
            r"\bb-?tree\s+(?:is|has)\s+o\(1\)\b",
        ],
    },
    {
        "id": "cap_pacelc",
        "is_coding": False,
        "topic_markers": [
            "cap theorem", "pacelc", "consistency models", "eventual vs strong", "network partitions"
        ],
        "solution_concepts": [
            "consistency", "availability", "partition tolerance", "linearizability", "quorum", "raft", "paxos",
            "cp", "ap", "latency", "else", "stale", "read repair", "conflict", "crdt", "vector clock",
            "split brain", "replication", "synchronous", "asynchronous", "two-phase", "2pc", "bounded staleness"
        ],
        "reference_answer": (
            "CAP states that during a network partition a distributed data store must choose between strong "
            "consistency (CP, rejecting or blocking writes to prevent split-brain stale reads) and availability "
            "(AP, serving local replicas with eventual consistency and later reconciliation via vector clocks or CRDTs). "
            "PACELC extends CAP to normal operation without partitions, highlighting the trade-off between replication "
            "latency and consistency."
        ),
        "misconceptions": [
            r"\bcap\s+allows\s+(?:all\s+three|consistency\s+availability\s+and\s+partition)\s+simultaneously\b",
            r"\bstrong\s+consistency\s+has\s+no\s+latency\s+cost\b",
        ],
    },
    {
        "id": "observability_sre",
        "is_coding": False,
        "topic_markers": [
            "observability", "structured logging", "distributed tracing", "opentelemetry", "metrics aggregation"
        ],
        "solution_concepts": [
            "json", "correlation", "trace id", "trace_id", "span", "span_id", "context propagation", "w3c",
            "traceparent", "collector", "exporter", "otlp", "prometheus", "grafana", "jaeger", "tempo",
            "loki", "elk", "elasticsearch", "fluentd", "fluentbit", "vector", "stdout", "stderr",
            "histogram", "counter", "gauge", "percentile", "p95", "p99", "slo", "sli", "alert", "alerting",
            "sampling", "tail sampling", "cardinality", "journald", "ebpf", "cgroups", "proc"
        ],
        "reference_answer": (
            "Emit JSON structured logs to stdout/journald with consistent fields like timestamp, severity, service, "
            "and trace_id/span_id so agents like Fluent Bit or Vector forward them to Loki or Elasticsearch. "
            "Propagate W3C traceparent headers across services with OpenTelemetry SDKs and export spans via OTLP "
            "through an OpenTelemetry Collector with sampling to Jaeger or Tempo. Expose Prometheus counters, gauges, "
            "and histograms plus Linux node/cgroup exporters to compute p95/p99 latency, error rates, and SLO alerts in Grafana."
        ),
        "misconceptions": [
            r"\blogging\s+plain\s+unstructured\s+text\s+is\s+faster\s+to\s+query\b",
        ],
    },
    {
        "id": "rca_troubleshooting",
        "is_coding": False,
        "topic_markers": [
            "root cause analysis", "rca", "cascading service degradation", "unpredictable edge-case"
        ],
        "solution_concepts": [
            "triage", "mitigate", "rollback", "feature flag", "blast radius", "isolate", "logs", "metrics",
            "traces", "timeline", "hypothesis", "reproduce", "five whys", "5 whys", "postmortem", "blameless",
            "circuit breaker", "correlation", "deploy", "canary", "regression", "action item", "alert",
            "runbook", "monitoring", "regression test"
        ],
        "reference_answer": (
            "First mitigate user impact and stop cascading failure by rolling back recent deployments, toggling "
            "feature flags, enabling circuit breakers, or shedding load. Next inspect correlated logs, metrics, and "
            "distributed traces around the incident timeline to form and verify a hypothesis, reproduce the edge case "
            "in staging, apply a permanent fix with regression tests, and run a blameless postmortem using Five Whys "
            "with preventive action items and alerting improvements."
        ),
        "misconceptions": [],
    },
    {
        "id": "api_security",
        "is_coding": False,
        "topic_markers": [
            "defensive api security", "jwt", "oauth2", "rate limiting", "payload validation", "sql/xss"
        ],
        "solution_concepts": [
            "rbac", "scope", "signature", "hs256", "rs256", "exp", "expiration", "refresh token", "revoke",
            "blacklist", "httpOnly", "csrf", "cors", "parameterized", "prepared statement", "orm", "sanitize",
            "escape", "csp", "content security policy", "pydantic", "schema", "token bucket", "sliding window",
            "429", "bcrypt", "argon2", "https", "tls", "least privilege"
        ],
        "reference_answer": (
            "Use short-lived signed JWTs or OAuth2 tokens with strict signature/audience/expiration checks, RBAC "
            "authorization, and secure HttpOnly cookies or refresh rotation. Enforce schema-based payload validation "
            "(such as Pydantic), parameterized queries or ORM bindings to block SQL injection, output escaping and "
            "Content-Security-Policy headers against XSS, and per-IP/user rate limiting via Redis token buckets returning HTTP 429."
        ),
        "misconceptions": [
            r"\bjwt\s+(?:payload|body)\s+is\s+encrypted\s+by\s+default\b",
            r"\bstring\s+concatenation\s+in\s+sql\s+is\s+safe\b",
        ],
    },
    {
        "id": "caching_redis",
        "is_coding": False,
        "topic_markers": [
            "caching layers", "redis", "memcached", "cache invalidation", "cache stampede", "cache avalanche"
        ],
        "solution_concepts": [
            "cache-aside", "cache aside", "write-through", "write through", "write-back", "ttl", "jitter",
            "eviction", "lru", "lfu", "mutex", "distributed lock", "singleflight", "probabilistic",
            "stale-while-revalidate", "warm", "pre-warm", "bloom filter", "null cache", "penetration",
            "pubsub", "versioned key", "cluster", "sentinel", "persistence", "aof", "rdb",
            "expire", "expiration", "delete", "miss", "hit", "read-through"
        ],
        "reference_answer": (
            "Apply cache-aside or write-through patterns with bounded TTLs and LRU/LFU eviction. Invalidate entries "
            "explicitly on writes or via event/versioned keys. Prevent Cache Stampede (hot key expiry) using per-key "
            "distributed locks/singleflight request coalescing or probabilistic early refresh, and prevent Cache "
            "Avalanche (mass simultaneous expiry) by adding random jitter to TTLs, circuit breakers, and cluster HA."
        ),
        "misconceptions": [],
    },
    {
        "id": "devops_cicd",
        "is_coding": False,
        "topic_markers": [
            "ci/cd", "zero-downtime", "blue-green", "canary", "regression testing"
        ],
        "solution_concepts": [
            "pipeline", "lint", "unit", "integration", "e2e", "end-to-end", "artifact", "immutable", "docker",
            "container", "load balancer", "traffic", "rollback", "smoke test", "health check", "readiness",
            "liveness", "schema migration", "backward compatible", "expand and contract", "feature flag",
            "observability", "percentage", "metrics", "staging", "github actions"
        ],
        "reference_answer": (
            "Automate CI stages for linting, security scanning, unit/integration tests, and immutable container builds. "
            "For zero-downtime CD, Blue-Green swaps traffic between two identical environments after health checks and "
            "allows instant rollback, whereas Canary gradually shifts a small percentage (1-10%) of traffic while "
            "monitoring error rates and latency before full rollout, paired with backward-compatible expand-and-contract DB migrations."
        ),
        "misconceptions": [],
    },
    {
        "id": "coding_lru",
        "is_coding": True,
        "topic_markers": ["lru", "least recently used", "get(key)", "put(key, value)"],
        "solution_concepts": [
            "ordereddict", "move_to_end", "popitem", "doubly linked", "node", "prev", "next", "hashmap",
            "dict", "capacity", "evict", "head", "tail", "return -1"
        ],
        "reference_answer": "class LRUCache using OrderedDict or HashMap plus doubly linked list with move_to_end and popitem(last=False) for O(1) get and put.",
        "misconceptions": [],
    },
    {
        "id": "coding_retry",
        "is_coding": True,
        "topic_markers": ["retry_with_backoff", "exponential backoff", "max_retries"],
        "solution_concepts": [
            "for", "while", "try", "except", "sleep", "backoff_factor", "raise", "wraps", "return", "delay"
        ],
        "reference_answer": "Decorator using functools.wraps, loop up to max_retries, try/except, time.sleep(delay), delay *= backoff_factor, re-raise last exception.",
        "misconceptions": [],
    },
    {
        "id": "coding_token_bucket",
        "is_coding": True,
        "topic_markers": ["token bucket", "rate limiter", "refill_rate", "allow_request"],
        "solution_concepts": [
            "time.time", "monotonic", "elapsed", "min", "capacity", "tokens", "refill_rate", "return true", "return false", "lock"
        ],
        "reference_answer": "Calculate elapsed = now - self.last_refill, refill self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate), deduct tokens_needed if available.",
        "misconceptions": [],
    },
    {
        "id": "coding_cycle",
        "is_coding": True,
        "topic_markers": ["circular dependencies", "cycles", "directed dependency graph"],
        "solution_concepts": [
            "dfs", "visited", "visiting", "rec_stack", "color", "in_degree", "indegree", "deque", "topological", "return true", "return false"
        ],
        "reference_answer": "3-color DFS (unvisited, visiting, visited) or Kahn's topological sort with in-degrees to detect back-edges in directed graph.",
        "misconceptions": [],
    },
    {
        "id": "coding_async_pool",
        "is_coding": True,
        "topic_markers": ["asynchronous worker pool", "concurrency_limit", "run_batched_async_tasks"],
        "solution_concepts": [
            "semaphore", "asyncio.semaphore", "gather", "asyncio.gather", "async with", "await", "create_task", "return"
        ],
        "reference_answer": "Create sem = asyncio.Semaphore(concurrency_limit), wrap each task with async with sem: return await task(), and run via await asyncio.gather(*coros).",
        "misconceptions": [],
    },
    {
        "id": "coding_log_parser",
        "is_coding": True,
        "topic_markers": ["log parser", "http 5xx", "top 3 offending", "extract_top_failing_endpoints"],
        "solution_concepts": [
            "re.findall", "re.compile", "re.search", "counter", "most_common", "5\\d{2}", "50", "splitlines", "return"
        ],
        "reference_answer": "Use regex to match HTTP method, path, and 5xx status code on each line, count paths with collections.Counter, and return counter.most_common(3).",
        "misconceptions": [],
    },
    {
        "id": "coding_vector_metrics",
        "is_coding": True,
        "topic_markers": ["cosine similarity", "euclidean distance", "vector_metrics"],
        "solution_concepts": [
            "math.sqrt", "zip", "dot", "norm", "sum", "cosine_similarity", "euclidean_distance", "0.0", "if"
        ],
        "reference_answer": "Compute dot product, L2 norms with math.sqrt, guard norm_a == 0 or norm_b == 0 returning 0.0 cosine similarity, and sqrt(sum((a-b)**2)) for Euclidean distance.",
        "misconceptions": [],
    },
    {
        "id": "coding_singleton",
        "is_coding": True,
        "topic_markers": ["thread-safe singleton", "double-checked locking", "ThreadSafeDatabasePool"],
        "solution_concepts": [
            "if cls._instance is none", "with cls._lock", "super().__new__", "_instance", "return cls._instance"
        ],
        "reference_answer": "Double-checked locking in __new__: check cls._instance is None, acquire with cls._lock, re-check cls._instance is None, instantiate via super().__new__(cls).",
        "misconceptions": [],
    },
    {
        "id": "coding_pubsub",
        "is_coding": True,
        "topic_markers": ["pub/sub", "eventbroker", "subscribe", "publish"],
        "solution_concepts": [
            "setdefault", "append", "self.subscribers", "get(", "for handler", "handler(data)", "inspect.iscoroutinefunction"
        ],
        "reference_answer": "In subscribe append handler to self.subscribers.setdefault(topic, []); in publish iterate handlers for topic and invoke each handler(data).",
        "misconceptions": [],
    },
    {
        "id": "coding_sliding_window",
        "is_coding": True,
        "topic_markers": ["sliding-window", "maximum sum contiguous", "max_subarray_window"],
        "solution_concepts": [
            "sum(nums[:k])", "window_sum", "max_sum", "best_start", "range(k", "nums[i - k]", "nums[i]", "return"
        ],
        "reference_answer": "Compute initial sum(nums[:k]), slide window from k to len(nums) adding nums[i] and subtracting nums[i - k], track max_sum and start index.",
        "misconceptions": [],
    },
]


def match_rubric(question_text: str) -> Dict[str, Any]:
    """Selects the best matching rubric for a given interview question."""
    q_lower = (question_text or "").lower()
    best_rubric = None
    best_hits = 0

    for rubric in TOPIC_RUBRICS:
        hits = sum(1 for marker in rubric["topic_markers"] if marker in q_lower)
        if hits > best_hits:
            best_hits = hits
            best_rubric = rubric

    if best_rubric is not None:
        return best_rubric

    # Generic fallback rubric when a custom HR question doesn't match predefined templates
    return {
        "id": "general_engineering",
        "is_coding": any(kw in q_lower for kw in ("write a ", "implement ", "def ", "class ", "algorithm")),
        "topic_markers": [],
        "solution_concepts": [
            "because", "tradeoff", "trade-off", "complexity", "latency", "throughput", "memory",
            "scalability", "reliability", "testing", "edge case", "cache", "database", "index",
            "async", "concurrency", "lock", "timeout", "retry", "monitoring", "logging", "security",
            "validation", "architecture", "interface", "modular", "o(1)", "o(n)", "o(log n)"
        ],
        "reference_answer": (
            "Explain the core mechanism step by step, compare design alternatives and performance trade-offs "
            "(latency, throughput, memory, consistency), address edge cases and failure modes, and describe "
            "how to verify and monitor it in production."
        ),
        "misconceptions": [],
    }
