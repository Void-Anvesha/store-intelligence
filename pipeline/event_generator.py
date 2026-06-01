import asyncio
import json
import os
import uuid
from datetime import datetime

import redis.asyncio as redis
from supabase import create_client
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from shared.logger import configure_json_logger

logger = configure_json_logger('pipeline.event_generator')


def get_supabase_client():
    url = os.environ.get('SUPABASE_URL')
    key = os.environ.get('SUPABASE_KEY')
    if not url or not key:
        raise RuntimeError('SUPABASE_URL and SUPABASE_KEY are required')
    return create_client(url, key)


async def publish_event(redis_client: redis.Redis, event: EventEnvelope):
    await redis_client.xadd('events.stream', {'payload': event.model_dump_json()})
    await redis_client.incr(f'live:occupancy:{event.store_id}')
    await redis_client.lpush(f'live:events:{event.store_id}', event.model_dump_json())
    await redis_client.ltrim(f'live:events:{event.store_id}', 0, 99)


async def save_visitor_event(supabase, event: EventEnvelope):
    payload = event.model_dump()
    data = {
        'event_id': payload['event_id'],
        'timestamp': payload['timestamp'].isoformat(),
        'camera_id': payload['camera_id'],
        'store_id': payload['store_id'],
        'event_type': payload['event_type'],
        'confidence': payload['confidence'],
        'metadata': payload['metadata'],
    }
    supabase.table('visitor_events').insert(data).execute()


async def run_event_generator():
    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    redis_client = redis.from_url(redis_url)
    supabase = get_supabase_client()
    last_id = '0'
    while True:
        records = await redis_client.xread({'tracking.events': last_id}, count=10, block=500)
        if not records:
            await asyncio.sleep(0.2)
            continue
        for _, messages in records:
            for message_id, fields in messages:
                payload = fields.get(b'payload') or fields.get('payload')
                if isinstance(payload, bytes):
                    payload = payload.decode('utf-8')
                event_json = json.loads(payload)
                event = EventEnvelope.model_validate(event_json)
                await publish_event(redis_client, event)
                await asyncio.to_thread(save_visitor_event, supabase, event)
                last_id = message_id
