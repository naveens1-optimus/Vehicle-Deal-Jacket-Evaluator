
from pydantic import BaseModel
from typing import Optional
from models.document_classification import ClassifyAgentResult
from models.split_agent_result import SplitAgentResult
from models.extraction_result import ExtractionAgentResult

class WorkflowState(BaseModel):
    session_id: Optional[str] = None
    classify_result: Optional[ClassifyAgentResult] = None
    split_result: Optional[SplitAgentResult] = None
    extraction_result: Optional[ExtractionAgentResult] = None
    # Add more agent results as needed
