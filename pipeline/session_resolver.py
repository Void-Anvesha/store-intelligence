from datetime import datetime, timedelta
from typing import Dict, List


def resolve_sessions(events: List[Dict]) -> List[Dict]:
    sessions = []
    visitors: Dict[str, Dict] = {}
    for event in sorted(events, key=lambda item: item['timestamp']):
        visitor_id = event['metadata'].get('track_id') or event['camera_id']
        if visitor_id not in visitors:
            visitors[visitor_id] = {'first_seen': event['timestamp'], 'last_seen': event['timestamp'], 'camera_ids': {event['camera_id']}}
        else:
            visitors[visitor_id]['last_seen'] = event['timestamp']
            visitors[visitor_id]['camera_ids'].add(event['camera_id'])
    for visitor_id, record in visitors.items():
        sessions.append({
            'visitor_id': visitor_id,
            'start_time': record['first_seen'],
            'end_time': record['last_seen'],
            'duration_seconds': int((record['last_seen'] - record['first_seen']).total_seconds()),
            'camera_ids': list(record['camera_ids']),
        })
    return sessions
