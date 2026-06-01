def normalize_reentry(events):
    unique = {}
    for event in events:
        key = (event['metadata'].get('track_id'), event['event_type'], event['camera_id'])
        if key not in unique:
            unique[key] = event
    return list(unique.values())
