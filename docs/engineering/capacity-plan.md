# Synthetic capacity plan

**No application benchmarks exist.** The workload is hypothetical, the queue arithmetic is an idealized estimate and the objectives are targets for later measurement on the [development machine](environment.md).

## Workload assumptions

| Quantity | Synthetic value |
| --- | ---: |
| Participants | 10,000 |
| Problems | 6 |
| Duration | 2 hours = 7,200 seconds |
| Submissions per participant | 8 across all problems |
| Original verdict events | 80,000 |
| Complaints | 1,000 |
| Investigation incidents | 50 |
| Active organizer clients | 20 |
| Aggregated dashboard polling interval | 3 seconds |

Assume one original verdict event per submission. Revisions, retries, complaints and inference work are separate load. An event is a logical input. A single HTTP request can batch events, and one event can trigger several database transactions. A pool can reuse one connection for many sequential transactions. Request rates alone cannot size concurrent connections.

## Theoretical estimates

| Question | Calculation | Estimate |
| --- | --- | --- |
| Average arrival rate | 10,000 × 8 / 7,200 | 11.11 events/s |
| Burst volume | 110 events/s × 60 s | 6,600 events |
| Remaining arrivals | (80,000 − 6,600) / (7,200 − 60) | 10.28 events/s |
| Dashboard load | 20 clients × 1 request / 3 s | 6.67 HTTP requests/s on average |
| Backlog after burst | (110 − 80) × 60 | 1,800 events |
| Drain time | 1,800 / (80 − 73,400 / 7,140) | 25.82 s |

The burst replaces one minute of normal traffic. With an initially empty queue, constant service at an **assumed** 80 events/s delivers 4,800 during the burst. Continued arrivals leave about 69.72 events/s of spare capacity afterward. Recovery assumes enough contest time remains and no additional interruptions. Synchronized dashboard clients could still send 20 requests together. Measure bursts separately from averages.

## Proposed measurement protocol

- Start with exact [seven-attempt correctness](../product/reference-scenario.md), then generate 100, 1,000 and 10,000 participant workloads. Vary ingest at 10, 50 and 110 events/s. Treat the fixed-total burst above as a separate profile.
- Exercise **1, 5 and 20 concurrent dashboard readers**, each polling every three seconds. Record actual request rates, poll overlap and client scheduling.
- Compare **single-event versus batched ingestion** with the same event sequence and offered events/s. Record events per request, flush interval and actual requests/s. Measure batch assembly delay separately from receipt latency.
- Pair **AI-disabled** and **bounded AI-enabled** runs on the same workload and incident schedule. Apply the [investigation budgets](../architecture/ai-architecture.md#investigation-sequence) including one concurrent inference request. Record model, context size, call counts and deadline outcomes. Keep the interruption test AI-disabled.
- Define each primary configuration by participant count, offered rate, concurrent readers, ingestion mode and batch settings, AI profile and fault scenario. Run **three comparable trials per primary configuration**. Preserve workload seed, revision, environment, warm-up, measurement window, power and memory conditions, concurrent services and raw counts. Change one factor per paired comparison. Report each trial, variation and tail latencies. Avoid extrapolation to production.

### Performance objectives

- At 50 events/s target **p95 receipt latency below 300 ms** from client send to acknowledgement of durable commit. Record failures, timeouts, batch size and end-to-end processing lag separately.
- Reconcile committed event IDs and durable effects against source manifests after retries, restarts and drain. Target zero lost committed events and zero duplicate committed effects.
- For the interruption trial use 10,000 participants, 50 events/s continuing through a 30-second worker stop, 20 polling clients and AI disabled. Starting caught up, target return to pre-stop queue depth and lag within two minutes of restart. The pause alone adds 1,500 events. Track receipt availability separately.

### Independent measurements

Collect separate time series on the same trial clock. A slow receipt alone cannot identify database contention, queueing or inference cost.

| Signal | Measurement per configuration and trial |
| --- | --- |
| API latency | Separate ingest receipt and dashboard read distributions in milliseconds, including p95, request counts and errors. |
| Database contention | Lock wait counts and durations, blocked transactions, deadlocks and connection pool waits. |
| Queue age | Oldest ready job age and enqueue-to-claim delay by work class, alongside backlog depth and drain time. |
| Memory pressure | System pressure, swap growth and per-process peak working sets over the measurement window. |
| Inference | Queue wait and model execution latency separately, peak memory, completed requests and timeouts. Mark inference metrics as not applicable for disabled runs. |

### Measured results

No application results yet. The [Phase 1 observations](performance.md) cover a single-process domain calculation only. Future reports should identify each configuration and trial, link raw observations and compare them with the objectives separately from the theoretical estimates.

## Memory planning for 8 GB unified memory

Reserve headroom for macOS and the editor first. Measure system memory pressure, swap growth and peak working sets across the whole profile. Shared mappings can distort sums of per-process figures. No model fit or fixed allocation is assumed.

| Consumer | What to budget and vary |
| --- | --- |
| PostgreSQL | Shared buffers, active connections, concurrent sorts and cache pressure |
| FastAPI and workers | Interpreter copies, in-flight payloads, batch sizes and simultaneous jobs |
| React client | Vite development process, browser tabs, retained rows and chart history |
| Embeddings and vector storage | Encoder weights, batch activations, vector count × dimensions × bytes per value, index overhead and resident pages versus disk |
| Quantized language model | Weight footprint plus runtime buffers and KV cache growing with context length, layers and concurrent sequences |
| Docker | VM overhead, container working sets, mounted volumes and filesystem cache |

| Execution profile | Isolation plan |
| --- | --- |
| Core development | Native database, API, one worker and web client. Disable inference. |
| ML training | Run one bounded experiment, reduce batch size and stop unrelated workloads. |
| AI investigation | One local inference request, capped context, avoid simultaneous training. Fall back to manual review under pressure. |
| Performance testing | Fix client and worker counts, record generator overhead and separate AI-on from AI-off trials. |
| Infrastructure experiments | Compare native and Compose footprints before isolated Kubernetes exercises. Stop if pressure prevents meaningful results. |
