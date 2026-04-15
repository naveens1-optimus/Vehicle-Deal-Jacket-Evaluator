from abc import ABC, abstractmethod

class IBlobService(ABC):
    @abstractmethod
    async def get_sas_token(self, blob_url: str, permission: str = "r", expiry_minutes: int = 60) -> str:
        """Generate a SAS token for a blob given its URL."""
        pass

    @abstractmethod
    async def upload_blob(self, container_name: str, blob_name: str, data: bytes, overwrite: bool = False) -> str:
        """Upload a blob and return its URL or identifier."""
        pass
