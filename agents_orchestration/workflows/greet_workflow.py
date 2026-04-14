import asyncio
import logging
from contextlib import AsyncExitStack
from agent_framework import WorkflowBuilder
from agents.greet_agent import create_greet_agent
from executers.greet_executor import GreetExecutor

log = logging.getLogger("kaizen.workflow.greet")

def _build_greet_graph(greet_executor: GreetExecutor):
    return (
        WorkflowBuilder(start_executor=greet_executor)
        .build()
    )

async def setup_greet_workflow(stack: AsyncExitStack, progress_queue: asyncio.Queue | None = None):
    """
    Build and return a GreetWorkflow backed by a live MCP connection.
    The caller is responsible for keeping ``stack`` open for the full lifetime of the session.
    """
    agent = await create_greet_agent(stack)
    greet_executor = GreetExecutor(agent, progress_queue)
    return _build_greet_graph(greet_executor)
