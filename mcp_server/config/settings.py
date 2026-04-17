from config.env_consts import FUNCTION_APP_ENV_NAMES, LOGGING_ENV_NAMES
from config.env_helpers import get_env, get_required_env, load_local_env
from config.models import MCPServerSettings, ToolsConnectionSettings, LoggingSettings


load_local_env()


def load_settings() -> MCPServerSettings:
	return MCPServerSettings(
		tools_connection_settings=ToolsConnectionSettings(
			function_app_base_url=get_required_env(FUNCTION_APP_ENV_NAMES["base_url"]),
			function_app_code=get_env(FUNCTION_APP_ENV_NAMES["code"]),
		),
		logging_settings=LoggingSettings(
			applicationinsights_connection_string=get_env(
				LOGGING_ENV_NAMES["applicationinsights_connection_string"]
			),
		)
	)


settings = load_settings()
