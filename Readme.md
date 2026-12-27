# EventFlow

An event-driven expense tracking platform built across four containerized microservices (**Java 21 / Spring Boot**, **Python 3.11 / Flask + spaCy**), fronted by **Kong API Gateway** and decoupled via **Apache Kafka (KRaft)** and **MySQL 8.0**.

![Java 21](https://img.shields.io/badge/Java-21-007396?style=flat-square&logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring%20Boot-3.4%20%7C%204.0-6DB33F?style=flat-square&logo=springboot&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%20(Flask%20%2B%20spaCy)-3776AB?style=flat-square&logo=python&logoColor=white)
![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-KRaft%207.4-231F20?style=flat-square&logo=apachekafka&logoColor=white)
![Kong Gateway](https://img.shields.io/badge/Kong%20Gateway-3.9%20DB--less-003459?style=flat-square&logo=kong&logoColor=white)
![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

---

## Key Engineering Highlights

| Pillar | Implementation | Verified Signal |
|---|---|---|
| **Edge Security & Tracing** | Sealed all 4 app container ports inside Docker network behind [Kong Gateway](./kong/kong.yml.template); verified JWT (`exp`) + Lua `post-function` overwriting `x-user-id` from token `sub` to prevent **IDOR**; propagated `X-Correlation-ID` across HTTP and Kafka MDC logs | Direct host access blocked; forged `X-User-Id` headers overwritten pre-upstream |
| **Idempotent Async Kafka** | Returned `202 Accepted` with ingress UUID `event_id`; enforced `user_id` partitioning across Java & Python producers, MySQL `UNIQUE (event_id)`, consumer check, `ErrorHandlingDeserializer` + 3x `FixedBackOff` to `expense_service.DLT`, and owner-verified `/status/{eventId}` polling | Eliminates duplicate rows & head-of-line partition stalls on poison pills / transient DB errors |
| **Ingress Backpressure Load Test** | Benchmarked sync DB writes vs. async Kafka enqueue inside the same Spring Boot [`expenseService`](./expenseService) under a 5-connection HikariCP pool via [JMeter](./jmeter/test-plans/expense-tracker-load-test.jmx) *(ingress decoupling only; MySQL drain rate not measured)* | Async: **714.2 req/s**, **75 ms** p99, **0.00%** errors (`42,842` reqs) vs. Sync: **13.76 req/s**, **15,012 ms** p99, **2.04%** timeouts (`882` reqs) |
| **Offline Two-Tier SMS Parser** | Deterministic [regex engine](./dsService-main/src/app/service/regexEngine.py) (PII masking, balance stripping, OTP gate) falling back to local [`spaCy` NER](./dsService-main/src/app/service/localNlpEngine.py) (`en_core_web_sm` `tok2vec`+`ner`) inside [`dsService`](./dsService-main) with zero cloud LLM calls | **97.0%** OOD exact amount (**1.01 ms** p50), **96.2%** balance-trap immunity, **99.8%** OTP rejection across `3,000` real OTPs |

---

## System Architecture

```mermaid
flowchart TB
    Client["Clients (Next.js :3000 / Android / curl / JMeter)"]

    subgraph Edge["Kong API Gateway (:8000 Proxy | :8001 Admin dev)"]
        KongChain["cors -> correlation-id -> rate-limiting -> jwt (exp) -> Lua post-function (overwrite x-user-id=sub)"]
    end

    Client -->|"HTTP :8000"| KongChain

    subgraph DockerNet["Internal Bridge Network: expense-tracker-net (App Host Ports Removed)"]
        Auth["auth-service :9898 (Java 21 / Spring Boot 3.4)"]
        User["user-service :9810 (Java 21 / Spring Boot 4.0)"]
        DS["ds-service :8010 (Python 3.11 / Flask + spaCy NER)"]
        Expense["expense-service :9820 (Java 21 / Spring Boot 4.0)"]
    end

    KongChain -->|"/auth/v1/*"| Auth
    KongChain -->|"/user/v1/*"| User
    KongChain -->|"/v1/ds/message"| DS
    KongChain -->|"/expense/v1/*"| Expense

    Kafka["Apache Kafka KRaft :9092 (Topics: user_service, expense_service, expense_service.DLT)"]
    MySQL["MySQL 8.0 :3306 (3 Logical DBs: authservice, userservice, expenseservice)"]

    Auth -->|"produces (acks=all)"| Kafka
    Kafka -->|"consumes user_service"| User
    DS -->|"produces (key=user_id)"| Kafka
    Expense -->|"produces /addExpenseAsync (key=user_id)"| Kafka
    Kafka -->|"consumes & DLT recoverer"| Expense

    Auth --> MySQL
    User --> MySQL
    Expense --> MySQL
```

---

## Async Ingestion & DLT Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant K as Kong (:8000)
    participant P as Ingress (Expense / DS Service)
    participant Q as Kafka (expense_service)
    participant W as ExpenseConsumer (MDC)
    participant D as MySQL / expense_service.DLT

    C->>K: POST /v1/ds/message or /expense/v1/addExpenseAsync (Bearer JWT)
    K->>K: Verify JWT (exp), inject X-Correlation-ID, set x-user-id = claims.sub
    K->>P: Forward authenticated request
    P->>P: Parse/mask PII (if SMS), generate UUID event_id
    P-->>Q: Produce record (key=user_id, header correlation_id)
    P-->>C: 202 Accepted {event_id, correlation_id, status}

    Q->>W: Deliver record (ErrorHandlingDeserializer)
    alt Corrupt payload OR transient DB outage
        W--xD: DefaultErrorHandler retries 3x (1000ms) -> DeadLetterPublishingRecoverer -> expense_service.DLT
    else Valid event
        W->>D: checkEventExist(event_id) + INSERT (UNIQUE event_id guard)
    end

    C->>K: GET /expense/v1/status/{event_id} (Bearer JWT)
    K->>P: Forward with verified x-user-id
    alt Row owned by another user
        P-->>C: 403 FORBIDDEN
    else Row committed for owner
        P-->>C: 200 OK {status: COMPLETED}
    end
```

---

## Benchmarks & Empirical Evaluation

### W3 Sync vs. Async HTTP Ingress Load Test (Same Spring Boot JVM, 5-Conn HikariCP Pool)

Measured sequentially in [`expenseService`](./expenseService) (`50` JMeter threads, `50 ms` think time, `60s`, `15,000 ms` read timeout; artifacts in [`statistics.json`](./jmeter/reports/run_w3_dashboard/statistics.json) and [`DECISIONS.md`](./DECISIONS.md#adr-003-concurrency-isolation--elastic-buffering-benchmark-validation)). Note: `addExpenseAsync` measures **HTTP API ingress decoupling (`202 Accepted`)**, not background MySQL write drain rate (`maximum-pool-size` was restored to `20` in [`application.properties`](./expenseService/src/main/resources/application.properties) post-test).

| Endpoint | Samples | Throughput | Median (p50) | 90th Pct (p90) | Tail (p99) | Error % | Failure Mechanism |
|---|---:|---:|---:|---:|---:|---:|---|
| `POST /expense/v1/addExpense` (Sync DB Write) | 882 | 13.76 req/s | 3,008 ms | 3,035 ms | 15,012 ms | 2.04% | 18 JMeter `SocketTimeoutException` read timeouts waiting on 5-conn HikariCP pool |
| `POST /expense/v1/addExpenseAsync` (Kafka Enqueue) | 42,842 | **714.20 req/s** | **5.0 ms** | **32.0 ms** | **75.0 ms** | **0.00%** | Non-blocking Kafka socket enqueue; HTTP thread never blocks on JDBC pool |

### Multi-Corpus Offline NLP Benchmark (`dsService-main/eval/public_benchmark_results.json`)

Evaluated locally with [`evaluate_public.py`](./dsService-main/eval/evaluate_public.py) using the production `ModularRegexEngine -> LocalNlpEngine (spaCy en_core_web_sm)` hybrid pipeline (`0` external LLM API calls, `$0.00` inference cost):

| Public Dataset / Control | Samples | Key Measured Metrics (Hybrid Pipeline) | Latency p50 / p95 |
|---|---:|---|---|
| `TARizvi/indian-bank-txn-parsing` (`test_ood`) | 500 | **97.0%** exact amount · **96.2%** balance immunity · **98.6%** direction · **82.0%** unseen merchant (`78.7%` regex-only) | 1.01 ms / 14.31 ms |
| `TARizvi/indian-bank-txn-parsing` (`test_id`) | 500 | **95.2%** exact amount · **96.8%** direction · **93.8%** balance immunity · **75.25%** merchant (`68.9%` regex-only) | 1.38 ms / 15.52 ms |
| `Ranjit0034/finee-dataset` (English `test.jsonl`) | 5,464 | **98.89%** text-faithful amount (`81.55%` strict float) · **97.42%** direction · **100.0%** account (`107` labeled) · **100.0%** on `101` real ICICI rows | 0.84 ms / 14.05 ms |
| `gandharvbakshi/SMS-dataset-sample-10k` (OTPs) | 3,000 | **99.80%** real Indian OTP rejection (`0.20%` false-positive rate) | < 1.0 ms |
| UCI SMS Spam Collection (Negative Control) | 5,572 | **99.34%** spam rejection (`0.66%` false-positive rate) | < 1.0 ms |

<!-- Screenshot placeholders (drop captures in ./docs/screenshots/ and uncomment when ready):
![EventFlow Web Dashboard](./docs/screenshots/dashboard.png)
![JMeter W3 Benchmark Results](./docs/screenshots/jmeter-w3.png)
![Benchmarks Suite UI](./docs/screenshots/benchmarks-ui.png)
-->

---

## Quick Start & Verification

### 1. Boot Full Stack via Docker Compose

Prerequisites: **Docker** and **Docker Compose v2**.

```bash
cp .env.example .env
# Generate a 32-byte Base64 JWT_SECRET and update .env passwords:
python3 -c "import base64,os; print(base64.b64encode(os.urandom(32)).decode())"

docker compose up -d --build
```

Kong proxy listens on **`http://localhost:8000`**. All 4 microservices remain unexposed on the host and accept traffic strictly through Kong.

### 2. End-to-End API Smoke Check (Signup -> Async SMS Ingest -> Owner Status Poll)

```bash
# 1. Signup and extract JWT accessToken (password requires upper, lower, digit, and special char)
TOKEN=$(curl -s -X POST http://localhost:8000/auth/v1/signup \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_user","password":"Passw0rd!1","first_name":"Demo","last_name":"User","email":"demo@example.com","phone_number":9876543210}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['accessToken'])")

# 2. Submit SMS alert to Kong -> dsService (x-user-id overwritten from JWT sub) -> Kafka
EVENT_ID=$(curl -s -X POST http://localhost:8000/v1/ds/message \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"message":"Rs. 450.00 debited from HDFC A/C XX4589 to SWIGGY via UPI. Avl Bal Rs 12000"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['event_id'])")

# 3. Poll owner-checked persistence status
curl -s http://localhost:8000/expense/v1/status/$EVENT_ID -H "Authorization: Bearer $TOKEN"
```

To run the NLP parser regression suite locally (`dsService-main/`):

```bash
cd dsService-main && pip install -r requirements.txt && python -m spacy download en_core_web_sm
python -m unittest eval/test_parser_regression.py -v
```

---

## Repository Structure

```text
.
├── AuthService1/          # Spring Boot 3.4 / Java 21 — signup, login, BCrypt, JWT & refresh tokens -> user_service
├── Userservice/           # Spring Boot 4.0 / Java 21 — consumes user_service profile events -> MySQL userservice
├── expenseService/        # Spring Boot 4.0 / Java 21 — sync & async REST APIs, Kafka consumer, DLT recoverer
├── dsService-main/        # Python 3.11 / Flask — two-tier Regex + spaCy NER SMS parser & public eval suite
├── kong/                  # Declarative Kong 3.9 config template & JWT_SECRET startup renderer
├── mysql-init/            # MySQL 8.0 init script provisioning authservice, userservice, expenseservice schemas
├── jmeter/                # JMeter 5.6.3 sync vs. async load test plan & W3 statistics.json summary
├── frontend/              # Next.js 16 + TypeScript + Tailwind CSS dashboard & /benchmarks verification UI
├── android/               # Native Kotlin + Jetpack Compose companion client (Room, WorkManager, Keystore)
├── docs/                  # Architecture diagrams & archived legacy setup files
├── DECISIONS.md           # Architecture Decision Records (ADR-001 through ADR-010)
└── docker-compose.yml     # 8 long-running services + kong-config-init over expense-tracker-net
```

---

## Companion Clients (`./frontend` & `./android`)

* **[`./frontend`](./frontend) (Next.js 16, TypeScript, Tailwind CSS v4):**
  * Interactive SMS Ingestion Sandbox targeting `POST /v1/ds/message` with live `GET /expense/v1/status/{eventId}` polling.
  * `/benchmarks` view presenting verified W3 JMeter ingress curves, public multi-corpus NLP tables, live concurrency burst runner with sampled status probes, and idempotency/DLT probes.
  * Zero external font/analytics CDN requests (`npm install && npm run dev`).
* **[`./android`](./android) (Kotlin, Jetpack Compose, Room, WorkManager):**
  * Background Indian bank SMS broadcast filtering (`LocalSmsParser.kt`: TRAI sender-ID allowlist, OTP exclusion, `XX1234` PII masking).
  * Offline-first Room SQLite persistence with `ExpenseSyncWorker` (`NetworkType.CONNECTED`, exponential backoff) queueing sync to Kong.
  * Session storage encrypted with Android Keystore (`EncryptedSharedPreferences`, AES-256 GCM) plus offline guest tracking mode.

---

## Architecture Decisions & Known Production Gaps

Full design trade-offs are recorded in **[`./DECISIONS.md`](./DECISIONS.md)** (ADR-001 through ADR-010). Honest production gaps not yet implemented in this codebase:

1. **Transactional Outbox Pattern:** `AuthService1` commits to MySQL before publishing to Kafka (`user_service`), and `/expense/v1/addExpenseAsync` returns `202` before broker `acks=all` confirmation; production needs an atomic MySQL `outbox_events` table drained via Debezium CDC or a polling relay.
2. **Zero-Trust Service Auth & Secret Rotation:** Currently uses shared-secret `HS256` JWT validation solely at Kong with unencrypted internal container HTTP and host-bound dev ports (`3306`, `8001`, `8089`); `Userservice` `UserController` also lacks `X-User-Id` checks. Production requires `RS256`/JWKS, mTLS between Kong and services, and service-level authorization.
3. **Production WSGI Serving & Observability:** `dsService-main/Dockerfile` starts Flask's development server (`debug=True`), and `X-Correlation-ID` traces Kong, `dsService`, and `expenseService` logs without Logback JSON or an OpenTelemetry backend. Production should run Gunicorn workers behind metrics scraping (Micrometer/Prometheus consumer lag).
4. **Database Indexing & Migrations:** Services rely on Hibernate `ddl-auto=update` without Flyway migrations, and `expense` defines a unique index on `event_id` without a composite `(user_id, created_at DESC)` index for ledger reads at scale.
