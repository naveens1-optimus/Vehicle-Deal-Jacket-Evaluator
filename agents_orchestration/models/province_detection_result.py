from pydantic import BaseModel


class ProvinceDetectionResult(BaseModel):
    country: str
    province: str
    confidence: float
    rationale: str
