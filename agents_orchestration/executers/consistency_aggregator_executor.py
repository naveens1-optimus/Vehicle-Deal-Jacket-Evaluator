import asyncio
import logging

from agent_framework import Executor, WorkflowContext, handler

from models.consistency_result import ConsistencyResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService

log = logging.getLogger("kaizen.executors.consistency_aggregator")


class ConsistencyAggregatorExecutor(Executor):
    def __init__(self, cosmos_service: ICosmosDBService, workflow_id: str):
        super().__init__("consistency_aggregator")
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id
        self._pending: dict[str, dict] = {}
        self._lock = asyncio.Lock()

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        session_id = state.session_id or self._workflow_id
        consistency = state.consistency_result
        if consistency is None:
            raise ValueError("ConsistencyAggregatorExecutor received state without consistency_result")

        emit_state: WorkflowState | None = None
        async with self._lock:
            entry = self._pending.setdefault(
                session_id,
                {
                    "base_state": state.model_copy(deep=True),
                    "domains": {},
                },
            )

            for domain in ("address_check", "vehicle_check", "fi_alignment_check", "signature_presence_check"):
                value = getattr(consistency, domain)
                if value is not None:
                    entry["domains"][domain] = value

            done = all(
                domain in entry["domains"]
                for domain in ("address_check", "vehicle_check", "fi_alignment_check", "signature_presence_check")
            )

            if done:
                final_state = entry["base_state"]
                final_state.consistency_result = ConsistencyResult(
                    address_check=entry["domains"].get("address_check"),
                    vehicle_check=entry["domains"].get("vehicle_check"),
                    fi_alignment_check=entry["domains"].get("fi_alignment_check"),
                    signature_presence_check=entry["domains"].get("signature_presence_check"),
                )
                emit_state = final_state
                self._pending.pop(session_id, None)

        if emit_state is None:
            log.debug("ConsistencyAggregatorExecutor waiting | session_id=%s", session_id)
            return

        await self._cosmos_service.upsert_workflow_state(session_id, emit_state.dict())
        log.info("ConsistencyAggregatorExecutor completed | session_id=%s", session_id)
        await ctx.yield_output(emit_state)
        await ctx.send_message(emit_state)
