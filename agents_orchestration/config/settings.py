from config.env_consts import (
    MCP_SERVER_ENV_NAMES,
    COSMOS_ENV_NAMES,
    AZURE_OPENAI_ENV_NAMES,
    BLOB_STORAGE_ENV_NAMES,
    EXTRACTION_ENV_NAMES,
    LOGGING_ENV_NAMES,
)
from config.env_helpers import get_env, get_required_env, get_positive_int_env, load_local_env
from config.models import (
    OrchestrationSettings,
    MCPServerConnectionSettings,
    CosmosSettings,
    AzureOpenAISettings,
    AzureBlobStorageSettings,
    ExtractionSettings,
    LoggingSettings,
)

load_local_env()

def load_settings() -> OrchestrationSettings:
    return OrchestrationSettings(
        mcp_server_connection_settings=MCPServerConnectionSettings(
            mcp_server_url=get_required_env(MCP_SERVER_ENV_NAMES["url"]),
            request_timeout_seconds=get_positive_int_env(MCP_SERVER_ENV_NAMES["request_timeout_seconds"], 300),
        ),
        cosmos_settings=CosmosSettings(
            endpoint=get_required_env(COSMOS_ENV_NAMES["endpoint"]),
            key=get_required_env(COSMOS_ENV_NAMES["key"]),
            database=get_required_env(COSMOS_ENV_NAMES["database"]),
            container=get_required_env(COSMOS_ENV_NAMES["container"]),
        ),
        azure_openai_settings=AzureOpenAISettings(
            api_key=get_required_env(AZURE_OPENAI_ENV_NAMES["api_key"]),
            endpoint=get_required_env(AZURE_OPENAI_ENV_NAMES["endpoint"]),
            deployment=get_required_env(AZURE_OPENAI_ENV_NAMES["deployment"]),
        ),
        azure_blob_storage_settings=AzureBlobStorageSettings(
            connection_string=get_required_env(BLOB_STORAGE_ENV_NAMES["connection_string"]),
            deal_jacket_container_name=get_required_env(BLOB_STORAGE_ENV_NAMES["deal_jacket_container_name"]),
        ),
        extraction_settings=ExtractionSettings(
            batch_size=get_positive_int_env(EXTRACTION_ENV_NAMES["batch_size"], 5),
        ),
        logging_settings=LoggingSettings(
            applicationinsights_connection_string=get_env(
                LOGGING_ENV_NAMES["applicationinsights_connection_string"]
            ),
        ),
    )

settings = load_settings()
