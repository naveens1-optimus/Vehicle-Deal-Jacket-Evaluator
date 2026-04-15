from pydantic import BaseModel
from typing import List


class SplitDocumentResult(BaseModel):
    type: str
    pages: str
    split_document_url: str


class SplitAgentResult(BaseModel):
    documents: List[SplitDocumentResult]
