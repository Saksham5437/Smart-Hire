from typing import List, Dict, Any

# Quality Tiers:
#   0 = "invalid_echo_or_empty" (question echo, filler, mic check, empty/stub code) -> 0-10%
#   1 = "wrong_or_offtopic"     (misconception, buzzword stuffing, irrelevant)      -> 10-35%
#   2 = "partial"               (brief/surface-level, misses depth/trade-offs)     -> 45-68%
#   3 = "strong"                (accurate, mechanistic, complete, trade-offs)      -> 78-96%

TRAIN_SAMPLES: List[Dict[str, Any]] = [
    # --- 1. Memory Management & GC ---
    {
        "question": "Explain the internal memory model, execution lifecycle, and garbage collection mechanisms in Python. How do you diagnose and prevent memory leaks in high-throughput production services?",
        "answer": "Explain the internal memory model execution lifecycle and garbage collection mechanisms in Python how do you diagnose and prevent memory leaks",
        "tier": "invalid_echo_or_empty",
        "relevance": 4.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "Explain the internal memory model, execution lifecycle, and garbage collection mechanisms in Python. How do you diagnose and prevent memory leaks in high-throughput production services?",
        "answer": "Hello can you hear me testing my microphone one two three",
        "tier": "invalid_echo_or_empty",
        "relevance": 0.0, "correctness": 0.0, "completeness": 0.0, "skill_alignment": 0.0,
    },
    {
        "question": "Explain the internal memory model, execution lifecycle, and garbage collection mechanisms in Python. How do you diagnose and prevent memory leaks in high-throughput production services?",
        "answer": "We deploy our backend with Docker and Kubernetes behind an AWS load balancer and CI/CD pipelines.",
        "tier": "wrong_or_offtopic",
        "relevance": 12.0, "correctness": 18.0, "completeness": 10.0, "skill_alignment": 15.0,
    },
    {
        "question": "Explain the internal memory model, execution lifecycle, and garbage collection mechanisms in Python. How do you diagnose and prevent memory leaks in high-throughput production services?",
        "answer": "Python uses reference counting and garbage collection, and we restart the server if memory grows too high.",
        "tier": "partial",
        "relevance": 68.0, "correctness": 58.0, "completeness": 38.0, "skill_alignment": 55.0,
    },
    {
        "question": "Explain the internal memory model, execution lifecycle, and garbage collection mechanisms in Python. How do you diagnose and prevent memory leaks in high-throughput production services?",
        "answer": "CPython allocates objects on a private heap managed by pymalloc arenas and tracks lifetimes via reference counting paired with a generational cyclic garbage collector across generations 0, 1, and 2 using mark-and-sweep. Leaks still arise from unbounded global caches, lingering closures, or reference cycles with custom finalizers. In production I capture diffs with tracemalloc or memory profilers, cap caches with bounded LRU eviction, use weakref for callbacks, and close file or DB handles via context managers.",
        "tier": "strong",
        "relevance": 94.0, "correctness": 92.0, "completeness": 90.0, "skill_alignment": 94.0,
    },

    # --- 2. Microservices Architecture & Scalability ---
    {
        "question": "In a Backend Engineer capacity, how do you architect distributed microservices to maintain low latency, horizontal scalability, and fault tolerance when integrating Kafka?",
        "answer": "In a backend engineer capacity how do you architect distributed microservices to maintain low latency horizontal scalability and fault tolerance when integrating Kafka",
        "tier": "invalid_echo_or_empty",
        "relevance": 4.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "In a Backend Engineer capacity, how do you architect distributed microservices to maintain low latency, horizontal scalability, and fault tolerance when integrating Kafka?",
        "answer": "To handle spikes we just retry immediately without backoff in an infinite loop until the database responds.",
        "tier": "wrong_or_offtopic",
        "relevance": 35.0, "correctness": 15.0, "completeness": 20.0, "skill_alignment": 25.0,
    },
    {
        "question": "In a Backend Engineer capacity, how do you architect distributed microservices to maintain low latency, horizontal scalability, and fault tolerance when integrating Kafka?",
        "answer": "I use stateless services with a load balancer and put Kafka queues between services so they can scale horizontally.",
        "tier": "partial",
        "relevance": 72.0, "correctness": 65.0, "completeness": 48.0, "skill_alignment": 68.0,
    },
    {
        "question": "In a Backend Engineer capacity, how do you architect distributed microservices to maintain low latency, horizontal scalability, and fault tolerance when integrating Kafka?",
        "answer": "I design stateless services behind an L7 load balancer with Kubernetes HPA autoscaling and partition-keyed Kafka topics so consumer groups scale horizontally. For low latency I use Redis caching, connection pooling, and database read replicas. For fault tolerance I enforce strict timeouts, exponential backoff retries with jitter, idempotency keys for duplicate events, circuit breakers, bulkheads, and dead-letter queues.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 93.0, "completeness": 92.0, "skill_alignment": 95.0,
    },

    # --- 3. Concurrency & Async ---
    {
        "question": "Compare synchronous vs asynchronous execution models in Python. What are the performance trade-offs between thread-based concurrency and event-driven async loops?",
        "answer": "Compare synchronous versus asynchronous execution models in Python what are the performance tradeoffs between thread based concurrency and event driven async loops",
        "tier": "invalid_echo_or_empty",
        "relevance": 5.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "Compare synchronous vs asynchronous execution models in Python. What are the performance trade-offs between thread-based concurrency and event-driven async loops?",
        "answer": "Async event loop runs CPU tasks in parallel on one thread and threads have zero memory or context switch overhead.",
        "tier": "wrong_or_offtopic",
        "relevance": 45.0, "correctness": 12.0, "completeness": 25.0, "skill_alignment": 30.0,
    },
    {
        "question": "Compare synchronous vs asynchronous execution models in Python. What are the performance trade-offs between thread-based concurrency and event-driven async loops?",
        "answer": "Synchronous code runs sequentially while async uses await to handle I/O tasks without blocking.",
        "tier": "partial",
        "relevance": 70.0, "correctness": 66.0, "completeness": 45.0, "skill_alignment": 62.0,
    },
    {
        "question": "Compare synchronous vs asynchronous execution models in Python. What are the performance trade-offs between thread-based concurrency and event-driven async loops?",
        "answer": "Synchronous execution blocks the thread waiting on I/O, limiting concurrency to thread count. Event-driven asyncio uses non-blocking OS I/O multiplexing like epoll and cooperative coroutines on a single thread, avoiding thread stack memory and OS context-switching overhead for high-concurrency I/O-bound workloads. However, threads risk race conditions and deadlocks and suffer from the GIL in Python, whereas blocking CPU-bound work stalls an event loop and belongs in multiprocessing worker pools.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 94.0, "completeness": 92.0, "skill_alignment": 94.0,
    },

    # --- 4. Database Indexing & Isolation ---
    {
        "question": "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels in databases supporting SQL. How do you prevent table locks and slow queries under load?",
        "answer": "Hash indexes are best for range queries and B-Tree is O(1) lookup, so we always put hash indexes on every column.",
        "tier": "wrong_or_offtopic",
        "relevance": 45.0, "correctness": 14.0, "completeness": 28.0, "skill_alignment": 30.0,
    },
    {
        "question": "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels in databases supporting SQL. How do you prevent table locks and slow queries under load?",
        "answer": "B-Tree indexes store keys in sorted order supporting O(log n) equality, prefix, and range queries, while Hash indexes only handle O(1) exact equality. I inspect query execution plans using EXPLAIN ANALYZE to replace full table scans with selective composite or covering indexes and keyset pagination. Under MVCC databases, Read Committed or Repeatable Read prevents dirty reads without blocking readers; keeping transactions short and acquiring locks in consistent order prevents table locks and deadlocks.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 95.0, "completeness": 92.0, "skill_alignment": 94.0,
    },
    {
        "question": "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels in databases supporting SQL. How do you prevent table locks and slow queries under load?",
        "answer": "B-Tree helps range queries and EXPLAIN shows slow queries, and isolation levels control concurrency.",
        "tier": "partial",
        "relevance": 66.0, "correctness": 62.0, "completeness": 42.0, "skill_alignment": 58.0,
    },

    # --- 5. CAP & PACELC ---
    {
        "question": "What is the CAP theorem and PACELC theorem? How do distributed consistency models (eventual vs strong) affect data integrity during network partitions in Backend systems?",
        "answer": "CAP allows all three consistency availability and partition tolerance simultaneously, and strong consistency has no latency cost.",
        "tier": "wrong_or_offtopic",
        "relevance": 42.0, "correctness": 10.0, "completeness": 25.0, "skill_alignment": 25.0,
    },
    {
        "question": "What is the CAP theorem and PACELC theorem? How do distributed consistency models (eventual vs strong) affect data integrity during network partitions in Backend systems?",
        "answer": "During a network partition CAP forces a choice between strong consistency (CP, using consensus like Raft or Paxos and rejecting minority writes to prevent split-brain stale data) and availability (AP, accepting writes on both sides with eventual consistency reconciled via vector clocks, LWW, or CRDTs). PACELC adds that even without partitions systems trade off replication latency versus linearizable consistency.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 94.0, "completeness": 92.0, "skill_alignment": 92.0,
    },
    {
        "question": "What is the CAP theorem and PACELC theorem? How do distributed consistency models (eventual vs strong) affect data integrity during network partitions in Backend systems?",
        "answer": "CAP means you choose between consistency and availability when a partition happens, and eventual consistency syncs data later.",
        "tier": "partial",
        "relevance": 70.0, "correctness": 68.0, "completeness": 46.0, "skill_alignment": 60.0,
    },

    # --- 6. Observability & SRE ---
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "Discuss production observability how do you design structured logging distributed tracing OpenTelemetry and metrics aggregation to monitor microservices developed with Linux",
        "tier": "invalid_echo_or_empty",
        "relevance": 4.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "Um okay so yes production observability and Linux microservices are very important for monitoring.",
        "tier": "invalid_echo_or_empty",
        "relevance": 8.0, "correctness": 5.0, "completeness": 5.0, "skill_alignment": 8.0,
    },
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "We use React hooks and PostgreSQL B-Tree indexes with JWT authentication so the frontend stays responsive.",
        "tier": "wrong_or_offtopic",
        "relevance": 12.0, "correctness": 16.0, "completeness": 12.0, "skill_alignment": 14.0,
    },
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "We write logs to files and use Prometheus and Grafana dashboards to check CPU usage and errors.",
        "tier": "partial",
        "relevance": 68.0, "correctness": 64.0, "completeness": 44.0, "skill_alignment": 62.0,
    },
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "Services emit JSON structured logs to stdout and journald containing timestamp, service name, severity, and trace_id so Fluent Bit forwards them into Loki or Elasticsearch. We propagate W3C traceparent headers using OpenTelemetry SDKs and send OTLP spans through an OpenTelemetry Collector with tail sampling to Jaeger or Tempo. For metrics we scrape Prometheus counters, gauges, and histograms plus Linux node_exporter cgroup stats to alert on p95 latency and SLO error budgets in Grafana.",
        "tier": "strong",
        "relevance": 96.0, "correctness": 94.0, "completeness": 93.0, "skill_alignment": 95.0,
    },

    # --- 7. RCA & Troubleshooting ---
    {
        "question": "Walk us through your structured methodology for Root Cause Analysis (RCA) when an unpredictable edge-case bug causes cascading service degradation in production.",
        "answer": "First mitigate blast radius by rolling back the recent canary deploy, flipping a feature flag, or tripping circuit breakers to stabilize users. Then correlate metrics, structured logs, and distributed traces along the incident timeline to isolate the failing dependency, reproduce the edge case in staging, ship a fix with regression tests, and conduct a blameless postmortem using Five Whys to create preventive alerts and runbooks.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 93.0, "completeness": 91.0, "skill_alignment": 92.0,
    },
    {
        "question": "Walk us through your structured methodology for Root Cause Analysis (RCA) when an unpredictable edge-case bug causes cascading service degradation in production.",
        "answer": "I check the error logs and restart the service, then fix the bug in the code.",
        "tier": "partial",
        "relevance": 64.0, "correctness": 58.0, "completeness": 38.0, "skill_alignment": 52.0,
    },

    # --- 8. API Security ---
    {
        "question": "Explain defensive API security: How do you implement robust authentication (JWT/OAuth2), rate limiting, payload validation, and SQL/XSS prevention in Python applications?",
        "answer": "JWT payload is encrypted by default and string concatenation in SQL is safe if the frontend uses HTTPS.",
        "tier": "wrong_or_offtopic",
        "relevance": 40.0, "correctness": 10.0, "completeness": 25.0, "skill_alignment": 22.0,
    },
    {
        "question": "Explain defensive API security: How do you implement robust authentication (JWT/OAuth2), rate limiting, payload validation, and SQL/XSS prevention in Python applications?",
        "answer": "Use short-lived RS256/HS256 signed JWTs or OAuth2 scopes with strict signature and expiration verification, HttpOnly refresh token rotation, and RBAC checks. Validate request payloads with strict Pydantic schemas, use parameterized queries or SQLAlchemy ORM bindings to block SQL injection, escape outputs with Content-Security-Policy headers against XSS, hash passwords with bcrypt or Argon2, and enforce Redis token-bucket rate limiting returning HTTP 429.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 95.0, "completeness": 92.0, "skill_alignment": 94.0,
    },

    # --- 9. Caching & Redis ---
    {
        "question": "How do you design and manage caching layers (Redis / Memcached) with Python? Discuss cache invalidation strategies, Cache Stampede, and Cache Avalanche prevention.",
        "answer": "We store data in Redis with a TTL expiration and delete the cached key on updates, which reduces database load.",
        "tier": "partial",
        "relevance": 68.0, "correctness": 65.0, "completeness": 44.0, "skill_alignment": 62.0,
    },
    {
        "question": "How do you design and manage caching layers (Redis / Memcached) with Python? Discuss cache invalidation strategies, Cache Stampede, and Cache Avalanche prevention.",
        "answer": "How do you design and manage caching layers Redis Memcached with Python discuss cache invalidation strategies cache stampede and cache avalanche prevention",
        "tier": "invalid_echo_or_empty",
        "relevance": 4.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "How do you design and manage caching layers (Redis / Memcached) with Python? Discuss cache invalidation strategies, Cache Stampede, and Cache Avalanche prevention.",
        "answer": "Use cache-aside with bounded TTLs and LRU eviction, invalidating keys explicitly on writes or via versioned keys. To prevent Cache Stampede when a hot key expires, coalesce concurrent misses using per-key distributed locks or singleflight and probabilistic early refresh. To prevent Cache Avalanche from synchronized expirations, add random jitter to TTLs, pre-warm hot keys, and use Redis Sentinel/Cluster with circuit breakers.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 94.0, "completeness": 92.0, "skill_alignment": 94.0,
    },

    # --- 10. CI/CD Blue-Green vs Canary ---
    {
        "question": "Explain CI/CD best practices, zero-downtime deployment strategies (Blue-Green vs Canary), and automated regression testing workflows for Senior Full Stack Engineer projects.",
        "answer": "Explain CI CD best practices zero downtime deployment strategies blue green versus canary and automated regression testing workflows",
        "tier": "invalid_echo_or_empty",
        "relevance": 4.0, "correctness": 2.0, "completeness": 2.0, "skill_alignment": 4.0,
    },
    {
        "question": "Explain CI/CD best practices, zero-downtime deployment strategies (Blue-Green vs Canary), and automated regression testing workflows for Senior Full Stack Engineer projects.",
        "answer": "CI runs automated linting, unit, integration, and end-to-end regression tests on every PR before building immutable container artifacts. Blue-Green keeps two identical environments behind a load balancer and swaps traffic after readiness health checks for instant rollback, whereas Canary routes 5% of traffic to the new release while monitoring error rate and latency before full rollout, paired with backward-compatible expand-and-contract database migrations.",
        "tier": "strong",
        "relevance": 95.0, "correctness": 93.0, "completeness": 92.0, "skill_alignment": 93.0,
    },
    {
        "question": "Explain CI/CD best practices, zero-downtime deployment strategies (Blue-Green vs Canary), and automated regression testing workflows for Senior Full Stack Engineer projects.",
        "answer": "Blue-green switches between two servers and canary tests on a small group of users first.",
        "tier": "partial",
        "relevance": 68.0, "correctness": 65.0, "completeness": 42.0, "skill_alignment": 60.0,
    },

    # --- 11. Coding Challenges (Strong vs Stub vs Wrong) ---
    {
        "question": "Write a production-grade LRU (Least Recently Used) Cache class in Python supporting get(key) and put(key, value) in O(1) average time complexity with a fixed capacity limit.",
        "starter_code": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n\n    def get(self, key: int) -> int:\n        pass\n\n    def put(self, key: int, value: int) -> None:\n        pass\n",
        "answer": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n\n    def get(self, key: int) -> int:\n        pass\n\n    def put(self, key: int, value: int) -> None:\n        pass\n",
        "tier": "invalid_echo_or_empty",
        "relevance": 2.0, "correctness": 0.0, "completeness": 0.0, "skill_alignment": 5.0,
    },
    {
        "question": "Write a production-grade LRU (Least Recently Used) Cache class in Python supporting get(key) and put(key, value) in O(1) average time complexity with a fixed capacity limit.",
        "starter_code": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n",
        "answer": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n    def get(self, key: int) -> int:\n        return -1\n    def put(self, key: int, value: int) -> None:\n        return None\n",
        "tier": "wrong_or_offtopic",
        "relevance": 30.0, "correctness": 12.0, "completeness": 15.0, "skill_alignment": 25.0,
    },
    {
        "question": "Write a production-grade LRU (Least Recently Used) Cache class in Python supporting get(key) and put(key, value) in O(1) average time complexity with a fixed capacity limit.",
        "starter_code": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n",
        "answer": "from collections import OrderedDict\n\nclass LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n        self.cache = OrderedDict()\n\n    def get(self, key: int) -> int:\n        if key not in self.cache:\n            return -1\n        self.cache.move_to_end(key)\n        return self.cache[key]\n\n    def put(self, key: int, value: int) -> None:\n        if key in self.cache:\n            self.cache.move_to_end(key)\n        self.cache[key] = value\n        if len(self.cache) > self.capacity:\n            self.cache.popitem(last=False)\n",
        "tier": "strong",
        "relevance": 96.0, "correctness": 95.0, "completeness": 94.0, "skill_alignment": 95.0,
    },
    {
        "question": "Write an asynchronous worker pool in Python that processes a list of asynchronous tasks with a maximum concurrent task execution limit of `concurrency_limit`.",
        "starter_code": "import asyncio\nasync def run_batched_async_tasks(tasks, concurrency_limit: int = 5):\n    pass\n",
        "answer": "import asyncio\n\nasync def run_batched_async_tasks(tasks, concurrency_limit: int = 5):\n    sem = asyncio.Semaphore(concurrency_limit)\n    async def run_one(task):\n        async with sem:\n            return await task()\n    return await asyncio.gather(*(run_one(t) for t in tasks))\n",
        "tier": "strong",
        "relevance": 95.0, "correctness": 94.0, "completeness": 92.0, "skill_alignment": 95.0,
    },
    {
        "question": "Implement a function in Python to compute Cosine Similarity and Euclidean Distance between two dense embedding vectors without external numerical libraries, handling zero-division safely.",
        "starter_code": "import math\ndef vector_metrics(vec_a, vec_b) -> dict:\n    pass\n",
        "answer": "import math\n\ndef vector_metrics(vec_a, vec_b) -> dict:\n    dot = sum(a * b for a, b in zip(vec_a, vec_b))\n    norm_a = math.sqrt(sum(a * a for a in vec_a))\n    norm_b = math.sqrt(sum(b * b for b in vec_b))\n    cosine = dot / (norm_a * norm_b) if norm_a > 0 and norm_b > 0 else 0.0\n    euclid = math.sqrt(sum((a - b) ** 2 for a, b in zip(vec_a, vec_b)))\n    return {'cosine_similarity': cosine, 'euclidean_distance': euclid}\n",
        "tier": "strong",
        "relevance": 96.0, "correctness": 95.0, "completeness": 93.0, "skill_alignment": 95.0,
    },
]

# Strictly held-out test set with unseen phrasings, adversarial STT echoes, buzzword traps, and real answers.
TEST_SAMPLES: List[Dict[str, Any]] = [
    # Exact screenshot regression case!
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "Discuss production observability how do you design Structure logging distributed tracing and metric matrices aggregation to monitor microservices developed with Linux",
        "tier": "invalid_echo_or_empty",
        "expected_max": 12.0,
    },
    # Echo with slight filler prefix
    {
        "question": "Explain CI/CD best practices, zero-downtime deployment strategies (Blue-Green vs Canary), and automated regression testing workflows for Senior Full Stack Engineer (React + Node.js) projects.",
        "answer": "Yes so explain CI/CD best practices zero downtime deployment strategies blue green vs canary and automated regression testing workflows for React Node.js projects",
        "tier": "invalid_echo_or_empty",
        "expected_max": 15.0,
    },
    # Mic check / filler
    {
        "question": "What is the CAP theorem and PACELC theorem? How do distributed consistency models affect data integrity?",
        "answer": "Hello hello am I audible can you hear me okay let me check",
        "tier": "invalid_echo_or_empty",
        "expected_max": 10.0,
    },
    # Off-topic buzzword stuffing
    {
        "question": "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels in relational databases.",
        "answer": "In production we deploy PyTorch models using Docker containers, Kubernetes pods, Redis pubsub, and JWT OAuth2 tokens for high scalability.",
        "tier": "wrong_or_offtopic",
        "expected_max": 35.0,
    },
    # Factually wrong claim on topic
    {
        "question": "Explain indexing strategies (B-Tree vs Hash), query execution plans, and transaction isolation levels in relational databases.",
        "answer": "Hash indexes are best for range queries and sorting because B-Tree is O(1) and dirty reads only happen when isolation is Serializable.",
        "tier": "wrong_or_offtopic",
        "expected_max": 40.0,
    },
    # Unchanged starter code stub
    {
        "question": "Implement a Token Bucket Rate Limiter algorithm in Python that permits requests if tokens are available and refills tokens at a sustained `refill_rate` per second.",
        "starter_code": "import time\nclass TokenBucketRateLimiter:\n    def __init__(self, capacity: int, refill_rate_per_sec: float):\n        self.capacity = capacity\n    def allow_request(self, tokens_needed: int = 1) -> bool:\n        pass\n",
        "answer": "import time\nclass TokenBucketRateLimiter:\n    def __init__(self, capacity: int, refill_rate_per_sec: float):\n        self.capacity = capacity\n    def allow_request(self, tokens_needed: int = 1) -> bool:\n        pass\n",
        "tier": "invalid_echo_or_empty",
        "expected_max": 10.0,
    },
    # Trivial / wrong code implementation
    {
        "question": "Write a production-grade LRU (Least Recently Used) Cache class in Python supporting get(key) and put(key, value) in O(1) average time complexity with a fixed capacity limit.",
        "starter_code": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n",
        "answer": "class LRUCache:\n    def __init__(self, capacity: int):\n        self.capacity = capacity\n    def get(self, key: int) -> int:\n        return 1\n    def put(self, key: int, value: int) -> None:\n        return None\n",
        "tier": "wrong_or_offtopic",
        "expected_max": 35.0,
    },
    # Partial answer
    {
        "question": "How do you design and manage caching layers (Redis / Memcached) with Python? Discuss cache invalidation strategies, Cache Stampede, and Cache Avalanche prevention.",
        "answer": "We store frequent query results in Redis with a TTL so the database receives fewer reads, and we delete the key when data changes.",
        "tier": "partial",
        "expected_min": 40.0,
        "expected_max": 72.0,
    },
    # Strong genuine answer on unseen phrasing
    {
        "question": "Discuss production observability: How do you design structured logging, distributed tracing (OpenTelemetry), and metrics aggregation to monitor microservices developed with Linux?",
        "answer": "I configure microservices to write JSON logs to stdout containing timestamp, level, service, and trace_id, collected by Fluent Bit into Loki. Each HTTP or gRPC request propagates W3C traceparent context headers through OpenTelemetry instrumentation and exports OTLP spans via an OpenTelemetry Collector with tail sampling to Jaeger. Prometheus scrapes counter and histogram endpoints alongside Linux cgroup and node_exporter metrics so Grafana dashboards alert when p99 latency or error-budget SLOs degrade.",
        "tier": "strong",
        "expected_min": 75.0,
    },
    # Strong genuine answer on security
    {
        "question": "Explain defensive API security: How do you implement robust authentication (JWT/OAuth2), rate limiting, payload validation, and SQL/XSS prevention in Python applications?",
        "answer": "I validate incoming request bodies strictly with Pydantic schemas, verify RS256 JWT signatures and expiration claims alongside RBAC scopes, store refresh tokens in HttpOnly Secure cookies, prevent SQL injection via parameterized SQLAlchemy queries, mitigate XSS with output encoding and Content-Security-Policy headers, and enforce Redis token-bucket rate limiting returning HTTP 429.",
        "tier": "strong",
        "expected_min": 75.0,
    },
    # Strong genuine code answer on unseen challenge
    {
        "question": "Write a decorator function in Python named `@retry_with_backoff` that catches runtime exceptions and retries the decorated function up to `max_retries` with exponential backoff delay.",
        "starter_code": "import time, functools\ndef retry_with_backoff(max_retries: int = 3, initial_delay: float = 1.0, backoff_factor: float = 2.0):\n    pass\n",
        "answer": "import time, functools\n\ndef retry_with_backoff(max_retries: int = 3, initial_delay: float = 1.0, backoff_factor: float = 2.0):\n    def decorator(func):\n        @functools.wraps(func)\n        def wrapper(*args, **kwargs):\n            delay = initial_delay\n            for attempt in range(max_retries + 1):\n                try:\n                    return func(*args, **kwargs)\n                except Exception:\n                    if attempt == max_retries:\n                        raise\n                    time.sleep(delay)\n                    delay *= backoff_factor\n        return wrapper\n    return decorator\n",
        "tier": "strong",
        "expected_min": 75.0,
    },
]
