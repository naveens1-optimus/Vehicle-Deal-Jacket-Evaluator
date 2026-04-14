from config.env_consts import MCP_SERVER_ENV_NAMES, COSMOS_ENV_NAMES, AZURE_OPENAI_ENV_NAMES
from config.env_helpers import get_required_env, load_local_env
from config.models import OrchestrationSettings, MCPServerConnectionSettings, CosmosSettings, AzureOpenAISettings

load_local_env()

def load_settings() -> OrchestrationSettings:
    return OrchestrationSettings(
        mcp_server_connection_settings=MCPServerConnectionSettings(
            mcp_server_url=get_required_env(MCP_SERVER_ENV_NAMES["url"]),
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
        )
    )

settings = load_settings()
