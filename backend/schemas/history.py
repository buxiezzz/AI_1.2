from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class PricingHistoryBase(BaseModel):
    file_name: Optional[str] = None
    part_name: Optional[str] = None
    material: Optional[str] = None
    surface_treatment: Optional[str] = None
    process: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    total_price: Optional[float] = None
    weight: Optional[str] = None
    machining_hours: Optional[str] = None
    notes: Optional[str] = None
    raw_json: Optional[str] = None
    archived: Optional[bool] = False

class PricingHistoryResponse(PricingHistoryBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True
