from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class ExtractedDocument(BaseModel):
    type: str
    pages: str
    split_document_url: str
    extracted_data: Optional[Dict[str, Any]] = None


class ExtractionAgentResult(BaseModel):
    extracted_documents: List[ExtractedDocument]
