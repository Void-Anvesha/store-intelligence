import sys
from pathlib import Path

from fastapi.testclient import TestClient

API_PATH = Path(__file__).resolve().parents[1] / 'services' / 'api_gateway'
sys.modules.pop('app.main', None)
sys.modules.pop('app', None)
sys.path.insert(0, str(API_PATH))

from app.main import app


def test_root_documents_reviewer_endpoints():
    client = TestClient(app)
    response = client.get('/')

    assert response.status_code == 200
    payload = response.json()
    assert payload['metrics_endpoint'] == '/api/v1/metrics'
    assert payload['funnel_endpoint'] == '/api/v1/funnel'


def test_healthz_is_available_without_auth():
    client = TestClient(app)
    response = client.get('/healthz')

    assert response.status_code == 200
    assert response.json() == {'status': 'healthy'}
