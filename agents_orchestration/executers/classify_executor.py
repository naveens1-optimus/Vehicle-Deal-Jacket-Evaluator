import asyncio
import json
import logging
from agent_framework import Executor, WorkflowContext, handler
from agents.classify_agent import create_classify_agent

from models.document_classification import ClassifyAgentResult, DocumentClassficationRequest
from services.interfaces.cosmos_db_service import ICosmosDBService
from models.workflow_state import WorkflowState

log = logging.getLogger("kaizen.executors.classify")

class ClassifyExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str, progress_queue: asyncio.Queue | None = None):
        super().__init__("classify_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id
        self._q = progress_queue

    @handler
    async def process(self, classification_request: DocumentClassficationRequest, ctx: WorkflowContext[WorkflowState]):
        pdf_url = classification_request.pdf_url
        session_id = classification_request.session_id
        log.info("ClassifyExecutor start | workflow_id=%s session_id=%s", self._workflow_id, session_id)
        if self._q:
            await self._q.put({
                "event": "classify_agent_running",
                "data": f"ClassifyAgent processing document: {pdf_url}",
            })
        log.debug("ClassifyAgent.run() invoked | workflow_id=%s", self._workflow_id)
        try:
            result = await self._agent.run(pdf_url)
        except Exception as exc:
            log.exception("ClassifyAgent.run() failed | pdf_url=%s error=%s", pdf_url, exc)
            raise
        # Parse agent output as JSON
        try:
            result_json = json.loads(result.text if hasattr(result, "text") else str(result))
            # Keep source PDF URL with classification output for downstream nodes.
            result_json["pdf_url"] = pdf_url
            classify_result = ClassifyAgentResult(**result_json)
        except Exception as exc:
            log.error("Failed to parse classify agent output as JSON: %s", exc)
            raise
        # Update workflow state and save to Cosmos DB
        state = WorkflowState(session_id=session_id, classify_result=classify_result)
        await self._cosmos_service.upsert_workflow_state(session_id, state.dict())
        log.info("ClassifyExecutor completed | workflow_id=%s documents=%d", self._workflow_id, len(classify_result.documents))
        await ctx.yield_output(state)
        # Send full WorkflowState to the next executor in the workflow
        await ctx.send_message(state)
