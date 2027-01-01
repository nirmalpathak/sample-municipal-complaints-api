from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

CategoryType = Literal["water", "roads", "sanitation", "streetlights", "drainage", "other"]
ChannelType = Literal["helpline", "portal", "sms", "ward_desk"]
StatusType = Literal["open", "in_progress", "escalated", "resolved"]


class ComplaintCreate(BaseModel):
    tracking_code: str = Field(..., min_length=3, max_length=64, examples=["MUNI-2026-1042"])
    ward: str = Field(..., min_length=1, max_length=32, examples=["Ward-12"])
    category: CategoryType = "other"
    summary: str = Field(..., min_length=5, max_length=1000)
    channel: ChannelType = "helpline"
    priority: int = Field(default=3, ge=1, le=5)
    sla_hours: int = Field(default=48, ge=1, le=720)


class ComplaintUpdate(BaseModel):
    status: StatusType | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    summary: str | None = Field(default=None, min_length=5, max_length=1000)


class ComplaintRead(BaseModel):
    id: int
    tracking_code: str
    ward: str
    category: CategoryType
    summary: str
    channel: ChannelType
    priority: int
    status: StatusType
    sla_hours: int
    created_at: datetime
    resolved_at: datetime | None
    sla_breached: bool

    model_config = {"from_attributes": True}
