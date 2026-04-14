from dataclasses import dataclass


@dataclass(frozen=True)
class HealthEndpointSettings:
    route: str


@dataclass(frozen=True)
class FunctionAppSettings:
    health_endpoint_settings: HealthEndpointSettings
