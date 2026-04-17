FUNCTION_APP_ENV_NAMES = {
    "health_route": "FUNCTION_APP_HEALTH_ROUTE",
}
BLOB_STORAGE_ENV_NAMES = {
    "connection_string": "BLOB_STORAGE_CONNECTION_STRING",
    "split_document_container_name": "BLOB_STORAGE_SPLIT_DOCUMENT_CONTAINER_NAME",
    "deal_jacket_container_name": "BLOB_STORAGE_DEAL_JACKET_CONTAINER_NAME",
}

MISTRAL_OCR_ENV_NAMES = {
	"model": "MISTRAL_OCR_MODEL",
	"max_pages": "MISTRAL_OCR_MAX_PAGES",
	"max_mb": "MISTRAL_OCR_MAX_MB",
	"timeout_seconds": "MISTRAL_OCR_TIMEOUT_SECONDS",
    "retry_attempts": "MISTRAL_OCR_RETRY_ATTEMPTS",
    "retry_base_delay_seconds": "MISTRAL_OCR_RETRY_BASE_DELAY_SECONDS",
	"endpoint": "MISTRAL_OCR_ENDPOINT",
	"api_key": "MISTRAL_OCR_API_KEY",
}

AZURE_AI_SEARCH_ENV_NAMES = {
    "endpoint": "AZURE_AI_SEARCH_ENDPOINT",
    "index_name": "AZURE_AI_SEARCH_INDEX_NAME",
    "api_key": "AZURE_AI_SEARCH_API_KEY",
}

LOGGING_ENV_NAMES = {
    "applicationinsights_connection_string": "APPLICATIONINSIGHTS_CONNECTION_STRING",
}
