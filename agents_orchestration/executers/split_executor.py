import asyncio
import json
import logging
from json import JSONDecodeError
from agent_framework import Executor, WorkflowContext, handler

from models.split_agent_result import SplitAgentResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService

log = logging.getLogger("kaizen.executors.split")


class SplitExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str, progress_queue: asyncio.Queue | None = None):
        super().__init__("split_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id
        self._q = progress_queue

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        session_id = state.session_id or self._workflow_id
        classify_result = state.classify_result

        if not classify_result or not classify_result.documents:
            raise ValueError("SplitExecutor received WorkflowState with no classify_result documents")

        # Build the prompt input for the split agent: pdf_url + documents list
        pdf_url = classify_result.pdf_url
        if not pdf_url:
            raise ValueError("SplitExecutor requires classify_result.pdf_url in WorkflowState")
        documents = [{"type": d.type, "pages": d.pages} for d in classify_result.documents]

        log.info("SplitExecutor start | workflow_id=%s documents=%d", self._workflow_id, len(documents))
        if self._q:
            await self._q.put({
                "event": "split_agent_running",
                "data": f"SplitAgent splitting {len(documents)} document(s)",
            })

        agent_input = json.dumps({"pdf_url": pdf_url, "documents": documents, "session_id": session_id})
        log.debug("SplitAgent.run() invoked | workflow_id=%s", self._workflow_id)
        try:
            result = await self._agent.run(agent_input)
            log.debug("SplitAgent.run() completed | workflow_id=%s", self._workflow_id)
        except Exception as exc:
            log.exception("SplitAgent.run() failed | workflow_id=%s error=%s", self._workflow_id, exc)
            raise

        # Parse agent output as JSON
        raw = result.text if hasattr(result, "text") else str(result)
        try:
            if not raw or not raw.strip():
                raise RuntimeError("Split agent returned an empty response")
            result_json = json.loads(raw)
            if isinstance(result_json, dict) and "error" in result_json:
                raise RuntimeError(f"Split agent returned tool error: {result_json['error']}")
            split_result = SplitAgentResult(**result_json)
        except JSONDecodeError as exc:
            log.error("Split agent returned non-JSON output | workflow_id=%s raw=%s", self._workflow_id, raw)
            raise RuntimeError(f"Split agent returned non-JSON output: {raw}") from exc
        except Exception as exc:
            log.error("Failed to parse split agent output as JSON: %s | raw=%s", exc, raw)
            raise

        # Merge into existing WorkflowState and persist
        updated_state = state.model_copy(update={"split_result": split_result})
        await self._cosmos_service.upsert_workflow_state(session_id, updated_state.dict())
        log.info("SplitExecutor completed | workflow_id=%s split_documents=%d", self._workflow_id, len(split_result.documents))

        # Yield split result to the SSE stream, send full state to next node
        await ctx.yield_output(split_result)
        await ctx.send_message(updated_state)
