from pydantic import BaseModel


class ProvinceDetectionResult(BaseModel):
    province: str
    confidence: float
    rationale: str
