import logging

from azure.cosmos.aio import CosmosClient
from azure.cosmos import PartitionKey
from models.workflow_state import WorkflowState
from config.settings import settings
from services.interfaces.cosmos_db_service import ICosmosDBService

log = logging.getLogger("kaizen.services.cosmos")

class CosmosDBService(ICosmosDBService):
    def __init__(self):
        cosmos_cfg = settings.cosmos_settings
        self._endpoint = cosmos_cfg.endpoint
        self._key = cosmos_cfg.key
        self._database_name = cosmos_cfg.database
        self._container_name = cosmos_cfg.container
        self._client = CosmosClient(self._endpoint, self._key)

    async def upsert_workflow_state(self, session_id: str, state: dict):
        db = self._client.get_database_client(self._database_name)
        container = db.get_container_client(self._container_name)
        normalized_session_id = session_id.strip()
        item = {"id": normalized_session_id, **state}
        await container.upsert_item(item)
        log.debug("Upserted workflow state | session_id=%s", normalized_session_id)

    async def get_workflow_state(self, session_id: str) -> WorkflowState | None:
        db = self._client.get_database_client(self._database_name)
        container = db.get_container_client(self._container_name)
        try:
            normalized_session_id = session_id.strip()
            item = await container.read_item(item=normalized_session_id, partition_key=normalized_session_id)
            return WorkflowState(**item)
        except Exception as exc:
            log.warning("Workflow state not found for session_id=%s: %s", session_id, exc)
            return None
