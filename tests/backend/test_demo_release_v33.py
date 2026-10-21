import pytest

from app.ai.json_response import parse_structured_json
from app.config import settings


def test_demo_login_issues_authenticated_session(api_client, monkeypatch):
    monkeypatch.setattr(settings, 'allow_demo_user', True)
    monkeypatch.setattr(settings, 'app_env', 'test')
    response = api_client.post('/api/v1/auth/demo-login')
    assert response.status_code == 200
    body = response.json()
    assert body['demo'] is True
    assert body['user']['email'] == 'demo@xeno.local'
    assert body['access_token']
    token = body['access_token']
    me = api_client.get('/api/v1/auth/me', headers={'Authorization': f'Bearer {token}'})
    assert me.status_code == 200
    assert me.json()['email'] == 'demo@xeno.local'


def test_demo_login_is_unavailable_in_production(api_client, monkeypatch):
    monkeypatch.setattr(settings, 'allow_demo_user', True)
    monkeypatch.setattr(settings, 'app_env', 'production')
    response = api_client.post('/api/v1/auth/demo-login')
    assert response.status_code == 404


@pytest.mark.parametrize('payload', [
    '{"ok": true}',
    '\ufeff{"ok": true}',
    '```json\n{"ok": true}\n```',
    'Result:\n{"ok": true}',
])
def test_structured_json_parser_recovers_cosmetic_wrappers(payload):
    assert parse_structured_json(payload, source='fixture') == {'ok': True}


def test_structured_json_parser_rejects_non_json():
    with pytest.raises(RuntimeError, match='invalid structured data'):
        parse_structured_json('not structured data', source='fixture')
