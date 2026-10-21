import asyncio, importlib.util, json, os, subprocess, sys
from pathlib import Path
from dataclasses import asdict
import httpx
import pytest
from app.ai.model_router import ModelRouter, ModelTask
from app.ai.providers.base import Generation
from app.ai.providers.gemini import GeminiProvider
from app.ai.providers.retry import retryable,retry_delay
from app.config import settings
from app.models import Evidence,GeneratedProbe,Conversation,Message,User,DiagnosticAttempt,LearningDecision
from app.learner.evidence_engine import apply_evidence,learner_states
from app.diagnostics.generation import obtain_probe,parameter_candidate,validate_candidate
from app.planning.content import generate_content
from app.modes.base import TurnPlan


def test_reasoning_and_structured_roles_and_multimodal_timeout(monkeypatch):
    monkeypatch.setattr(settings,'llm_provider','router');monkeypatch.setattr(settings,'groq_api_key','test-only');monkeypatch.setattr(settings,'gemini_api_key','test-only')
    router=ModelRouter()
    assert router.route(ModelTask.PEDAGOGICAL_PLANNING)[0].model==settings.groq_reasoning_model
    assert router.route(ModelTask.PEDAGOGICAL_CONTENT)[0].model==settings.groq_reasoning_model
    assert router.route(ModelTask.EVIDENCE_EXTRACTION)[0].model==settings.groq_structured_model
    assert router.route(ModelTask.MULTIMODAL)[0].model=='gemini-3.8-flash'
    assert settings.gemini_timeout_seconds==60 and settings.model_call_timeout_seconds>=60


def test_gemini_thought_parts_never_become_student_text():
    data={'candidates':[{'content':{'parts':[{'text':'private scratch','thought':True},{'text':'Visible explanation'}]}}]}
    assert GeminiProvider._extract_text(data)=='Visible explanation'




def test_gemini_3_config_avoids_thought_only_truncation(monkeypatch):
    monkeypatch.setattr(settings, 'gemini_thinking_level', 'low')
    config = GeminiProvider._generation_config('gemini-3.8-flash', max_output_tokens=2048)
    assert config['maxOutputTokens'] == 2048
    assert config['thinkingConfig']['thinkingLevel'] == 'low'


def test_gemini_safe_failure_reports_status_without_request_secrets():
    request = httpx.Request('POST', 'https://example.invalid')
    response = httpx.Response(429, request=request, json={'error': {'status': 'RESOURCE_EXHAUSTED', 'message': 'quota'}})
    exc = httpx.HTTPStatusError('synthetic', request=request, response=response)
    assert GeminiProvider._safe_failure(exc) == 'HTTP 429 (RESOURCE_EXHAUSTED)'


def test_verifier_deadline_keeps_windows_startup_allowance_bounded():
    from app.math.verifier import _worker_timeout
    assert _worker_timeout(None, 'nt') == 10.0
    assert _worker_timeout(None, 'posix') == 5.0
    assert _worker_timeout(.25, 'nt') == .25
    assert _worker_timeout(99, 'nt') == 10.0

def test_retry_classification_and_bounded_retry_after():
    for status,expected in [(429,True),(503,True),(401,False),(400,False)]:
        response=httpx.Response(status,request=httpx.Request('POST','https://example.invalid'),headers={'retry-after':'999'})
        error=httpx.HTTPStatusError('synthetic',request=response.request,response=response)
        assert retryable(error)==expected and retry_delay(error,0)==5


def test_llm_generated_probe_fallback_is_verified_and_persisted(dbuser,monkeypatch):
    import app.diagnostics.generation as module
    db,u=dbuser;conv=Conversation(user_id=u.id,mode='curious',target_concept='multiplication');db.add(conv);db.flush()
    monkeypatch.setattr(settings,'llm_provider','router')
    monkeypatch.setattr(module,'parameter_candidate',lambda *a:None)
    candidate=parameter_candidate('multiplication',7)
    async def fake(*a,**k):return candidate.model_dump(),Generation('json','groq','structured-test'),None
    monkeypatch.setattr(module.model_router,'generate_structured',fake)
    spec,meta=asyncio.run(obtain_probe(db,u.id,conv.id,'multiplication',force_dynamic=True))
    assert spec.generation_id and meta['source']=='llm_proposal'
    assert json.loads(db.query(GeneratedProbe).one().verification_json)['verified']
    async def bad(*a,**k):return {**candidate.model_dump(),'expected_answer':'999'},Generation('json','groq','bad'),None
    monkeypatch.setattr(module.model_router,'generate_structured',bad)
    other,meta=asyncio.run(obtain_probe(db,u.id,conv.id,'multiplication',force_dynamic=True))
    assert other is None and db.query(GeneratedProbe).count()==1


def test_generated_prose_recovery_blocks_wrong_math(monkeypatch):
    import app.planning.content as content
    async def fake(*a,**k):return {'explanation':'2+2=5','worked_steps':[],'question':'Why?'},Generation('wrong','groq','test'),None
    monkeypatch.setattr(content.model_router,'generate_structured',fake)
    text,g,verification=asyncio.run(generate_content(TurnPlan('curious','teach',system_prompt='s',user_prompt='u'),'synthetic'))
    assert '2+2=5' not in text and verification['rejected']


def test_cross_learner_provenance_cannot_create_evidence(dbuser):
    db,u=dbuser;other=User(email='other@example.com',password_hash='test');db.add(other);db.flush()
    conv=Conversation(user_id=other.id);db.add(conv);db.flush()
    msg=Message(conversation_id=conv.id,user_id=other.id,role='user',content='5');db.add(msg);db.flush()
    attempt=DiagnosticAttempt(user_id=other.id,conversation_id=conv.id,concept_slug='addition',question_key='test',fingerprint='test',prompt='2+3',engine='curious');db.add(attempt);db.flush()
    with pytest.raises(ValueError):apply_evidence(db,u.id,'addition','positive',1,1,'server_verifier',conv.id,msg.id,verified=True,details={'attempt_id':attempt.id,'quote':'5'})
    assert not db.query(Evidence).count()


def test_multimodal_confirmation_has_owned_provenance_and_no_early_score(api_client):
    import base64
    c=api_client;image=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
    upload=c.post('/api/v1/chat/multimodal',files={'file':('small.png',image,'image/png')})
    assert upload.status_code==200 and upload.json()['requires_confirmation']
    draft_id=upload.json()['transcription_id']
    result=c.post('/api/v1/chat',json={'message':'I want to learn distribution','target_concept':'distributive-property','confirmed_transcription_id':draft_id,'mode':'curious'})
    assert result.status_code==200
    assert c.post('/api/v1/chat',json={'message':'Another','confirmed_transcription_id':draft_id,'mode':'curious'}).status_code==409
    assert c.post('/api/v1/chat',json={'message':'Another','confirmed_transcription_id':9999999,'mode':'curious'}).status_code==404


def test_live_smoke_requires_explicit_opt_in_and_does_not_claim_missing_keys_pass(tmp_path):
    root=Path(__file__).resolve().parents[2]
    env={**os.environ,'LLM_PROVIDER':'router','GROQ_API_KEY':'','GEMINI_API_KEY':'','OPENAI_API_KEY':''}
    out=tmp_path/'smoke.json'
    result=subprocess.run([sys.executable,str(root/'scripts/live_provider_smoke.py'),'--run-live','--output',str(out)],env=env,cwd=root,capture_output=True,text=True,timeout=10)
    report=json.loads(out.read_text());assert result.returncode==2 and not report['all_passed']
    assert len(report['checks'])==5 and all(x['status']=='not_run_missing_key' for x in report['checks'])


def test_v32_unversioned_database_upgrade_preserves_evidence(tmp_path):
    import sqlite3
    root=Path(__file__).resolve().parents[2];path=tmp_path/'v32.db'
    env={**os.environ,'DATABASE_URL':'sqlite:///'+str(path)}
    result=subprocess.run([sys.executable,'-m','alembic','upgrade','b32evidence01'],env=env,cwd=root/'apps/api',capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    with sqlite3.connect(path) as c:
        c.execute('DROP TABLE alembic_version')
        c.execute("INSERT INTO users(id,email,password_hash,is_verified,is_admin,training_opt_in) VALUES(1,'prior@example.com','x',1,0,0)")
        c.execute("INSERT INTO evidence(user_id,concept_slug,signal,strength,confidence,source,accepted,details) VALUES(1,'addition','positive',1,1,'server_verifier',1,'{\"weight\":1,\"evidence_kind\":\"procedural\"}')")
    result=subprocess.run([sys.executable,str(root/'scripts/migrate_sqlite.py'),'--db',str(path),'--from-unversioned-v32'],env=env,cwd=root,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    with sqlite3.connect(path) as c:
        assert c.execute('select accepted from evidence').fetchone()==(1,)
        assert c.execute('select version_num from alembic_version').fetchone()==('f44release01',)
        assert not c.execute('pragma foreign_key_check').fetchall()
    assert list(tmp_path.glob('v32.db.backup-*'))
