from fastapi import APIRouter, Depends, Body, HTTPException
from sqlalchemy.orm import Session
from db.session import get_db
from models.history import PricingHistory
from schemas.history import PricingHistoryResponse
from typing import List

router = APIRouter()

@router.get("/", response_model=List[PricingHistoryResponse])
def get_history(limit: int = 100, show_archived_only: bool = False, db: Session = Depends(get_db)):
    """获取核价历史，默认只看未归档项"""
    query = db.query(PricingHistory)
    if show_archived_only:
        query = query.filter(PricingHistory.archived == True)
    else:
        query = query.filter(PricingHistory.archived == False)
    return query.order_by(PricingHistory.id.desc()).limit(limit).all()

@router.post("/archive")
def archive_history(ids: List[int] = Body(...), db: Session = Depends(get_db)):
    """批量归档指定 ID 的核价记录"""
    if not ids:
        raise HTTPException(status_code=400, detail="未选择任何记录")
    
    try:
        db.query(PricingHistory).filter(PricingHistory.id.in_(ids)).update(
            {"archived": True}, 
            synchronize_session=False
        )
        db.commit()
        return {"status": "success", "message": f"成功归档 {len(ids)} 条记录"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"归档失败: {str(e)}")
