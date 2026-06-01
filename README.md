# Purplle Store Intelligence Platform

A production-oriented retail intelligence system for CCTV ingestion, person detection, tracking, business metrics, alerts, and a live operator dashboard.

## What It Does

- Ingests MP4/RTSP camera footage and publishes frame events.
- Runs person detection and multi-object tracking through Redpanda topics.
- Materializes tracking events into `visitor_events`, `visitor_sessions`, and `zone_dwell`.
- Computes footfall, unique visitors, live occupancy, dwell time, funnel, sales correlation, anomalies, and zone traffic from Postgres/Redis.
- Serves a Vite dashboard backed by the FastAPI gateway.
- Includes Prometheus/Grafana monitoring and Docker Compose orchestration.

## Repository Structure

- `services/` - ingestion, detection, tracking, event processor, alerting, analytics, and API gateway services
- `dashboard/` - Vite/React dashboard
- `migrations/` - Postgres schema used by the Supabase-compatible container
- `shared/` - shared config, logging, and event envelope schema
- `tests/` - unit and API smoke tests for detection, tracking edge cases, business mapping, and endpoints
- `infra/` - NGINX reverse proxy configuration
- `monitoring/` - Prometheus and Grafana configuration
- `footage/` - local CCTV footage mounted into video ingestion

## Local Run

1. Copy `.env.example` to `.env` and adjust values if needed.
2. Start the full stack:

   ```powershell
   docker compose up --build
   ```

3. Open:

   - Dashboard: `http://localhost:3001`
   - API docs: `http://localhost:8001/docs`
   - Reviewer root endpoint: `http://localhost:8001/`
   - Metrics endpoint: `http://localhost:8001/api/v1/metrics`
   - Funnel endpoint: `http://localhost:8001/api/v1/funnel`
   - Grafana: `http://localhost:3000`

## Data Flow

`video_ingestion` publishes frames to Redpanda, `detection` publishes person detections, `tracking` assigns track IDs, and `event_processor` persists raw events plus derived visitor sessions and zone dwell. The API gateway reads those materialized tables, transactions, camera status, and Redis live occupancy to serve dashboard metrics.

## Tests

Run the Python tests:

```powershell
pytest
```

Run the dashboard build:

```powershell
cd dashboard
npm run build
```

## Important Endpoints

- `GET /` - reviewer-friendly API index
- `GET /healthz` - API health
- `GET /api/v1/metrics` - computed business KPIs
- `GET /api/v1/funnel` - session-based funnel with staff excluded
- `GET /api/v1/zones` - zone dwell and traffic
- `GET /api/v1/anomalies` - anomaly feed
- `GET /api/v1/sales-correlation` - hourly footfall and transaction correlation
