import importlib
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

EVENT_PROCESSOR_PATH = Path(__file__).resolve().parents[1] / 'services' / 'event_processor'


def reset_prometheus_registry():
    from prometheus_client import REGISTRY

    for collector in list(REGISTRY._collector_to_names):
        REGISTRY.unregister(collector)


def load_processor():
    sys.modules.pop('app.main', None)
    sys.modules.pop('app', None)
    reset_prometheus_registry()
    fake_aiokafka = types.ModuleType('aiokafka')
    fake_aiokafka.AIOKafkaConsumer = object
    sys.modules['aiokafka'] = fake_aiokafka
    sys.path.insert(0, str(EVENT_PROCESSOR_PATH))
    return importlib.import_module('app.main')


def test_tracking_metadata_maps_bbox_and_camera_zone():
    processor = load_processor()
    from shared.event_schema import EventEnvelope, EventType, MetadataPayload

    event = EventEnvelope(
        event_id='evt-1',
        timestamp=datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc),
        camera_id='CAM_5',
        store_id='ST1008',
        event_type=EventType.tracking,
        confidence=0.93,
        metadata=MetadataPayload(bbox=[10, 20, 30, 40], track_id='track-1'),
    )

    assert processor._bbox_dict(event.metadata.bbox) == {
        'x1': 10.0,
        'y1': 20.0,
        'x2': 40.0,
        'y2': 60.0,
        'width': 30.0,
        'height': 40.0,
    }
    assert processor._zone_for_event(event, {}) == 'Checkout'


def test_explicit_zone_overrides_camera_default():
    processor = load_processor()
    from shared.event_schema import EventEnvelope, EventType, MetadataPayload

    event = EventEnvelope(
        event_id='evt-2',
        timestamp=datetime(2026, 6, 1, 10, 5, tzinfo=timezone.utc),
        camera_id='CAM_5',
        store_id='ST1008',
        event_type=EventType.tracking,
        metadata=MetadataPayload(track_id='track-1', zone_id='Fragrance'),
    )

    assert processor._zone_for_event(event, {}) == 'Fragrance'
