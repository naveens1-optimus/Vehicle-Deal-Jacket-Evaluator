import logging

from agent_framework import Executor, WorkflowContext, handler

from models.consistency_result import ConsistencyResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.consistency_executor_utils import extract_consistency_inputs, run_consistency_per_document

log = logging.getLogger("kaizen.executors.vehicle_consistency")


class VehicleConsistencyExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("vehicle_consistency_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        source_of_truth, documents = extract_consistency_inputs(state)
        check_result = await run_consistency_per_document(
            agent=self._agent,
            source_of_truth=source_of_truth,
            documents=documents,
            check_domain="vehicle_check",
            workflow_id=self._workflow_id,
            logger=log,
        )

        updated_state = state.model_copy(deep=True)
        consistency = updated_state.consistency_result or ConsistencyResult()
        consistency.vehicle_check = check_result
        updated_state.consistency_result = consistency
        await ctx.send_message(updated_state)
