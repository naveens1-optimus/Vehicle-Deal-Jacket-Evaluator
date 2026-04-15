from abc import ABC, abstractmethod

class IMistralOCRService(ABC):
    @abstractmethod
    async def extract(self, url: str, mode: str = "classification") -> str:
        """Extracts text from a PDF at the given URL and returns a string (e.g., markdown or readme)."""
        pass
