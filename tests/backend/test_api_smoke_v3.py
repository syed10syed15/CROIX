import sys
sys.path.insert(0,'apps/api')
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_mode_endpoints_execute_distinct_engine_paths():
    expected={'curious':'curious','exam':'exam','rescue':'rescue'}
    phases={}
    for mode in expected:
        r=client.post('/api/v1/chat',json={'message':'I do not understand chain rule','mode':mode,'target_concept':'chain-rule'})
        assert r.status_code==200; body=r.json(); assert body['engine']==mode; phases[mode]=body['phase']
    assert len(set(phases.values()))==3

def test_multimodal_endpoint_can_be_smoked_offline_with_mock_provider():
    r=client.post('/api/v1/chat/multimodal',data={'message':'help me interpret this','mode':'rescue'},files={'file':('tiny.png',b'\x89PNG\r\n\x1a\n' + b'\x00' * 16,'image/png')})
    assert r.status_code==200; assert r.json()['multimodal']['provider']=='mock'
