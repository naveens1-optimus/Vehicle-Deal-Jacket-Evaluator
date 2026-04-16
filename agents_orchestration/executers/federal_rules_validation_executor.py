import logging

from agent_framework import Executor, WorkflowContext, handler

from models.rules_validation_result import RulesValidationResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.rules_validation_executor_utils import extract_rules_validation_inputs, run_rules_validation_per_document

log = logging.getLogger("kaizen.executors.federal_rules_validation")


class FederalRulesValidationExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("federal_rules_validation_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        province, rule_type, documents = extract_rules_validation_inputs(
            state,
            rule_type_key="FEDERAL_RULE_TYPE",
            province_source_field="country",
        )
        check_result = await run_rules_validation_per_document(
            agent=self._agent,
            province=province,
            rule_type=rule_type,
            documents=documents,
            check_domain="federal_rules_check",
            workflow_id=self._workflow_id,
            logger=log,
        )

        updated_state = state.model_copy(deep=True)
        rules_result = updated_state.rules_validation_result or RulesValidationResult()
        rules_result.federal_rules_check = check_result
        updated_state.rules_validation_result = rules_result
        await ctx.send_message(updated_state)
