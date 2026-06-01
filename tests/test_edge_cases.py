import importlib
import sys
import types
from pathlib import Path

TRACKING_PATH = Path(__file__).resolve().parents[1] / 'services' / 'tracking'
EVENT_PROCESSOR_PATH = Path(__file__).resolve().parents[1] / 'services' / 'event_processor'


def reset_prometheus_registry():
    from prometheus_client import REGISTRY

    for collector in list(REGISTRY._collector_to_names):
        REGISTRY.unregister(collector)


def test_tracker_creates_new_track_for_non_overlapping_reentry():
    sys.modules.pop('app.main', None)
    sys.modules.pop('app', None)
    reset_prometheus_registry()
    sys.path.insert(0, str(TRACKING_PATH))
    fake_aiokafka = types.ModuleType('aiokafka')
    fake_aiokafka.AIOKafkaConsumer = object
    fake_aiokafka.AIOKafkaProducer = object
    sys.modules['aiokafka'] = fake_aiokafka
    tracking = importlib.import_module('app.main')
    tracker = tracking.CameraTracker()

    first = tracker.update([{'bbox': [0, 0, 60, 140], 'confidence': 0.9, 'label': 'person'}])
    second = tracker.update([{'bbox': [500, 300, 60, 140], 'confidence': 0.92, 'label': 'person'}])

    assert len(second) == 1
    assert second[0].track_id != first[0].track_id


def test_staff_detection_uses_label_and_metadata_flag():
    sys.modules.pop('app.main', None)
    sys.modules.pop('app', None)
    reset_prometheus_registry()
    sys.path.insert(0, str(EVENT_PROCESSOR_PATH))
    fake_aiokafka = types.ModuleType('aiokafka')
    fake_aiokafka.AIOKafkaConsumer = object
    sys.modules['aiokafka'] = fake_aiokafka
    processor = importlib.import_module('app.main')

    assert processor._is_staff('employee', {}) is True
    assert processor._is_staff('person', {'is_staff': True}) is True
    assert processor._is_staff('person', {}) is False
