from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RateBase(BaseModel):
    name: str
    unit: Optional[str] = None
    price: float = 0.0

class MaterialCreate(RateBase):
    spec: Optional[str] = None

class MaterialUpdate(MaterialCreate):
    pass

class MaterialResponse(MaterialCreate):
    id: int
    created_at: Optional[datetime] = None
    class Config:
        from_attributes = True

class RateCreate(RateBase):
    pass

class RateUpdate(RateBase):
    pass

class RateResponse(RateBase):
    id: int
    created_at: Optional[datetime] = None
    class Config:
        from_attributes = True
