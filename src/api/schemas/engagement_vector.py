from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EngagementVectorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    member_id: UUID
    date_calcul: datetime
    v_activity: float
    v_contribution: float
    v_learning: float
    v_consistency: float
    v_tenure: float
    penalty: float
    composite: float
    segment: str
    risk_pct: float


class SegmentCount(BaseModel):
    label: str
    count: int
