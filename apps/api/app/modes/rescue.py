"""Rescue mode delegates to the shared evidence-constrained planner."""
from .base import BaseEngine


class RescueEngine(BaseEngine):
    name = "rescue"

    async def plan(self, ctx):
        from ..planning.planner import plan_turn
        return await plan_turn(ctx)
