import asyncio
import logging
from contextlib import AsyncExitStack
from agent_framework import WorkflowBuilder
from agents.classify_agent import create_classify_agent
from agents.split_agent import create_split_agent
from agents.extraction_agent import create_extraction_agent
from executers.classify_executor import ClassifyExecutor
from executers.split_executor import SplitExecutor
from executers.extraction_executor import ExtractionExecutor

log = logging.getLogger("kaizen.workflow.process_document")

def _build_process_document_graph(classify_executor: ClassifyExecutor, split_executor: SplitExecutor,
                                   extraction_executor: ExtractionExecutor):
    return (
        WorkflowBuilder(start_executor=classify_executor)
        .add_edge(classify_executor, split_executor)
        .add_edge(split_executor, extraction_executor)
        .build()
    )

async def setup_process_document_workflow(stack: AsyncExitStack, cosmos_service, workflow_id: str, progress_queue: asyncio.Queue | None = None):
    """
    Build and return a workflow: ClassifyExecutor → SplitExecutor → ExtractionExecutor (parallel).
    
    The Classification step identifies document types.
    The Split step divides the PDF by document type.
    The Extraction step processes each split document in parallel for OCR and structured data,
    then persists the final state to DB.
    
    The caller is responsible for keeping ``stack`` open for the full lifetime of the session.
    """
    classify_agent = await create_classify_agent(stack)
    split_agent = await create_split_agent(stack)
    extraction_agent = await create_extraction_agent(stack)
    
    classify_executor = ClassifyExecutor(classify_agent, cosmos_service, workflow_id, progress_queue)
    split_executor = SplitExecutor(split_agent, cosmos_service, workflow_id, progress_queue)
    extraction_executor = ExtractionExecutor(extraction_agent, cosmos_service, workflow_id, progress_queue)

    return _build_process_document_graph(classify_executor, split_executor, extraction_executor)
