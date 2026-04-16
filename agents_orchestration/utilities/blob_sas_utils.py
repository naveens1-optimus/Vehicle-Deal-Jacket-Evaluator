from datetime import datetime, timedelta
from urllib.parse import urlparse

from azure.storage.blob import BlobSasPermissions, BlobServiceClient, generate_blob_sas


def build_read_sas_url(blob_url: str, connection_string: str, expiry_minutes: int = 15) -> str:
    parsed = urlparse(blob_url)
    path_parts = parsed.path.lstrip("/").split("/", 1)
    if len(path_parts) != 2:
        raise ValueError("Invalid blob URL format. Expected .../container/blob")

    container_name, blob_name = path_parts
    client = BlobServiceClient.from_connection_string(connection_string)

    account_name = client.account_name
    credential = client.credential
    account_key = getattr(credential, "account_key", None)
    if not account_key:
        raise ValueError("Blob account key is not available in the configured connection string")

    sas_token = generate_blob_sas(
        account_name=account_name,
        container_name=container_name,
        blob_name=blob_name,
        account_key=account_key,
        permission=BlobSasPermissions(read=True),
        expiry=datetime.utcnow() + timedelta(minutes=expiry_minutes),
    )
    return f"https://{account_name}.blob.core.windows.net/{container_name}/{blob_name}?{sas_token}"
