import abc
from models.workflow_state import WorkflowState

class ICosmosDBService(abc.ABC):
    @abc.abstractmethod
    async def upsert_workflow_state(self, session_id: str, state: dict):
        pass

    @abc.abstractmethod
    async def get_workflow_state(self, session_id: str) -> WorkflowState | None:
        pass
