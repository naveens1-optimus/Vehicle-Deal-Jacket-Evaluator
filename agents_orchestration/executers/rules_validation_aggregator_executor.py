import asyncio
import logging

from agent_framework import Executor, WorkflowContext, handler

from models.rules_validation_result import RulesValidationResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService

log = logging.getLogger("kaizen.executors.rules_validation_aggregator")


class RulesValidationAggregatorExecutor(Executor):
    def __init__(self, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("rules_validation_aggregator")
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id
        self._pending: dict[str, dict] = {}
        self._lock = asyncio.Lock()

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        session_id = state.session_id or self._workflow_id
        rules_result = state.rules_validation_result
        if rules_result is None:
            raise ValueError("RulesValidationAggregatorExecutor received state without rules_validation_result")

        emit_state: WorkflowState | None = None
        async with self._lock:
            entry = self._pending.setdefault(
                session_id,
                {
                    "base_state": state.model_copy(deep=True),
                    "domains": {},
                },
            )

            for domain in ("automotive_rules_check", "provincial_rules_check", "federal_rules_check"):
                value = getattr(rules_result, domain)
                if value is not None:
                    entry["domains"][domain] = value

            done = (
                "automotive_rules_check" in entry["domains"]
                and "provincial_rules_check" in entry["domains"]
                and "federal_rules_check" in entry["domains"]
            )

            if done:
                final_state = entry["base_state"]
                final_state.rules_validation_result = RulesValidationResult(
                    automotive_rules_check=entry["domains"].get("automotive_rules_check"),
                    provincial_rules_check=entry["domains"].get("provincial_rules_check"),
                    federal_rules_check=entry["domains"].get("federal_rules_check"),
                )
                emit_state = final_state
                self._pending.pop(session_id, None)

        if emit_state is None:
            log.debug("RulesValidationAggregatorExecutor waiting | session_id=%s", session_id)
            return

        await self._cosmos_service.upsert_workflow_state(session_id, emit_state.dict())
        log.info("RulesValidationAggregatorExecutor completed | session_id=%s", session_id)
        await ctx.yield_output(emit_state)
