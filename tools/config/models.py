# Mistral OCR settings
from dataclasses import dataclass

@dataclass(frozen=True)
class MistralOCRSettings:
    model: str
    max_pages: int
    max_mb: float
    timeout_seconds: int
    retry_attempts: int
    retry_base_delay_seconds: float
    endpoint: str
    api_key: str


@dataclass(frozen=True)
class AzureAISearchSettings:
    endpoint: str
    index_name: str
    api_key: str

@dataclass(frozen=True)
class HealthEndpointSettings:
    route: str
    
@dataclass(frozen=True)
class AzureBlobStorageSettings:
    connection_string: str
    split_document_container_name: str
    deal_jacket_container_name: str


@dataclass(frozen=True)
class LoggingSettings:
    applicationinsights_connection_string: str | None = None


@dataclass(frozen=True)
class FunctionAppSettings:
    health_endpoint_settings: HealthEndpointSettings
    azure_blob_storage_settings: AzureBlobStorageSettings
    mistral_ocr: 'MistralOCRSettings'
    azure_ai_search_settings: 'AzureAISearchSettings'
    logging_settings: 'LoggingSettings'
