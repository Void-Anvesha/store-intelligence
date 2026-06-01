import sys
import types
from pathlib import Path

SERVICE_PATH = Path(__file__).resolve().parents[1] / 'services' / 'tracking'
sys.modules.pop('app.main', None)
sys.modules.pop('app', None)
fake_aiokafka = types.ModuleType('aiokafka')
fake_aiokafka.AIOKafkaConsumer = object
fake_aiokafka.AIOKafkaProducer = object
sys.modules['aiokafka'] = fake_aiokafka
sys.path.insert(0, str(SERVICE_PATH))

from app.main import CameraTracker, iou


def test_iou_matches_overlapping_boxes():
    score = iou([0, 0, 100, 100], [50, 50, 100, 100])

    assert round(score, 2) == 0.14


def test_camera_tracker_reuses_track_for_same_person_motion():
    tracker = CameraTracker()

    first = tracker.update([{'bbox': [0, 0, 80, 160], 'confidence': 0.91, 'label': 'person'}])
    second = tracker.update([{'bbox': [8, 6, 80, 160], 'confidence': 0.88, 'label': 'person'}])

    assert len(first) == 1
    assert len(second) == 1
    assert first[0].track_id == second[0].track_id
