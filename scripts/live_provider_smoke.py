#!/usr/bin/env python3
"""Explicit live connectivity/correctness smoke. Never run from ordinary unit tests."""
import argparse
import asyncio
import base64
import json
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/api'))
from app.ai.providers.groq import GroqProvider
from app.ai.providers.gemini import GeminiProvider
from app.ai.model_router import ModelRouter,ModelTask
from app.config import settings
from app.math.verifier import verify_math

SCHEMA={'type':'object','additionalProperties':False,'properties':{'answer':{'type':'integer'}},'required':['answer']}
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAKAAAABQCAIAAAARP+ljAAAB0UlEQVR42u3br6rCUBzA8eN2i6DoC9gPWgQFMeh5AovBZlUGCos+jSZNRjGYDAbfQAWrhsFAtFj03CCI3J37j8uRi3y/yR33W9iHbSIsprUW9Lo5nAKACWACmAAmgAlgAhhgApgAJoAJYAKYAAaYACaACWACmAAmgAlggAlgApheFLjf71cqlXw+P5vN7I0IIabTaTweh9OQtlYQBNVq9XK5rFYrKaWlEa318Xgsl8vJZFJTJItXcBiGnU7HcZxMJhOGYXSHdDr92xFjvV7P933H4XFj6M3eoaWUUkohxHg8rtVqfxnZbDbtdvu+OZ/P758Xi8V+v280Gq1WC86n3qJvbbfbXC4XBMHjoud5SinXdZVSnuf9ZMTY+XwulUq73U5rnUqluCFHswt8Op0KhcJyuTR+ayQxjqzXa/XQfX04HGaz2dui67rNZhPR5wFfr9d6vT4ajT7bIQr87cgXcQUbi9l7w38wGHS73WKxKIRIJBKTycTGyONPtsPhwDP3QxaBiX+yCGACmAAGmAAmgAlgApgAJoAJYIAJYAKYACaACWACGGACmAAmgAlgApgABpgAJoAJYAKYACaACWCACWACmAAmgAlgAhhgApgApv/UO1P4chP3ICtQAAAAAElFTkSuQmCC')

async def check(name, fn):
    start=time.perf_counter()
    try:
        result=await asyncio.wait_for(fn(),timeout=settings.model_route_timeout_seconds)
        return {'check':name,'status':'passed','ok':True,'latency_ms':round((time.perf_counter()-start)*1000,1),'result':result}
    except Exception as exc:
        # Provider adapters intentionally sanitize failures. Expose that sanitized
        # category here so operators can distinguish quota/auth/timeout problems
        # without ever printing API keys or request headers.
        return {'check':name,'status':'failed','ok':False,'error_type':type(exc).__name__,
            'error':str(exc)[:240],
            'latency_ms':round((time.perf_counter()-start)*1000,1)}

async def run_checks():
    rows=[]
    if settings.groq_api_key:
        groq=GroqProvider()
        async def reasoning():
            g=await groq.generate_text(system_prompt='Return only the final integer.',user_prompt='What is 19*7?',model=settings.groq_reasoning_model)
            assert verify_math(g.text.strip().rstrip('.'),'133',kind='numeric').passed
            return {'provider':g.provider,'model':g.model,'verified_answer':True}
        async def structured():
            data,g=await groq.generate_structured(system_prompt='Return only the schema.',user_prompt='What is 2+3?',schema=SCHEMA,schema_name='xeno_live_smoke',model=settings.groq_structured_model)
            from jsonschema import validate
            validate(data,SCHEMA)
            assert data['answer']==5
            return {'provider':g.provider,'model':g.model,'schema_and_answer_valid':True}
        async def streaming():
            chunks=[]
            async for c in groq.stream_text(system_prompt='Return only the final integer.',user_prompt='What is 7*8?',model=settings.groq_reasoning_model):chunks.append(c)
            assert chunks and verify_math(''.join(chunks).strip().rstrip('.'),'56',kind='numeric').passed
            return {'provider':'groq','model':settings.groq_reasoning_model,'chunks':len(chunks),'verified_answer':True}
        for name,fn in [('groq_reasoning',reasoning),('groq_structured',structured),('groq_streaming',streaming)]: rows.append(await check(name,fn))
    else:
        rows.extend({'check':name,'status':'not_run_missing_key','ok':False} for name in ['groq_reasoning','groq_structured','groq_streaming'])
    if settings.gemini_api_key:
        gemini=GeminiProvider()
        async def multimodal():
            g=await gemini.generate_multimodal(prompt='Does this image contain readable mathematics? State uncertainty; do not invent content.',data_bytes=PNG,mime_type='image/png',model=settings.gemini_multimodal_model)
            assert g.text.strip()
            return {'provider':g.provider,'model':g.model,'nonempty_response':True,'ocr_accuracy_evaluated':False}
        rows.append(await check('gemini_multimodal',multimodal))
        async def fallback():
            class Unavailable:
                async def generate_text(self,**kwargs):raise RuntimeError('injected_primary_outage')
            router=ModelRouter()
            router._providers=lambda:{'groq':Unavailable(),'gemini':gemini}
            g,_=await router.generate_text(ModelTask.INSTRUCTION,system_prompt='Return only the final integer.',user_prompt='What is 6*9?')
            assert g.provider=='gemini' and verify_math(g.text.strip().rstrip('.'),'54',kind='numeric').passed
            assert any(r['status']=='failed' and r['provider']=='groq' for r in g.route_trace)
            return {'provider':g.provider,'model':g.model,'injected_groq_outage':True,'real_gemini_response':True,'route_trace':g.route_trace}
        rows.append(await check('cross_provider_fallback',fallback))
    else:
        rows.extend({'check':name,'status':'not_run_missing_key','ok':False} for name in ['gemini_multimodal','cross_provider_fallback'])
    return {'validation':'live_provider_smoke_not_a_model_or_learning_benchmark','checks':rows,
        'all_passed':len(rows)==5 and all(r['ok'] for r in rows),'real_learner_validation':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--run-live',action='store_true');p.add_argument('--output',default='artifacts/live-provider-smoke.json');args=p.parse_args()
    if not args.run_live:p.error('Live calls require --run-live and backend keys in the root .env or environment.')
    if settings.llm_provider=='mock':raise SystemExit('Set LLM_PROVIDER=router for the live smoke. Ordinary tests remain offline.')
    report=asyncio.run(run_checks());out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));raise SystemExit(0 if report['all_passed'] else 2)
if __name__=='__main__':main()
