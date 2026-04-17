import json
import importlib
import logging
import logging.config
from datetime import datetime, timezone

from config.settings import settings

APP_LOG_LEVEL = "INFO"
ROOT_LOG_LEVEL = "WARNING"
FUNCTION_LOG_LEVEL = "INFO"
SDK_LOG_LEVEL = "WARNING"


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=True)


def configure_logging() -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": "config.logging_config.JsonLogFormatter",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                    "stream": "ext://sys.stdout",
                }
            },
            "root": {
                "handlers": ["console"],
                "level": ROOT_LOG_LEVEL,
            },
            "loggers": {
                "kaizen": {
                    "handlers": ["console"],
                    "level": APP_LOG_LEVEL,
                    "propagate": False,
                },
                "azure": {
                    "handlers": ["console"],
                    "level": SDK_LOG_LEVEL,
                    "propagate": False,
                },
                "httpx": {
                    "handlers": ["console"],
                    "level": SDK_LOG_LEVEL,
                    "propagate": False,
                },
            },
        }
    )

    connection_string = settings.logging_settings.applicationinsights_connection_string
    if connection_string:
        try:
            configure_azure_monitor = importlib.import_module(
                "azure.monitor.opentelemetry"
            ).configure_azure_monitor
            configure_azure_monitor(connection_string=connection_string)
            logging.getLogger("kaizen.logging").info("Application Insights configured successfully")
        except Exception:
            logging.getLogger("kaizen.logging").exception("Failed to configure Application Insights")
