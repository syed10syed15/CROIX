import asyncio,json,uuid
from datetime import datetime,timezone,timedelta
import pytest
from fastapi import HTTPException
from app.config import Settings,settings
from app.models import User,Message,Evidence,TrainingExample
from app.security import create_access_token,decode_user_id
from app.ai.model_router import ModelTask,RouteDecision,ModelRouter
from app.ai.providers.base import Generation

def test_production_requires_real_configuration():
 with pytest.raises(ValueError):Settings(_env_file=None,app_env='production')
 s=Settings(_env_file=None,app_env='production',jwt_secret='a'*40,allow_demo_user=False,cookie_secure=True,cors_origins='https://xeno.example',public_web_url='https://xeno.example',redis_url='redis://redis:6379',email_provider='resend',resend_api_key='configured',llm_provider='router')
 assert s.auto_create_schema is False

def test_invalid_bearer_never_falls_back_to_demo(api_client):
 assert api_client.get('/api/v1/progress',headers={'Authorization':'Bearer nonsense'}).status_code==401

def test_tampered_and_expired_token_rejected(monkeypatch):
 t=create_access_token(1);assert decode_user_id(t)==1
 with pytest.raises(HTTPException):decode_user_id(t[:-5]+'AAAAA')
 monkeypatch.setattr(settings,'access_token_minutes',-1)
 with pytest.raises(HTTPException):decode_user_id(create_access_token(1))

def test_account_ownership_and_erasure(api_client):
 from app.database import SessionLocal
 with SessionLocal() as db:
  u=User(email=f'{uuid.uuid4()}@example.com',password_hash='unused',is_verified=True);db.add(u);db.commit();uid=u.id
 headers={'Authorization':'Bearer '+create_access_token(uid)}
 own=api_client.post('/api/v1/chat',headers=headers,json={'message':'Learn factoring','mode':'curious'}).json();cid=own['conversation_id'];did=own['engine_metadata']['decision_id']
 assert api_client.get(f'/api/v1/conversations/{cid}').status_code==404
 assert api_client.post('/api/v1/chat',json={'message':'read this','conversation_id':cid}).status_code==404
 assert api_client.get(f'/api/v1/learner/decisions/{did}').status_code==404
 assert api_client.delete('/api/v1/account',headers=headers).status_code==200
 with SessionLocal() as db:assert db.get(User,uid) is None;assert not db.query(Message).filter_by(user_id=uid).count()

def test_untrusted_origin_rejected(api_client):
 assert api_client.post('/api/v1/auth/refresh',headers={'Origin':'https://attacker.example'}).status_code==403

def test_fake_image_rejected_and_transcription_unscored(api_client):
 bad=api_client.post('/api/v1/chat/multimodal',files={'file':('f.png',b'fake','image/png')});assert bad.status_code==415
 before=api_client.get('/api/v1/learner/evidence').json()
 ok=api_client.post('/api/v1/chat/multimodal',files={'file':('f.png',b'\x89PNG\r\n\x1a\n','image/png')});assert ok.status_code==200
 assert ok.json()['requires_confirmation'];assert api_client.get('/api/v1/learner/evidence').json()==before

def test_shared_rate_limit_outage_fails_closed(monkeypatch):
 import redis
 import app.services.rate_limit as rate
 class Down:
  def eval(self,*a):raise redis.ConnectionError('down')
 monkeypatch.setattr(rate,'_client',Down());monkeypatch.setattr(settings,'app_env','production');monkeypatch.setattr(settings,'redis_url','redis://configured')
 with pytest.raises(HTTPException) as e:rate._allow('key',2,60)
 assert e.value.status_code==503

def test_fixed_window_limit_recovers_after_expiry(monkeypatch):
 import app.services.rate_limit as rate
 monkeypatch.setattr(rate,'_memory',{});monkeypatch.setattr(rate.time,'time',lambda:100)
 assert rate._memory_allow('x',2,10);assert rate._memory_allow('x',2,10);assert not rate._memory_allow('x',2,10)
 monkeypatch.setattr(rate.time,'time',lambda:111);assert rate._memory_allow('x',2,10)

class Candidate:
 def __init__(self,data=None,text='okay',delay=0):self.data=data;self.text=text;self.delay=delay
 async def generate_structured(self,**kw):
  await asyncio.sleep(self.delay);return self.data,Generation(json.dumps(self.data),'fixture','fixture')
 async def generate_text(self,**kw):
  await asyncio.sleep(self.delay);return Generation(self.text,'fixture','fixture')

def router(a,b):
 r=ModelRouter();providers={'a':a,'b':b};r.route=lambda task:[RouteDecision(task,n,n,'fixture') for n in providers];r._provider=providers.__getitem__;return r

def test_schema_violation_falls_back_with_auditable_trace():
 r=router(Candidate({'score':99}),Candidate({'score':.5}));data,g,d=asyncio.run(r.generate_structured(ModelTask.EVIDENCE_EXTRACTION,system_prompt='s',user_prompt='u',schema={'type':'object','properties':{'score':{'type':'number','maximum':1}},'required':['score']},schema_name='test'))
 assert data['score']==.5 and d.provider=='b';assert g.route_trace[0]['error_type']=='ValidationError'

def test_empty_generation_and_timeout_fall_back(monkeypatch):
 monkeypatch.setattr(settings,'model_call_timeout_seconds',.02)
 for a in [Candidate(text=''),Candidate(delay=.1)]:
  g,d=asyncio.run(router(a,Candidate()).generate_text(ModelTask.INSTRUCTION,system_prompt='s',user_prompt='u'));assert g.text=='okay' and d.provider=='b'

def test_local_adapter_http_contract(monkeypatch):
 import httpx
 import app.ai.providers.xeno_local as local
 captured={};original=httpx.AsyncClient
 def handle(request):
  captured.update(json.loads(request.content));return httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"hint"}'}}]})
 monkeypatch.setattr(local.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handle),**kw));monkeypatch.setattr(settings,'xeno_local_base_url','http://local-model/v1')
 data,g=asyncio.run(local.XenoLocalProvider().generate_structured(system_prompt='teach',user_prompt='help',schema={'type':'object'},schema_name='action',model='custom-adapter'))
 assert data=={'action':'hint'} and captured['model']=='custom-adapter';assert len(captured['messages'])==2

def test_local_unreviewed_model_not_routed(monkeypatch):
 import app.ai.model_registry as registry
 monkeypatch.setattr(settings,'xeno_local_require_evaluation',True)
 monkeypatch.setattr(registry,'load_model_registry',lambda:{'active_model':settings.xeno_local_model,'models':[{'name':settings.xeno_local_model,'status':'active','evaluation':{'gates_passed':True,'human_reviewed':False}}]})
 assert not registry.local_model_eligible()

def test_refresh_rotation_replay_revokes_entire_family(api_client):
 from app.main import issue_refresh
 from app.database import SessionLocal
 from app.models import RefreshToken
 from app.security import token_hash
 with SessionLocal() as db:
  user=User(email=f'{uuid.uuid4()}@example.com',password_hash='fixture',is_verified=True);db.add(user);db.commit();old=issue_refresh(db,user.id);uid=user.id
 first=api_client.post('/api/v1/auth/refresh',headers={'Cookie':f'xeno_refresh={old}'});assert first.status_code==200
 new=first.cookies.get('xeno_refresh');assert new and new!=old
 replay=api_client.post('/api/v1/auth/refresh',headers={'Cookie':f'xeno_refresh={old}'});assert replay.status_code==401
 assert api_client.post('/api/v1/auth/refresh',headers={'Cookie':f'xeno_refresh={new}'}).status_code==401
 with SessionLocal() as db:assert all(t.revoked_at for t in db.query(RefreshToken).filter_by(user_id=uid))
 api_client.cookies.clear()
