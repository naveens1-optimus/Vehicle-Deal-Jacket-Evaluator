from config.env_consts import FUNCTION_APP_ENV_NAMES
from config.env_helpers import get_env
from config.models import FunctionAppSettings, HealthEndpointSettings

def load_settings() -> FunctionAppSettings:
	return FunctionAppSettings(
		health_endpoint_settings=HealthEndpointSettings(
			route=get_env(FUNCTION_APP_ENV_NAMES["health_route"], "health"),
		)
	)


settings = load_settings()
