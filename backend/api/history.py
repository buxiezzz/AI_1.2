from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.session import get_db
from models.history import PricingHistory
from schemas.history import PricingHistoryResponse
from typing import List

router = APIRouter()

@router.get("/", response_model=List[PricingHistoryResponse])
def get_history(limit: int = 100, db: Session = Depends(get_db)):
    return db.query(PricingHistory).order_by(PricingHistory.id.desc()).limit(limit).all()
