from __future__ import annotations
import json
from typing import AsyncIterator
import httpx
from .base import Generation, LLMProvider
from ...config import settings
from ..json_response import parse_structured_json

class XenoLocalProvider(LLMProvider):
    """OpenAI-compatible adapter for a future fine-tuned Xeno Math model.

    It remains disabled until XENO_LOCAL_ENABLED=true and a model endpoint is
    configured. This lets the neural model evolve without coupling learner-state
    logic to a specific serving stack (vLLM, TGI, llama.cpp server, etc.).
    """
    name = "xeno_local"
    def _headers(self):
        h={"Content-Type":"application/json"}
        if settings.xeno_local_api_key: h["Authorization"]=f"Bearer {settings.xeno_local_api_key}"
        return h
    def _url(self):
        return settings.xeno_local_base_url.rstrip('/') + '/chat/completions'
    async def generate_text(self, *, system_prompt:str, user_prompt:str, model:str|None=None, safety_identifier:str|None=None)->Generation:
        body={"model":model or settings.xeno_local_model,"messages":[{"role":"system","content":system_prompt},{"role":"user","content":user_prompt}],"temperature":0.2,"max_tokens":1200}
        async with httpx.AsyncClient(timeout=settings.xeno_local_timeout_seconds) as c:
            r=await c.post(self._url(),headers=self._headers(),json=body); r.raise_for_status(); d=r.json()
        u=d.get('usage') or {}; return Generation(text=d['choices'][0]['message']['content'],provider=self.name,model=body['model'],input_tokens=u.get('prompt_tokens',0),output_tokens=u.get('completion_tokens',0))
    async def generate_structured(self, *, system_prompt:str, user_prompt:str, schema:dict, schema_name:str, model:str|None=None, safety_identifier:str|None=None):
        prompt=user_prompt+"\nReturn JSON only matching this JSON Schema:\n"+json.dumps(schema)
        g=await self.generate_text(system_prompt=system_prompt,user_prompt=prompt,model=model,safety_identifier=safety_identifier)
        return parse_structured_json(g.text, source="Xeno local"), g
    async def stream_text(self, *, system_prompt:str, user_prompt:str, model:str|None=None, safety_identifier:str|None=None)->AsyncIterator[str]:
        # Conservative fallback: generate atomically rather than risk cross-provider
        # stream splicing. Serving stacks can override this later with SSE parsing.
        g=await self.generate_text(system_prompt=system_prompt,user_prompt=user_prompt,model=model,safety_identifier=safety_identifier)
        yield g.text
