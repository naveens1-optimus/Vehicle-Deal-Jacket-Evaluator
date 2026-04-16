import json
import logging

from agent_framework import Executor, WorkflowContext, handler

from models.province_detection_result import ProvinceDetectionResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.agent_response_parser import parse_agent_json_response

log = logging.getLogger("kaizen.executors.province_detection")


class ProvinceDetectionExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("province_detection_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        extraction_result = state.extraction_result
        if not extraction_result or not extraction_result.extracted_documents:
            raise ValueError("ProvinceDetectionExecutor requires extraction_result")

        payload = {
            "extracted_documents": [doc.dict() for doc in extraction_result.extracted_documents]
        }
        raw_input = json.dumps(payload)

        log.info("ProvinceDetectionExecutor start | workflow_id=%s", self._workflow_id)
        result = await self._agent.run(raw_input)
        raw = result.text if hasattr(result, "text") else str(result)

        parsed = parse_agent_json_response(raw)
        if not isinstance(parsed, dict):
            raise RuntimeError("Province detection agent returned non-object JSON")

        province_result = ProvinceDetectionResult(**parsed)
        updated_state = state.model_copy(update={"province_detection_result": province_result})

        session_id = state.session_id or self._workflow_id
        await self._cosmos_service.upsert_workflow_state(session_id, updated_state.dict())
        log.info(
            "ProvinceDetectionExecutor completed | workflow_id=%s country=%s province=%s confidence=%.3f",
            self._workflow_id,
            province_result.country,
            province_result.province,
            province_result.confidence,
        )
        await ctx.yield_output(updated_state)
        await ctx.send_message(updated_state)
