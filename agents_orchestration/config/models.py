from dataclasses import dataclass

@dataclass(frozen=True)
class CosmosSettings:
    endpoint: str
    key: str
    database: str
    container: str

@dataclass(frozen=True)
class MCPServerConnectionSettings:
    mcp_server_url: str
    mcp_server_api_key: str = None
    request_timeout_seconds: int = 300

@dataclass(frozen=True)
class AzureOpenAISettings:
    api_key: str
    endpoint: str
    deployment: str


@dataclass(frozen=True)
class AzureBlobStorageSettings:
    connection_string: str
    deal_jacket_container_name: str

@dataclass(frozen=True)
class ExtractionSettings:
    batch_size: int


@dataclass(frozen=True)
class LoggingSettings:
    applicationinsights_connection_string: str | None = None

@dataclass(frozen=True)
class OrchestrationSettings:
    mcp_server_connection_settings: MCPServerConnectionSettings
    cosmos_settings: CosmosSettings
    azure_openai_settings: AzureOpenAISettings
    azure_blob_storage_settings: AzureBlobStorageSettings
    extraction_settings: ExtractionSettings
    logging_settings: LoggingSettings
