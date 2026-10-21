import asyncio,sys
sys.path.insert(0,'apps/api')
from app.ai.providers.groq import GroqProvider
from app.config import settings


def test_groq_structured_payload_uses_strict_json_schema():
    old=settings.groq_api_key
    try:
        settings.groq_api_key='test'
        p=GroqProvider(); captured={}
        async def fake(path,payload):
            captured.update(payload)
            return {'choices':[{'message':{'content':'{"ok":true}'}}],'usage':{'prompt_tokens':3,'completion_tokens':2}}
        p._post=fake
        data,g=asyncio.run(p.generate_structured(system_prompt='s',user_prompt='u',schema={'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok'],'additionalProperties':False},schema_name='contract',model='qwen/qwen3.8-27b'))
        rf=captured['response_format']
        assert rf['type']=='json_schema' and rf['json_schema']['strict'] is True
        assert captured['model']=='qwen/qwen3.8-27b' and data=={'ok':True}
    finally: settings.groq_api_key=old


def test_groq_reasoning_payload_uses_reasoning_model_without_schema():
    old=settings.groq_api_key
    try:
        settings.groq_api_key='test'; p=GroqProvider(); captured={}
        async def fake(path,payload):
            captured.update(payload); return {'choices':[{'message':{'content':'ok'}}]}
        p._post=fake
        g=asyncio.run(p.generate_text(system_prompt='s',user_prompt='u',model='openai/gpt-oss-120b'))
        assert captured['model']=='openai/gpt-oss-120b'; assert 'response_format' not in captured; assert g.text=='ok'
    finally: settings.groq_api_key=old
