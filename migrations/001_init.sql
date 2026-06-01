-- Supabase schema for the Purplle Store Intelligence System

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE visitor_events (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type    TEXT NOT NULL CHECK (event_type IN ('entry', 'exit', 'zone_enter', 'zone_exit')),
  track_id      TEXT NOT NULL,
  global_track_id TEXT,
  camera_id     TEXT NOT NULL,
  zone          TEXT,
  timestamp     TIMESTAMPTZ NOT NULL,
  confidence    FLOAT,
  bounding_box  JSONB,
  is_staff      BOOLEAN DEFAULT FALSE,
  group_id      TEXT,
  created_at    TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(track_id, camera_id, timestamp)
);

CREATE INDEX idx_visitor_events_timestamp      ON visitor_events(timestamp);
CREATE INDEX idx_visitor_events_track_id       ON visitor_events(track_id);
CREATE INDEX idx_visitor_events_global_track   ON visitor_events(global_track_id);
CREATE INDEX idx_visitor_events_type           ON visitor_events(event_type);

CREATE TABLE visitor_sessions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  global_track_id TEXT NOT NULL,
  entry_time      TIMESTAMPTZ NOT NULL,
  exit_time       TIMESTAMPTZ,
  dwell_minutes   FLOAT,
  entry_camera    TEXT NOT NULL,
  exit_camera     TEXT,
  zones_visited   TEXT[] DEFAULT ARRAY[]::TEXT[],
  is_staff        BOOLEAN DEFAULT FALSE,
  is_reentry      BOOLEAN DEFAULT FALSE,
  converted       BOOLEAN DEFAULT FALSE,
  created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_sessions_entry_time       ON visitor_sessions(entry_time);
CREATE INDEX idx_sessions_global_track_id  ON visitor_sessions(global_track_id);
CREATE INDEX idx_sessions_is_staff         ON visitor_sessions(is_staff);

CREATE TABLE zone_dwell (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id      UUID REFERENCES visitor_sessions(id) ON DELETE CASCADE,
  global_track_id TEXT NOT NULL,
  zone            TEXT NOT NULL,
  camera_id       TEXT NOT NULL,
  enter_time      TIMESTAMPTZ NOT NULL,
  exit_time       TIMESTAMPTZ,
  dwell_seconds   FLOAT,
  created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_zone_dwell_zone       ON zone_dwell(zone);
CREATE INDEX idx_zone_dwell_session_id ON zone_dwell(session_id);

CREATE TABLE anomalies (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  anomaly_type  TEXT NOT NULL,
  description   TEXT NOT NULL,
  severity      TEXT CHECK (severity IN ('low', 'medium', 'high')),
  camera_id     TEXT,
  zone          TEXT,
  timestamp     TIMESTAMPTZ NOT NULL,
  metadata      JSONB,
  resolved      BOOLEAN DEFAULT FALSE,
  created_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_anomalies_timestamp ON anomalies(timestamp);
CREATE INDEX idx_anomalies_type      ON anomalies(anomaly_type);
CREATE INDEX idx_anomalies_severity  ON anomalies(severity);

CREATE TABLE transactions (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id          TEXT UNIQUE NOT NULL,
  invoice_number    TEXT,
  order_date        DATE,
  order_time        TIME,
  order_timestamp   TIMESTAMPTZ,
  store_id          TEXT,
  customer_name     TEXT,
  customer_number   TEXT,
  product_name      TEXT,
  brand_name        TEXT,
  dep_name          TEXT,
  sub_category      TEXT,
  brand_type        TEXT,
  salesperson_id    TEXT,
  salesperson_name  TEXT,
  qty               INTEGER,
  gmv               FLOAT,
  nmv               FLOAT,
  total_amount      FLOAT,
  linked_session_id UUID REFERENCES visitor_sessions(id),
  created_at        TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_transactions_timestamp ON transactions(order_timestamp);

CREATE TABLE camera_status (
  camera_id       TEXT PRIMARY KEY,
  is_active       BOOLEAN DEFAULT TRUE,
  last_heartbeat  TIMESTAMPTZ,
  total_frames    INTEGER DEFAULT 0,
  fps_current     FLOAT,
  zone_covered    TEXT,
  error_message   TEXT,
  updated_at      TIMESTAMPTZ DEFAULT NOW()
);

INSERT INTO camera_status (camera_id, zone_covered) VALUES
  ('CAM_1', 'Skincare'),
  ('CAM_2', 'Makeup'),
  ('CAM_3', 'Entry'),
  ('CAM_4', 'Stockroom'),
  ('CAM_5', 'Checkout')
ON CONFLICT (camera_id) DO NOTHING;

-- Users table for authentication
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  username TEXT UNIQUE NOT NULL,
  hashed_password TEXT NOT NULL,
  full_name TEXT,
  email TEXT UNIQUE,
  is_active BOOLEAN DEFAULT TRUE,
  is_superuser BOOLEAN DEFAULT FALSE,
  roles TEXT[] DEFAULT ARRAY[]::TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_users_username ON users(username);
