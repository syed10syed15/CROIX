import asyncio
import uuid
import threading
import pytest
from concurrent.futures import ThreadPoolExecutor
from app.config import settings
from app.database import SessionLocal
from app.models import LearnerPreference, TopicLearningState, User, Message
from app.ai.providers.base import Generation
from app.ai.provider_mesh import provider_mesh
from app.services.adaptive_learning import get_preferences, get_topic_state


@pytest.mark.parametrize('mode', ['prefer', 'only'])
def test_invalid_local_structured_output_follows_offline_policy(monkeypatch, mode):
    from types import SimpleNamespace
    from app.ai.model_router import ModelRouter, ModelTask, RouteDecision
    monkeypatch.setattr(settings,'croix_offline_mode','auto')
    monkeypatch.setattr(settings,'llm_provider','router')
    router=ModelRouter()
    async def local(*args): return Generation('not JSON','ollama','test')
    monkeypatch.setattr(router,'_local_generation',local)
    cloud_calls=[]
    async def cloud(**kwargs):
        cloud_calls.append(1)
        return {'answer':7}, Generation('{"answer":7}','groq','test')
    monkeypatch.setattr(router,'route',lambda task:[RouteDecision(task,'groq','test','fallback')])
    monkeypatch.setattr(router,'_provider',lambda provider:SimpleNamespace(generate_structured=cloud))
    args=dict(system_prompt='s',user_prompt='u',schema={'type':'object','properties':{'answer':{'type':'integer'}},'required':['answer']},schema_name='test',offline_mode=mode)
    if mode=='only':
        with pytest.raises(RuntimeError,match='no cloud route'):
            asyncio.run(router.generate_structured(ModelTask.EVIDENCE_EXTRACTION,**args))
        assert not cloud_calls
    else:
        data,generation,_=asyncio.run(router.generate_structured(ModelTask.EVIDENCE_EXTRACTION,**args))
        assert data['answer']==7 and cloud_calls==[1]
        assert generation.route_trace[0]['status']=='failed'


def test_read_defaults_do_not_write(dbuser):
    db, user = dbuser
    db.commit()
    prefs = get_preferences(db, user.id)
    state = get_topic_state(db, user.id, 'fourier')
    assert prefs.examples_first and prefs.explanation_depth == 'adaptive'
    assert state.confidence == .2 and state.successful_attempts == 0
    assert not db.new and not db.dirty
    assert db.query(LearnerPreference).count() == db.query(TopicLearningState).count() == 0


def test_slow_local_turn_allows_preferences_and_chat_reads_and_writes(api_client, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    monkeypatch.setattr(settings, 'xeno_demo_direct_llm', True)
    monkeypatch.setattr(settings, 'universal_learning_enabled', False)
    async def slow(**kwargs):
        assert not kwargs['db'].in_transaction()
        entered.set()
        assert await asyncio.to_thread(release.wait, 8)
        return Generation('Local answer', 'ollama', 'qwen2.5:7b')
    monkeypatch.setattr(provider_mesh, 'generate_text', slow)
    payload = {'message':'Explain Fourier transforms', 'mode':'curious', 'offline_mode':'only', 'request_id':str(uuid.uuid4())}
    with ThreadPoolExecutor() as executor:
        future = executor.submit(api_client.post, '/api/v1/chat/stream', json=payload)
        try:
            assert entered.wait(5)
            for path in ['/api/v1/preferences', '/api/v1/conversations', '/api/v1/topic-states/fourier']:
                assert api_client.get(path).status_code == 200
            assert api_client.patch('/api/v1/preferences', json={'examples_first':False}).status_code == 200
            assert api_client.post('/api/v1/conversations', json={'mode':'exam'}).status_code == 200
        finally:
            release.set()
        result = future.result(10)
    assert result.status_code == 200, result.text
    replay = api_client.post('/api/v1/chat', json=payload)
    assert replay.status_code == 200
    with SessionLocal() as db:
        assert db.query(Message).filter_by(content='Explain Fourier transforms', role='user', conversation_id=replay.json()['conversation_id']).count() == 1


def test_failed_direct_turn_retry_reuses_message(api_client, monkeypatch):
    monkeypatch.setattr(settings,'xeno_demo_direct_llm',True)
    monkeypatch.setattr(settings,'universal_learning_enabled',False)
    text = 'retry '+uuid.uuid4().hex
    payload={'message':text,'mode':'curious','request_id':str(uuid.uuid4()), 'offline_mode':'only'}
    async def failed(**kwargs): raise RuntimeError('local model timeout')
    monkeypatch.setattr(provider_mesh,'generate_text',failed)
    assert api_client.post('/api/v1/chat',json=payload).status_code == 503
    async def ok(**kwargs): return Generation('Recovered', 'ollama', 'test')
    monkeypatch.setattr(provider_mesh,'generate_text',ok)
    response=api_client.post('/api/v1/chat',json=payload)
    assert response.status_code == 200,response.text
    with SessionLocal() as db:
        assert db.query(Message).filter_by(content=text).count()==1


def test_offline_only_structured_never_calls_cloud(monkeypatch):
    from app.ai.model_router import ModelRouter,ModelTask
    monkeypatch.setattr(settings,'llm_provider','router')
    monkeypatch.setattr(settings,'groq_api_key','synthetic')
    monkeypatch.setattr(settings,'croix_offline_mode','only')
    async def local(**kwargs): return Generation('{"answer":7}', 'ollama', 'test')
    monkeypatch.setattr(provider_mesh,'_try_local_text',local)
    router=ModelRouter()
    def forbidden(*args): raise AssertionError('cloud route used')
    monkeypatch.setattr(router,'route',forbidden)
    data,_,_=asyncio.run(router.generate_structured(ModelTask.EVIDENCE_EXTRACTION,system_prompt='s',user_prompt='u',schema={'type':'object','properties':{'answer':{'type':'integer'}},'required':['answer']},schema_name='test',offline_mode='auto'))
    assert data['answer']==7


def test_sources_and_conversation_metadata(api_client):
    title='Release note '+uuid.uuid4().hex
    response=api_client.post('/api/v1/library/notes',json={'title':title,'text':'Fourier transform represents a signal as frequency components.'})
    assert response.status_code==200,response.text
    source_id=response.json()['id']
    detail=api_client.get(f'/api/v1/library/{source_id}/detail').json()
    assert detail['chunks'] and not detail['linked_topics']
    assert api_client.get(f'/api/v1/library/{source_id}/download').content.startswith(b'Fourier')
    assert api_client.post(f'/api/v1/library/{source_id}/reindex').status_code==200
    conv=api_client.post('/api/v1/conversations',json={'mode':'curious'}).json()
    assert api_client.patch(f"/api/v1/conversations/{conv['id']}",json={'title':'Renamed','archived':True,'pinned':True}).status_code==200
    row=next(r for r in api_client.get('/api/v1/conversations').json() if r['id']==conv['id'])
    assert row['title']=='Renamed' and row['archived'] and row['pinned']


def test_import_chat_is_idempotent_and_never_overwrites_or_scores(api_client):
    from app.models import Evidence
    from app.database import SessionLocal
    import uuid
    with SessionLocal() as db: before=db.query(Evidence).count()
    payload={'device_key':str(uuid.uuid4()),'title':'Offline imported','mode':'curious','messages':[{'role':'user','text':'I understand it now'},{'role':'assistant','text':'This is an unverified local answer.'}]}
    first=api_client.post('/api/v1/conversations/import',json=payload);assert first.status_code==200,first.text
    repeat=api_client.post('/api/v1/conversations/import',json=payload);assert repeat.json()['id']==first.json()['id']
    changed=api_client.post('/api/v1/conversations/import',json={**payload,'title':'Edited copy'});assert changed.status_code==409
    restored=api_client.get('/api/v1/conversations/'+str(first.json()['id']));assert len(restored.json()['messages'])==2
    with SessionLocal() as db:assert db.query(Evidence).count()==before


def test_only_blocks_online_source_requests_before_http(api_client,monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings,'croix_offline_mode','only')
    for path in ['/api/v1/library/url','/api/v1/connected-apps/google/start','/api/v1/open-books/search?q=math']:
        result=api_client.post(path,json={'url':'https://gutenberg.org/book.txt'}) if '/library/url' in path else api_client.get(path)
        assert result.status_code==409,result.text


def test_native_ollama_http_contract_only_uses_loopback(dbuser,monkeypatch):
    import httpx
    import app.ai.provider_mesh as mesh_module
    db,user=dbuser
    monkeypatch.setattr(settings,'llm_provider','router')
    monkeypatch.setattr(settings,'ollama_enabled',True)
    monkeypatch.setattr(settings,'ollama_base_url','http://127.0.0.1:11434')
    monkeypatch.setattr(settings,'ollama_chat_model','qwen2.5:7b')
    monkeypatch.setattr(settings,'croix_offline_mode','only')
    monkeypatch.setattr(settings,'groq_api_key','synthetic-test-key')
    visited=[]
    def handler(request):
        visited.append(str(request.url))
        assert request.url.host=='127.0.0.1'
        assert request.url.path=='/api/chat'
        import json
        body=json.loads(request.content);assert body['model']=='qwen2.5:7b' and body['stream'] is False
        return httpx.Response(200,json={'message':{'content':'Local loopback answer'}})
    original=httpx.AsyncClient
    monkeypatch.setattr(mesh_module.httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(handler),**kwargs))
    async def no_cloud_probe():raise AssertionError('Offline Only made an internet probe')
    monkeypatch.setattr(mesh_module,'_internet_reachable',no_cloud_probe)
    result=asyncio.run(provider_mesh.generate_text(db=db,user_id=user.id,system_prompt='tutor',user_prompt='Explain a concept',offline_mode='auto'))
    assert result.provider=='ollama' and result.text=='Local loopback answer'
    assert visited==['http://127.0.0.1:11434/api/chat']


def test_oauth_start_uses_single_use_pkce_and_browser_binding(api_client,monkeypatch):
    from urllib.parse import urlparse,parse_qs
    from app.models import OAuthAttempt
    monkeypatch.setattr(settings,'google_client_id','synthetic-client')
    monkeypatch.setattr(settings,'google_client_secret','synthetic-secret')
    monkeypatch.setattr(settings,'croix_offline_mode','auto')
    result=api_client.get('/api/v1/connected-apps/google/start');assert result.status_code==200,result.text
    query=parse_qs(urlparse(result.json()['auth_url']).query)
    assert query['code_challenge_method']==['S256'] and len(query['code_challenge'][0])==43
    assert 'httponly' in result.headers['set-cookie'].lower()
    import hashlib
    with SessionLocal() as db:assert db.get(OAuthAttempt,hashlib.sha256(query['state'][0].encode()).hexdigest())
    # A state without the browser cookie must be rejected before any token request.
    api_client.cookies.clear()
    callback=api_client.get('/api/v1/connected-apps/google/callback',params={'code':'synthetic','state':query['state'][0]})
    assert callback.status_code==400,callback.text


def test_planner_generation_retry_resumes_saved_plan(api_client,monkeypatch):
    import app.main as main
    from app.models import Conversation,LearningEvent
    from app.ai.pipelines.learning import PreparedTurn
    from app.modes.base import TurnPlan
    from app.routing.mode_router import RoutingOutcome
    from fastapi import HTTPException
    monkeypatch.setattr(settings,'llm_provider','router')
    monkeypatch.setattr(settings,'xeno_demo_direct_llm',False)
    calls=[]
    async def prepare(db,user_id,payload):
        calls.append('prepare')
        c=Conversation(user_id=user_id,mode='curious',phase='practice');db.add(c);db.flush()
        m=Message(user_id=user_id,conversation_id=c.id,role='user',content=payload.message);db.add(m);db.flush()
        return PreparedTurn(c,m,TurnPlan(engine='curious',phase='practice',static_reply='saved'),RoutingOutcome('curious',None,None),{})
    attempts=[]
    async def generate(db,user_id,plan):
        attempts.append(1)
        if len(attempts)==1:raise HTTPException(503,'simulated generation failure')
        return 'Recovered from prepared plan',None
    monkeypatch.setattr(main,'prepare_turn',prepare);monkeypatch.setattr(main,'generate_plan_text',generate)
    payload={'message':'recover planner '+uuid.uuid4().hex,'request_id':str(uuid.uuid4()),'mode':'curious'}
    assert api_client.post('/api/v1/chat',json=payload).status_code==503
    result=api_client.post('/api/v1/chat',json=payload);assert result.status_code==200,result.text
    assert calls==['prepare']
    with SessionLocal() as db:assert db.query(Message).filter_by(content=payload['message']).count()==1


def test_source_original_and_artifact_ownership(api_client,monkeypatch,tmp_path):
    from app.main import _artifact_url
    from app.models import LearningEvent
    a=api_client.post('/api/v1/auth/register',json={'email':'owner-'+uuid.uuid4().hex+'@example.org','password':'Long!Password374'}).json()
    b=api_client.post('/api/v1/auth/register',json={'email':'other-'+uuid.uuid4().hex+'@example.org','password':'Long!Password375'}).json()
    headers={'Authorization':'Bearer '+a['access_token']};other={'Authorization':'Bearer '+b['access_token']}
    source=api_client.post('/api/v1/library/notes',headers=headers,json={'title':'Private source','text':'Only the owning learner may read this original.'}).json()
    assert api_client.get(f"/api/v1/library/{source['id']}/download",headers=other).status_code==404
    monkeypatch.setattr(settings,'generated_artifact_dir',str(tmp_path))
    async def generation(**kwargs):return Generation('{"title":"A lesson","sections":[{"heading":"Start","body":"A concrete example."}]}','ollama','test')
    monkeypatch.setattr(provider_mesh,'generate_text',generation)
    conv=api_client.post('/api/v1/conversations',headers=headers,json={'mode':'curious'}).json()
    result=api_client.post('/api/v1/create/pdf',headers=headers,json={'prompt':'Create a lesson','conversation_id':conv['id'],'offline_mode':'only'});assert result.status_code==200,result.text
    artifact=result.json();assert api_client.get('/generated/'+artifact['filename']).status_code==422
    assert api_client.get(artifact['url']).content.startswith(b'%PDF')
    assert api_client.get('/api/v1/artifacts/'+artifact['filename'],headers=other).status_code==404
    restored=api_client.get('/api/v1/conversations/'+str(conv['id']),headers=headers).json();assert restored['messages'][-1]['artifact']['filename']==artifact['filename']
