from dataclasses import dataclass


@dataclass(frozen=True)
class ToolsConnectionSettings:
    function_app_base_url: str
    function_app_code: str


@dataclass(frozen=True)
class LoggingSettings:
    applicationinsights_connection_string: str | None = None


@dataclass(frozen=True)
class MCPServerSettings:
    tools_connection_settings: ToolsConnectionSettings
    logging_settings: LoggingSettings
