from typing import List, Optional

from pydantic import BaseModel


class RuleValidationFlag(BaseModel):
    check_type: str
    status: str
    comment: str


class DocumentRuleValidationFlags(BaseModel):
    type: str
    pages: str
    split_document_url: str
    flags: List[RuleValidationFlag]


class RuleValidationAgentResult(BaseModel):
    check_domain: str
    documents: List[DocumentRuleValidationFlags]


class RulesValidationResult(BaseModel):
    automotive_rules_check: Optional[RuleValidationAgentResult] = None
    provincial_rules_check: Optional[RuleValidationAgentResult] = None
    federal_rules_check: Optional[RuleValidationAgentResult] = None
