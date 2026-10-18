# EventFlow — SDE Interview Defense & Question Bank

This document captures real interview defense questions, the core engineering intuition, and polished answers based on what was built and tested in EventFlow.

---

## Workstream 1: Security & Perimeter Defense

### Q1. Why did you choose edge identity extraction (Kong Gateway) instead of having every backend microservice validate the JWT independently?
- **Intuition:** Verifying cryptographic HMAC-SHA256 signatures on every incoming request across multiple JVM and Python containers burns redundant CPU cycles. Centralizing verification at the edge gateway allows backend microservices to remain lean and focus strictly on domain logic.
- **Trade-off / Senior Answer:**
  > "We chose Edge Authentication at the gateway for performance and language agnosticism: signature verification happens once at Kong, which extracts the verified `sub` claim and forwards it upstream as `X-User-Id`. The trade-off is zero-trust perimeter reliance: internal services trust internal traffic. To make this safe, we completely locked down internal service ports (`ports:`) in Docker Compose, ensuring no internal container is reachable except through the gateway network."

### Q2. Explain the IDOR vulnerability you discovered in the tutorial codebase. How did you fix it?
- **Intuition:** The frontend previously passed an arbitrary `X-User-Id` header. Even though Kong validated the token signature, an authenticated user could forge `X-User-Id: attacker999` and tamper with another user's records.
- **Senior Answer:**
  > "The original tutorial suffered from an Insecure Direct Object Reference (IDOR). Clients supplied their own `X-User-Id` header alongside the Bearer token. Kong verified the token was valid, but did not match the header to the token's subject. An attacker with any valid account could access or delete any other user's expenses by simply altering the header. I fixed this by configuring a Kong `post-function` Lua plugin that automatically overrides any client-supplied `X-User-Id` with the cryptographic `sub` extracted directly from the verified JWT payload."

---

## Workstream 2: Kafka, Asynchronous Correctness & Resiliency

### Q1. A consumer crashes right after writing an expense to MySQL, but before committing the Kafka offset. What happens upon restart, and how does your architecture prevent corruption?
- **Your Core Insight:** Unique `event_id` and idempotency prevent duplicate expenses.
- **Polished Senior Answer:**
  > "Since Kafka commits offsets at-least-once, when the crashed consumer container restarts, Kafka re-delivers all messages starting from the last committed offset. The expense that was already written to MySQL will be read a second time. 
  > In EventFlow, we prevent duplicate records using two layers of idempotency:
  > 1. **Application-level check:** The consumer queries `expenseService.checkEventExist(eventId)` before executing business logic and early-returns if present.
  > 2. **Database safety net:** The `event_id` column has a `UNIQUE` constraint in MySQL. Even under concurrent race conditions or parallel re-deliveries, the database will reject duplicate inserts with a constraint violation rather than corrupting financial ledgers."

---

### Q2. Kafka guarantees at-least-once delivery by default. How did you achieve "effectively exactly-once" processing without distributed transactions or the heavy Kafka 2PC transaction coordinator?
- **Your Core Insight:** Idempotent consumer design.
- **Polished Senior Answer:**
  > "True end-to-end exactly-once across heterogeneous systems (Kafka to MySQL) typically requires two-phase commit (2PC) or the Kafka Transactional API, both of which introduce high latency and coordination overhead. 
  > Instead, we designed **Effectively Exactly-Once** processing using an **Idempotent Consumer**:
  > - The ingestion service (`dsService`) generates a UUID `event_id` at the entry point.
  > - Kafka guarantees that every message arrives *at least once*.
  > - The consumer treats message processing as an idempotent operation: processing the identical `event_id` once, twice, or ten times produces the exact same single database state."

---

### Q3. How do you choose the partition key for Kafka messages, and what breaks if you partition by `user_id` when one user has massive traffic (a "hot key")?
- **The Concept:**
  - A Kafka topic is divided into partitions.
  - If a message has a **key**, Kafka computes: `hash(key) % num_partitions`.
  - All messages with the **same key** always land on the **same partition**.
- **Polished Senior Answer:**
  > "We use `user_id` as the partition key to guarantee **strict chronological ordering** for a given user's financial transactions. Because only one consumer instance in a consumer group reads from a specific partition at any time, all events for `user_id = A` are processed sequentially without race conditions.
  > 
  > **The Hot Key Failure Mode:** If one enterprise user or bot submits thousands of transactions per second, all of their messages hash to the exact same partition. That single partition experiences high consumer lag and saturates its assigned consumer thread, while other partitions sit idle. 
  > To mitigate hot keys in production:
  > 1. Add salting (e.g., `user_id + "_" + random(1..N)`) if strict global ordering per user is not strictly required.
  > 2. Rate limit abusive tenants at the API gateway before they reach the Kafka producer."

---

### Q4. What happens if a corrupted message (a "poison pill", e.g., malformed JSON) arrives on the topic without error handling? How did you solve it?
- **The Problem:**
  - Standard Jackson/Kafka deserializers throw an exception inside the consumer poll loop before your listener method even runs.
  - The offset is never committed, so on the next poll, Kafka gives the consumer the exact same bad message.
  - The consumer loops forever crashing on the same offset: **Head-of-Line (HoL) Blocking** stalls all subsequent valid messages on that partition.
- **Polished Senior Answer:**
  > "Without proper deserialization isolation, a poison pill causes indefinite retries and stalls the entire partition. In EventFlow, we solved this with a two-part Spring Kafka configuration:
  > 1. **`ErrorHandlingDeserializer`:** Instead of throwing and crashing during record polling, it catches deserialization exceptions, wraps the raw bytes, and attaches failure metadata to the Kafka record headers.
  > 2. **`DefaultErrorHandler` + `DeadLetterPublishingRecoverer`:** The error handler retries transient errors 3 times with a 1-second fixed backoff (`FixedBackOff(1000L, 3L)`). If deserialization fails or retries are exhausted, `DeadLetterPublishingRecoverer` automatically publishes the raw payload to `expense_service.DLT` along with the exception stack trace headers, and cleanly commits the offset so the consumer moves forward immediately."

---

### Q5. When the user sends a message, they receive an HTTP 202 Accepted with an `event_id`. How does the client find out if the expense was successfully processed or failed?
- **The Engineering Reality:**
  - HTTP `202 Accepted` means: *"We received your request and validated basic syntax, but asynchronous processing has not finished."*
- **Polished Senior Answer:**
  > "HTTP 202 decouples ingestion latency from database writes. To reconcile the eventual consistency for the client, there are two primary design patterns:
  > 1. **Short Polling:** The client queries a status endpoint (`GET /expense/v1/status/{event_id}`). The service checks the DB (persisted), the active queue (pending), or the DLT (failed).
  > 2. **Push Notifications:** The server pushes status updates to the client via WebSockets or Server-Sent Events (SSE) upon consumer persistence.
  > 
  > In EventFlow v2, the immediate contract returns `202 Accepted` with the tracking UUID; adding the queryable status polling endpoint is the next planned iteration."

---

## Workstream 3: Performance, Benchmarking & Connection Pooling

### Q1. Why did you benchmark two endpoints inside the same service rather than comparing your Python service to Java?
- **Intuition:** Testing Python against Java tests the programming language runtimes, not the architecture.
- **Polished Senior Answer:**
  > "In early versions of the project, synchronous writes went to Java while asynchronous writes went through Python (`dsService`). An interviewer would rightly critique that as a confounding variable: you're testing Python GIL and single-threaded event loops against Java's multi-threaded Tomcat. To isolate the variable scientifically, I implemented both `/addExpense` (sync) and `/addExpenseAsync` (async via Kafka) inside the exact same Spring Boot service with identical JSON payloads, ensuring the only variable measured was the architectural queueing layer."

---

### Q2. What happened to your database connection pool under load, and what specific exception was thrown?
- **Intuition:** When 50 concurrent users requested connections from a 5-connection pool, threads queued up and timed out.
- **Polished Senior Answer:**
  > "We constrained HikariCP to 5 connections with a 3,000ms connection timeout to simulate peak traffic contention. Under 50 concurrent users at 50ms think time (~700 requests/second), 45 threads were permanently blocked waiting for a free database connection. 
  > Once the 3-second timeout elapsed, HikariCP threw `java.sql.SQLTransientConnectionException: Connection is not available, request timed out after 3000ms`. As a result, the sync endpoint collapsed: throughput dropped to 13.76 req/sec, median latency spiked to 3,008ms, p99 reached 15,012ms, and 2.04% of requests failed with HTTP 500."

---

### Q3. Why did the Kafka-backed endpoint maintain 714 requests/sec and 5ms median latency under the exact same load?
- **Intuition:** Web threads never touch MySQL or HikariCP connections.
- **Polished Senior Answer:**
  > "The asynchronous endpoint decouples HTTP ingestion from MySQL transaction latency. When a request hits `/addExpenseAsync`, the Tomcat web thread validates the DTO and invokes `KafkaTemplate.send()`, which appends the record into Kafka's in-memory socket buffer in ~2–5ms. 
  > The web thread immediately returns `HTTP 202 Accepted` and releases back to the Tomcat pool. Because web threads never acquire HikariCP connections, there is zero connection queueing on the ingress path. Under the exact same 50 concurrent users, it completed 42,842 requests at 714.2 req/sec with a 5ms median latency and 0% errors."

---

### Q4. What does your benchmark NOT prove?
- **Honest Senior Answer:**
  > "It does NOT prove that Kafka makes MySQL write faster. The physical write speed to disk is still strictly bounded by MySQL's I/O capacity and the 5-connection pool. 
  > What the benchmark proves is **elastic shock-absorption (load leveling)**: during a sudden traffic burst, clients experience sub-10ms response times without timeouts, while Kafka safely buffers the burst in memory/disk and allows the consumer to drain and persist into MySQL at a steady, sustainable pace."

---

### Q5. Where does Kafka make things worse?
- **Senior Answer:**
  > "Kafka introduces three trade-offs:
  > 1. **Single-request latency:** For a single user on an idle server, direct DB write is ~15ms, whereas Kafka write + consumer poll + DB write is ~25–30ms end-to-end.
  > 2. **Eventual consistency:** The client cannot immediately re-query their expense list and expect the new record; they must rely on short-polling or push notifications until the consumer finishes.
  > 3. **Operational overhead:** Introducing ZooKeeper/KRaft, broker clusters, partition sizing, and monitoring consumer lag significantly increases architectural complexity compared to a direct database transaction."

---

## Workstream 4: Machine Learning & Ingestion Architecture

### Q1. Why did you remove cloud LLMs (Mistral/OpenAI) from the transaction ingestion path?
- **Intuition:** Latency, cost, privacy, and hallucination.
- **Polished Senior Answer:**
  > "Calling a cloud LLM for every financial SMS introduces an unacceptable 1,000ms+ network latency, recurring token costs, and severe DPDP Act privacy violations by leaking unmasked financial data. Furthermore, LLMs frequently hallucinate by picking up 'Available Balance' instead of 'Transaction Amount'. We replaced it with a 2-tier local architecture: a sub-millisecond regex classifier for 85% of standard TRAI-compliant bank SMS, falling back to a compact, local 12MB spaCy NLP model for conversational inputs, achieving 99% accuracy in under 10ms with zero cloud egress."

---

### Q2. Should you run the spaCy NLP model on the mobile client or on the backend server?
- **Intuition:** Regex on client; heavy NLP runtimes on backend server.
- **Polished Senior Answer:**
  > "A real engineer partitions the workload:
  > - **On-Device (Client):** Ideal for lightweight Regex and Sender-ID whitelisting. It filters 85%+ of messages locally in <0.1ms, so raw unparsed SMS never leaves the user's phone.
  > - **Backend Server:** Hosts the spaCy NLP runtime. Shipping full Python/spaCy binaries onto Android adds 40MB+ of bloat to the APK and causes battery drain/memory pressure during background message intercept. By placing spaCy on our microservice backend, we keep the client lean and update parsing models dynamically without requiring app store updates."

---

### Q3. How did you balance privacy against usability in the expense schema?
- **Intuition:** Mask sensitive account numbers, discard OTPs/balances, retain bank and category context.
- **Polished Senior Answer:**
  > "We expanded beyond the 3-field tutorial schema into a production-grade financial contract. We enforce a zero-knowledge policy for sensitive identifiers: account and card numbers are strictly truncated to their last 4 digits (`XX1234`), balance inquiry messages and OTPs are rejected immediately, and raw text is stripped of personal VPA handles. However, we preserve usability by capturing payment mode, bank name, transaction type (debit/credit), and merchant category to enable granular budgeting."

---

## Workstream 5: Frontend Architecture, Dual-Channel Ingestion & Stress Test Defense

### Q1. Why build both a Web Dashboard (Next.js) and an Android Mobile App? What purpose does each serve in an SDE interview?
- **Intuition:** Match the interface to the audience. Interviewers have 20–30 minutes and will not sideload an APK on their personal phone, but end-users rely on background SMS capture.
- **Polished Senior Answer:**
  > "We adopted a deliberate **Dual-Channel Strategy**:
  > 1. **The Web Dashboard (Next.js 16 + Tailwind CSS):** Designed as the primary interview showcase. Interviewers can open a browser tab, log in with a single click, simulate bank SMS alerts, watch microsecond NLP extraction, observe live Kafka event polling (`event_id`), and run concurrent HTTP stress tests against Kong Gateway with zero installation friction.
  > 2. **The Android Mobile Client (Kotlin):** Represents the real-world automated production ingestion engine. It handles native Android `BroadcastReceiver` / `NotificationListenerService` hooks, filters TRAI bank sender codes (`VM-HDFCBK`), and sanitizes PII locally before sending authenticated payloads upstream."

---

### Q2. How do Indian FinTech leaders (Truecaller, Walnut/Axio, CRED) handle Android SMS permissions legally and technically?
- **Intuition:** Google Play's 2019 SMS Policy cracked down on `READ_SMS` and `RECEIVE_SMS`. Different companies use different architectural workarounds.
- **Polished Senior Answer:**
  > "Following Google Play's 2019 crackdown on call log and SMS permissions, apps cannot freely read SMS in the background:
  > - **Truecaller:** Registers as the phone's **Default SMS App** (`ROLE_SMS`), which gives it first-class OS permission to intercept all incoming SMS.
  > - **Axio (formerly Walnut):** Submitted an official **Personal Financial Management (PFM) declaration** to Google, undergoing rigorous security audits and privacy verifications to retain `RECEIVE_SMS` access.
  > - **CRED / Fold:** Avoids SMS permissions entirely! They use Android's **`NotificationListenerService`** (`BIND_NOTIFICATION_LISTENER_SERVICE`). When banks send transaction push notifications or SMS popups, the app parses the system notification ticker text without ever accessing the SMS inbox.
  > - **EventFlow:** For development and prototype evaluation, we use a standard `SMS_RECEIVED` receiver with strict local allowlisting; for production Play Store compliance, we architect around the `NotificationListenerService` pattern."

---

### Q3. How does the frontend visualize distributed systems concepts like eventual consistency and idempotency?
- **Intuition:** Make invisible backend mechanics visible on the screen.
- **Polished Senior Answer:**
  > "Instead of treating the UI as a simple CRUD form, we built an **Engineering Defense Suite (`/benchmarks`)**:
  > 1. **Kafka Event Tracker:** When an SMS is ingested, the client receives `HTTP 202 Accepted` with a UUID `event_id`. The UI initiates short-polling on `GET /expense/v1/status/{eventId}` every 600ms, visually transitioning across states: `QUEUED_TO_KAFKA` $\rightarrow$ `KAFKA_BROKER` $\rightarrow$ `SPRING_BOOT_CONSUMER` $\rightarrow$ `MYSQL_COMMITTED`.
  > 2. **Exactly-Once Idempotency Lab:** Fires 3 identical requests with the same `event_id` and verifies that MySQL's `UNIQUE KEY (event_id)` drops duplicates to ensure a single immutable database record.
  > 3. **Poison Pill / DLT Isolation Lab:** Injects a malformed negative amount and proves that Spring Kafka's `DeadLetterPublishingRecoverer` isolates the event to `expense_service.DLT` without stalling consumer partition offsets.
  > 4. **Live In-Browser Concurrency Runner:** Dispatches bursts of 10 to 50 concurrent requests simultaneously through Kong Gateway, measuring round-trip latency and rendering real-time response histograms."
