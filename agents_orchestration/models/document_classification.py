from pydantic import BaseModel
from typing import List


class DocumentClassificationResult(BaseModel):
    type: str
    pages: str
    confidence: float
    evidence: str

class ClassifyAgentResult(BaseModel):
    documents: List[DocumentClassificationResult]
    pdf_url: str

class DocumentClassficationRequest(BaseModel):
    pdf_url: str
    session_id: str