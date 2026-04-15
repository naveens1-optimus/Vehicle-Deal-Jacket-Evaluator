from typing import List, Optional

from pydantic import BaseModel


class ConsistencyFlag(BaseModel):
    check_type: str
    status: str
    comment: str


class DocumentConsistencyFlags(BaseModel):
    type: str
    pages: str
    split_document_url: str
    flags: List[ConsistencyFlag]


class ConsistencyAgentResult(BaseModel):
    check_domain: str
    documents: List[DocumentConsistencyFlags]


class ConsistencyResult(BaseModel):
    address_check: Optional[ConsistencyAgentResult] = None
    vehicle_check: Optional[ConsistencyAgentResult] = None
    fi_alignment_check: Optional[ConsistencyAgentResult] = None
    signature_presence_check: Optional[ConsistencyAgentResult] = None
