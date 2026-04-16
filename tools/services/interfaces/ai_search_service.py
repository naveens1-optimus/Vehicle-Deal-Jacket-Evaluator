from abc import ABC, abstractmethod


class IAISearchService(ABC):
    @abstractmethod
    async def search(self, query: str, province: str, rule_type: str, top: int = 5) -> str:
        """Searches indexed rules and returns a stringified JSON payload with top matches."""
        pass
