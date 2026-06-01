# Architecture Choices

## Camera zone mapping from footage

What: Camera zones were determined by visual inspection of the provided footage.
Why: CAM_3 was identified as the entry/exit camera because the glass entrance door and entrance mat are clearly visible. CAM_4 covers the stockroom/back area, so all persons detected there are automatically flagged as staff and excluded from visitor metrics. CAM_5 covers the billing counter with the laptop and barcode scanner visible.
Trade-off: This relies on fixed camera placement for the challenge footage, but gives clear and auditable zone logic.
Alternative rejected: treating every camera equally for visitor counting, because the stockroom camera would inflate customer metrics.

## Supabase for durable storage

What: Store all events, sessions, anomalies, and transactions in Supabase/PostgreSQL.
Why: Offers managed storage, SQL analytics, and fast development without self-hosted database ops.
Trade-off: Requires internet access and cloud credentials, but removes local Postgres maintenance.
Alternative rejected: self-hosted PostgreSQL with local containers — heavier for a hackathon review.

## Redis for real-time counters

What: Keep occupancy, camera heartbeats, and pipeline liveness in Redis.
Why: Redis provides sub-second live state and simple stream semantics for event buffering.
Trade-off: Introduces a separate cache layer, but keeps hot path state fast and ephemeral.
Alternative rejected: storing all live metrics in Postgres — too slow for live occupancy.

## Redis Streams over Kafka

What: Use Redis streams for low-volume real-time event flow.
Why: 25 events/sec is trivial for Redis; Kafka adds unnecessary complexity and memory overhead.
Trade-off: Redis is less robust than Kafka at very high scale, but it is simpler for the challenge.
Alternative rejected: Kafka / Redpanda — appropriate at scale, but overkill for 5 cameras.

## YOLOv8n on CPU

What: Use YOLOv8n for person detection.
Why: It is lightweight enough to run without a GPU while still providing solid retail detection.
Trade-off: Slightly lower accuracy than larger YOLO models, but much better review-time performance.
Alternative rejected: YOLOv8s/m — more accurate but too slow on CPU for 5 fps.

## Session resolution in Supabase

What: Build sessions from entry/exit events and store them in Supabase.
Why: Ensures every computed metric is reproducible from durable source-of-truth data.
Trade-off: Requires additional DB joins for analytics, but gives consistent reporting.
Alternative rejected: in-memory session state only — would lose durability and auditability.

## Fallback event file

What: Write to `data/events.jsonl` when Supabase is unavailable.
Why: Provides graceful degradation and ensures the pipeline never loses events.
Trade-off: Requires local disk storage, but is a reliable fallback for cloud outages.
Alternative rejected: fail-fast on DB errors — unacceptable for production-ready design.
