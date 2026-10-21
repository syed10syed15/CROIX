"""Curious mode delegates to the shared evidence-constrained planner."""
from .base import BaseEngine


class CuriousEngine(BaseEngine):
    name = "curious"

    async def plan(self, ctx):
        from ..planning.planner import plan_turn
        return await plan_turn(ctx)
