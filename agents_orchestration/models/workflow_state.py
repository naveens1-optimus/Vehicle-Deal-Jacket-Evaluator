
from pydantic import BaseModel
from typing import Optional
from models.document_classification import ClassifyAgentResult
from models.split_agent_result import SplitAgentResult
from models.extraction_result import ExtractionAgentResult
from models.consistency_result import ConsistencyResult
from models.province_detection_result import ProvinceDetectionResult
from models.rules_validation_result import RulesValidationResult

class WorkflowState(BaseModel):
    session_id: Optional[str] = None
    classify_result: Optional[ClassifyAgentResult] = None
    split_result: Optional[SplitAgentResult] = None
    extraction_result: Optional[ExtractionAgentResult] = None
    consistency_result: Optional[ConsistencyResult] = None
    province_detection_result: Optional[ProvinceDetectionResult] = None
    rules_validation_result: Optional[RulesValidationResult] = None
    # Add more agent results as needed
