from typing import Any, Dict
from services.interfaces.cosmos_db_service import ICosmosDBService
from services.impl.cosmos_db_service import CosmosDBService

class DIContainer:
    def __init__(self):
        self._services: Dict[Any, Any] = {}

    def register(self, interface: Any, implementation: Any):
        self._services[interface] = implementation

    def resolve(self, interface: Any):
        if interface not in self._services:
            raise ValueError(f"Service for {interface} not registered.")
        return self._services[interface]

    def __getitem__(self, interface: Any):
        return self.resolve(interface)

# Global container instance
container = DIContainer()

def register_services():
    cosmos_service = CosmosDBService()
    container.register(ICosmosDBService, cosmos_service)
