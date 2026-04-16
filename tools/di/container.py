from typing import Type, Any, Dict
from services.interfaces.ai_search_service import IAISearchService
from services.impl.ai_search_service import AISearchService
from services.interfaces.blob_service import IBlobService
from services.impl.blob_service import BlobService
from services.interfaces.mistral_ocr_service import IMistralOCRService
from services.impl.mistral_ocr_service import MistralOCRService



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
    blob_service = BlobService()
    container.register(IBlobService, blob_service)
    mistral_ocr_service = MistralOCRService(blob_service)
    container.register(IMistralOCRService, mistral_ocr_service)
    ai_search_service = AISearchService()
    container.register(IAISearchService, ai_search_service)




