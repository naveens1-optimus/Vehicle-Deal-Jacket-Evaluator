import asyncio
import json
import logging
import re
from agent_framework import Executor, WorkflowContext, handler

log = logging.getLogger("kaizen.executors.greet")

class GreetExecutor(Executor):
    def __init__(self, agent, progress_queue: asyncio.Queue | None = None):
        super().__init__("greet_agent")
        self._agent = agent
        self._q = progress_queue

    @handler
    async def process(self, prompt: str, ctx: WorkflowContext[str]):
        log.info("GreetExecutor start | prompt=%s", prompt[:100])
        if self._q:
            await self._q.put({
                "event": "greet_agent_running",
                "data": f"GreetAgent processing greeting for prompt: {prompt[:100]}",
            })
        log.debug("GreetAgent.run() invoked | prompt=%s", prompt[:100])
        try:
            result = await self._agent.run(prompt)
        except Exception as exc:
            log.exception("GreetAgent.run() failed | prompt=%s error=%s", prompt[:100], exc)
            raise
        text = result.text if hasattr(result, "text") else str(result)
        log.debug("GreetAgent raw response | prompt=%s response=%s", prompt[:100], text[:500])
        await ctx.yield_output(text)
        log.info("GreetExecutor emitted result | prompt=%s", prompt[:100])
