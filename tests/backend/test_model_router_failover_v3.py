import asyncio,sys,time
sys.path.insert(0,'apps/api')
from app.ai.model_router import ModelRouter, ModelTask, RouteDecision
from app.ai.providers.base import Generation

class FailProvider:
    async def generate_text(self,**kwargs): raise RuntimeError('primary down')
    async def generate_structured(self,**kwargs): raise RuntimeError('primary down')
    async def stream_text(self,**kwargs):
        if False: yield ''
        raise RuntimeError('primary down')

class OkProvider:
    async def generate_text(self,**kwargs): return Generation('fallback ok','gemini','fallback',1,1)
    async def generate_structured(self,**kwargs): return ({'value':'ok'},Generation('{"value":"ok"}','gemini','fallback',1,1))
    async def stream_text(self,**kwargs): yield 'fallback '; yield 'ok'

class PartialThenFail:
    async def stream_text(self,**kwargs):
        yield 'partial'
        raise RuntimeError('stream broke')


def configured_router(primary, fallback):
    r=ModelRouter(); providers={'groq':primary,'gemini':fallback}
    r._providers=lambda:providers
    r.route=lambda task:[RouteDecision(task,'groq','primary','test'),RouteDecision(task,'gemini','fallback','test')]
    r._provider=lambda name:providers[name]
    return r


def test_text_and_structured_fail_over_before_output():
    async def run():
        r=configured_router(FailProvider(),OkProvider())
        g,d=await r.generate_text(ModelTask.INSTRUCTION,system_prompt='s',user_prompt='u')
        assert g.text=='fallback ok' and d.provider=='gemini'
        data,g,d=await r.generate_structured(ModelTask.EVIDENCE_EXTRACTION,system_prompt='s',user_prompt='u',schema={'type':'object'},schema_name='x')
        assert data['value']=='ok' and d.provider=='gemini'
    asyncio.run(run())


def test_stream_fails_over_only_before_bytes_are_emitted():
    async def pre_emit():
        r=configured_router(FailProvider(),OkProvider())
        chunks=[]
        async for x in r.stream_text(ModelTask.INSTRUCTION,system_prompt='s',user_prompt='u'): chunks.append(x)
        assert ''.join(chunks)=='fallback ok'
    asyncio.run(pre_emit())
    async def post_emit():
        r=configured_router(PartialThenFail(),OkProvider()); chunks=[]
        try:
            async for x in r.stream_text(ModelTask.INSTRUCTION,system_prompt='s',user_prompt='u'): chunks.append(x)
        except RuntimeError:
            pass
        else: raise AssertionError('must not splice fallback after partial output')
        assert chunks==['partial']
    asyncio.run(post_emit())


def test_fallback_path_has_bounded_local_overhead():
    start=time.perf_counter()
    asyncio.run(configured_router(FailProvider(),OkProvider()).generate_text(ModelTask.INSTRUCTION,system_prompt='s',user_prompt='u'))
    assert time.perf_counter()-start < 1.0
