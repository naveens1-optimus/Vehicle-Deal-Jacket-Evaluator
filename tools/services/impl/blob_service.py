import threading
from azure.storage.blob.aio import BlobServiceClient, ContainerClient
from azure.storage.blob import ContentSettings, generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta
from ..interfaces.blob_service import IBlobService
from config.settings import settings

class BlobService(IBlobService):
    def __init__(self):
        self._client = BlobServiceClient.from_connection_string(settings.azure_blob_storage_settings.connection_string)

    async def get_sas_token(self, blob_url: str, permission: str = "r", expiry_minutes: int = 60) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(blob_url)
        path_parts = parsed.path.lstrip('/').split('/', 1)
        if len(path_parts) != 2:
            raise ValueError("Invalid blob URL format. Expected .../container/blob")
        container_name, blob_name = path_parts
        sas_token = generate_blob_sas(
            account_name=self._client.account_name,
            container_name=container_name,
            blob_name=blob_name,
            account_key=self._client.credential.account_key,
            permission=BlobSasPermissions(read="r" in permission, write="w" in permission, create="c" in permission),
            expiry=datetime.utcnow() + timedelta(minutes=expiry_minutes)
        )
        return sas_token

    async def upload_blob(self, container_name: str, blob_name: str, data: bytes, overwrite: bool = True) -> str:
        container_client: ContainerClient = self._client.get_container_client(container_name)
        
        await container_client.upload_blob(
            name=blob_name,
            data=data,
            overwrite=overwrite,
            content_settings=ContentSettings(
                content_type="application/pdf",
                content_disposition='inline',
            ))
        
        return f"https://{self._client.account_name}.blob.core.windows.net/{container_name}/{blob_name}"
