import asyncio
import json
import os
from datetime import datetime, timedelta

import redis.asyncio as redis
from supabase import create_client
from shared.logger import configure_json_logger

logger = configure_json_logger('pipeline.anomaly_detector')


def get_supabase_client():
    url = os.environ.get('SUPABASE_URL')
    key = os.environ.get('SUPABASE_KEY')
    if not url or not key:
        raise RuntimeError('SUPABASE_URL and SUPABASE_KEY are required')
    return create_client(url, key)


async def detect_anomalies(redis_client: redis.Redis, supabase):
    recent_counts = []
    store_id = os.environ.get('PIPELINE_STORE_ID', 'store-1')
    for _ in range(6):
        raw = await redis_client.get(f'live:occupancy:{store_id}')
        recent_counts.append(int(raw or 0))
        await asyncio.sleep(1)
    if len(recent_counts) < 2:
        return
    if recent_counts[-1] > max(recent_counts[:-1]) * 1.8 and recent_counts[-1] > 10:
        anomaly = {
            'alert_type': 'crowd_spike',
            'store_id': store_id,
            'severity': 'high',
            'confidence': 0.9,
            'timestamp': datetime.utcnow().isoformat(),
            'metadata': {'counts': recent_counts},
        }
        supabase.table('anomalies').insert(anomaly).execute()
        await redis_client.publish('alerts.updates', json.dumps(anomaly))


async def run_anomaly_detector():
    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    redis_client = redis.from_url(redis_url)
    supabase = get_supabase_client()
    while True:
        try:
            await detect_anomalies(redis_client, supabase)
        except Exception as exc:
            logger.error('Anomaly detector error: %s', exc)
        await asyncio.sleep(15)
