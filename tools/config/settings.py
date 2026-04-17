
from config.env_consts import AZURE_AI_SEARCH_ENV_NAMES, FUNCTION_APP_ENV_NAMES, BLOB_STORAGE_ENV_NAMES, MISTRAL_OCR_ENV_NAMES, LOGGING_ENV_NAMES
from config.env_helpers import get_env,get_required_env
from config.models import FunctionAppSettings, HealthEndpointSettings, AzureBlobStorageSettings, MistralOCRSettings, AzureAISearchSettings, LoggingSettings


def load_settings() -> FunctionAppSettings:
	return FunctionAppSettings(
		health_endpoint_settings=HealthEndpointSettings(
			route=get_env(FUNCTION_APP_ENV_NAMES["health_route"], "health"),
		),
		azure_blob_storage_settings=AzureBlobStorageSettings(
			connection_string=get_required_env(BLOB_STORAGE_ENV_NAMES["connection_string"]),
			split_document_container_name=get_required_env(BLOB_STORAGE_ENV_NAMES["split_document_container_name"]),
			deal_jacket_container_name=get_required_env(BLOB_STORAGE_ENV_NAMES["deal_jacket_container_name"]),
		),
		mistral_ocr=MistralOCRSettings(
			model=get_required_env(MISTRAL_OCR_ENV_NAMES["model"]),
			max_pages=int(get_env(MISTRAL_OCR_ENV_NAMES["max_pages"], 20)),
			max_mb=float(get_env(MISTRAL_OCR_ENV_NAMES["max_mb"], 4)),
			timeout_seconds=int(get_env(MISTRAL_OCR_ENV_NAMES["timeout_seconds"], 60)),
			retry_attempts=int(get_env(MISTRAL_OCR_ENV_NAMES["retry_attempts"], 3)),
			retry_base_delay_seconds=float(get_env(MISTRAL_OCR_ENV_NAMES["retry_base_delay_seconds"], 2.0)),
			endpoint=get_required_env(MISTRAL_OCR_ENV_NAMES["endpoint"]),
			api_key=get_required_env(MISTRAL_OCR_ENV_NAMES["api_key"]),
		),
		azure_ai_search_settings=AzureAISearchSettings(
			endpoint=get_required_env(AZURE_AI_SEARCH_ENV_NAMES["endpoint"]),
			index_name=get_required_env(AZURE_AI_SEARCH_ENV_NAMES["index_name"]),
			api_key=get_required_env(AZURE_AI_SEARCH_ENV_NAMES["api_key"]),
		),
		logging_settings=LoggingSettings(
			applicationinsights_connection_string=get_required_env(
				LOGGING_ENV_NAMES["applicationinsights_connection_string"]
			),
		),
	)


settings = load_settings()
