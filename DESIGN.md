# Store Intelligence Design

## Overview

This platform ingests CCTV video frames, performs person detection and tracking, resolves visitor sessions, and exposes real-time store intelligence metrics through an API and dashboard.

## Architecture

```mermaid
flowchart LR
  Video["CCTV Videos / Camera Streams"] -->|frames| Detection["YOLOv8n + ByteTrack"]
  Detection -->|events| Redis["Redis Streams / live counters"]
  Detection -->|events| Supabase["Supabase PostgreSQL"]
  Redis --> API["FastAPI Business Logic"]
  Supabase --> API
  API --> Dashboard["React Dashboard"]
  API --> Prometheus["Metrics Exporter"]
```

## Component Descriptions

- `detection` / `tracking`: Detects people and assigns track IDs to follow visitors across frames.
- `event_processor`: Persists raw event streams and visitor sessions into Supabase.
- `api_gateway`: Serves real-time metrics, funnel analytics, anomalies, heatmap, and sales correlation endpoints.
- `redis`: Maintains live occupancy counters, camera heartbeats, and pipeline liveness state.
- `supabase`: Stores durable visitor events, sessions, zone dwell, anomalies, transactions, and camera status.
- `dashboard`: React UI that renders the single-page review dashboard.

## Data Flow

1. Camera frames are ingested and published to the pipeline.
2. YOLOv8 detects persons and ByteTrack assigns per-camera tracking IDs.
3. The tracker publishes entry/exit, zone, and anomaly events.
4. Events are written to Supabase and Redis for durable storage and live state.
5. FastAPI consumes Redis live counters and Supabase history to power endpoints.
6. The dashboard refreshes live display state every 5 seconds.

## Database Schema

- `visitor_events`: Raw crossing and zone events for every detected visitor action.
- `visitor_sessions`: Resolved entry-exit visits with dwell time and zone path.
- `zone_dwell`: Per-zone dwell records for each visit.
- `anomalies`: Persisted anomaly alerts for crowd spikes and unusual behavior.
- `transactions`: Sales ground truth imported from CSV.
- `camera_status`: Live camera health and heartbeat state.

## Camera-to-Zone Mapping

- `CAM_1` -> Skincare
- `CAM_2` -> Makeup
- `CAM_3` -> Entry/Exit with virtual line at `entry_line_y: 0.75`
- `CAM_4` -> Stockroom / staff-only area
- `CAM_5` -> Checkout / billing counter

## Assumptions

- Store hours are 10:00-22:00.
- Sessions longer than 180 minutes are staff.
- Re-entry within 10 minutes is treated as the same visit.
- CAM_4 detections are staff and excluded from visitor metrics.
- Conversion uses CSV transactions as ground truth.
- Redis is the live state layer; Supabase is the source of truth.
