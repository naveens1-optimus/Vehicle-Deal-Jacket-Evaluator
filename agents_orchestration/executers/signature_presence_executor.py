import logging

from agent_framework import Executor, WorkflowContext, handler

from models.consistency_result import ConsistencyResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.consistency_executor_utils import run_consistency_per_document

log = logging.getLogger("kaizen.executors.signature_presence")


class SignaturePresenceExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("signature_presence_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        extraction_result = state.extraction_result
        if not extraction_result or not extraction_result.extracted_documents:
            raise ValueError("SignaturePresenceExecutor requires extraction_result")

        documents = [
            {
                "type": d.type,
                "pages": d.pages,
                "split_document_url": d.split_document_url,
            }
            for d in extraction_result.extracted_documents
        ]
        check_result = await run_consistency_per_document(
            agent=self._agent,
            source_of_truth={},
            documents=documents,
            check_domain="signature_presence_check",
            workflow_id=self._workflow_id,
            logger=log,
        )

        updated_state = state.model_copy(deep=True)
        consistency = updated_state.consistency_result or ConsistencyResult()
        consistency.signature_presence_check = check_result
        updated_state.consistency_result = consistency
        await ctx.send_message(updated_state)
