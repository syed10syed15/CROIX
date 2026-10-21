from __future__ import annotations

import asyncio
from dataclasses import dataclass

from .model_router import ModelTask, model_router


@dataclass
class BatchItem:
    item_id: str
    system_prompt: str
    user_prompt: str
    schema: dict
    schema_name: str


async def structured_batch(items: list[BatchItem], concurrency: int = 4) -> list[dict]:
    """Application-level high-throughput structured batch.

    This deliberately routes each item through ModelTask.BATCH (Qwen first) and
    uses bounded concurrency so free/developer provider quotas are respected. It
    is suitable for offline diagnostic generation/evaluation pipelines. It is
    not a wrapper around Groq's asynchronous /batches file API.
    """
    sem = asyncio.Semaphore(max(1, concurrency))

    async def run(item: BatchItem):
        async with sem:
            try:
                data, generation, decision = await model_router.generate_structured(
                    ModelTask.BATCH,
                    system_prompt=item.system_prompt,
                    user_prompt=item.user_prompt,
                    schema=item.schema,
                    schema_name=item.schema_name,
                )
                return {
                    "item_id": item.item_id,
                    "ok": True,
                    "data": data,
                    "provider": generation.provider,
                    "model": generation.model,
                    "route_reason": decision.reason,
                }
            except Exception as exc:
                return {"item_id": item.item_id, "ok": False, "error": str(exc)}

    return await asyncio.gather(*(run(i) for i in items))
