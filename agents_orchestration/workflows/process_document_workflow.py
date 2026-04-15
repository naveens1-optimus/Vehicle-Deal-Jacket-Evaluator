import asyncio
import logging
from contextlib import AsyncExitStack
from agent_framework import WorkflowBuilder
from agents.classify_agent import create_classify_agent
from agents.split_agent import create_split_agent
from executers.classify_executor import ClassifyExecutor
from executers.split_executor import SplitExecutor

log = logging.getLogger("kaizen.workflow.process_document")

def _build_process_document_graph(classify_executor: ClassifyExecutor, split_executor: SplitExecutor):
    return (
        WorkflowBuilder(start_executor=classify_executor)
        .add_edge(classify_executor, split_executor)
        .build()
    )

async def setup_process_document_workflow(stack: AsyncExitStack, cosmos_service, workflow_id: str, progress_queue: asyncio.Queue | None = None):
    """
    Build and return a workflow: ClassifyExecutor → SplitExecutor.
    The caller is responsible for keeping ``stack`` open for the full lifetime of the session.
    """
    classify_agent = await create_classify_agent(stack)
    split_agent = await create_split_agent(stack)
    classify_executor = ClassifyExecutor(classify_agent, cosmos_service, workflow_id, progress_queue)
    split_executor = SplitExecutor(split_agent, cosmos_service, workflow_id, progress_queue)
    return _build_process_document_graph(classify_executor, split_executor)
