from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.session import get_db
from models.rate import Material, MachiningRate, OutsourceRate
from schemas.rate import MaterialCreate, MaterialResponse, RateCreate, RateResponse
from typing import List
from services.webhook import send_n8n_webhook

router = APIRouter()

# --- 导入/导出/模板辅助端点 (显式静态定义，防止截胡) ---
import io
import pandas as pd
from fastapi import UploadFile, File
from fastapi.responses import StreamingResponse

def _do_download_template(type_str: str):
    if type_str == "materials":
        headers = ["材料名称", "规格/牌号", "单位", "单价"]
    else:
        headers = ["项目名称", "单位", "单价"]
        
    df = pd.DataFrame(columns=headers)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={type_str}_template.xlsx"}
    )

def _do_export_excel(type_str: str, db: Session):
    if type_str == "materials":
        items = db.query(Material).all()
        data = [{"材料名称": i.name, "规格/牌号": i.spec, "单位": i.unit, "单价": i.price} for i in items]
    elif type_str == "machining":
        items = db.query(MachiningRate).all()
        data = [{"项目名称": i.name, "单位": i.unit, "单价": i.price} for i in items]
    else:
        items = db.query(OutsourceRate).all()
        data = [{"项目名称": i.name, "单位": i.unit, "单价": i.price} for i in items]
        
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={type_str}_export.xlsx"}
    )

async def _do_import_excel(type_str: str, file: UploadFile, db: Session):
    contents = await file.read()
    try:
        df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"解析Excel失败: {str(e)}")
        
    success_count = 0
    if type_str == "materials":
        for _, row in df.iterrows():
            name = str(row.get("材料名称") or "").strip()
            spec = str(row.get("规格/牌号") or "").strip()
            unit = str(row.get("单位") or "").strip()
            if not name or str(name).lower() == "nan": continue
            try: price = float(row.get("单价") or 0)
            except: price = 0.0
            
            db_item = db.query(Material).filter(Material.name == name, Material.spec == spec).first()
            if db_item:
                db_item.price = price
                db_item.unit = unit
            else:
                db.add(Material(name=name, spec=spec, unit=unit, price=price))
            success_count += 1
            
    elif type_str in ("machining", "outsource"):
        model = MachiningRate if type_str == "machining" else OutsourceRate
        for _, row in df.iterrows():
            name = str(row.get("项目名称") or "").strip()
            unit = str(row.get("单位") or "").strip()
            if not name or str(name).lower() == "nan": continue
            try: price = float(row.get("单价") or 0)
            except: price = 0.0
            
            db_item = db.query(model).filter(model.name == name).first()
            if db_item:
                db_item.price = price
                db_item.unit = unit
            else:
                db.add(model(name=name, unit=unit, price=price))
            success_count += 1
    db.commit()
    return {"success": True, "message": f"成功导入 {success_count} 条数据"}

# --- 静态路由声明 ---
@router.get("/materials/template")
def template_materials(): return _do_download_template("materials")

@router.get("/machining/template")
def template_machining(): return _do_download_template("machining")

@router.get("/outsource/template")
def template_outsource(): return _do_download_template("outsource")

@router.get("/materials/export")
def export_materials(db: Session = Depends(get_db)): return _do_export_excel("materials", db)

@router.get("/machining/export")
def export_machining(db: Session = Depends(get_db)): return _do_export_excel("machining", db)

@router.get("/outsource/export")
def export_outsource(db: Session = Depends(get_db)): return _do_export_excel("outsource", db)

@router.post("/materials/import")
async def import_materials(file: UploadFile = File(...), db: Session = Depends(get_db)): return await _do_import_excel("materials", file, db)

@router.post("/machining/import")
async def import_machining(file: UploadFile = File(...), db: Session = Depends(get_db)): return await _do_import_excel("machining", file, db)

@router.post("/outsource/import")
async def import_outsource(file: UploadFile = File(...), db: Session = Depends(get_db)): return await _do_import_excel("outsource", file, db)


# --- 材料库 (Materials) ---
@router.get("/materials", response_model=List[MaterialResponse])
def get_materials(db: Session = Depends(get_db)):
    return db.query(Material).all()

@router.post("/materials", response_model=MaterialResponse)
def create_material(item: MaterialCreate, db: Session = Depends(get_db)):
    db_item = Material(**item.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    send_n8n_webhook("create", "materials", db_item)
    return db_item

@router.put("/materials/{item_id}", response_model=MaterialResponse)
def update_material(item_id: int, item: MaterialCreate, db: Session = Depends(get_db)):
    db_item = db.query(Material).filter(Material.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Material not found")
    for k, v in item.dict().items():
        setattr(db_item, k, v)
    db.commit()
    send_n8n_webhook("update", "materials", db_item)
    return db_item

@router.delete("/materials/{item_id}")
def delete_material(item_id: int, db: Session = Depends(get_db)):
    db_item = db.query(Material).filter(Material.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Material not found")
    db.delete(db_item)
    db.commit()
    return {"success": True}

# --- 工时库 (Machining) ---
@router.get("/machining", response_model=List[RateResponse])
def get_machining(db: Session = Depends(get_db)):
    return db.query(MachiningRate).all()

@router.post("/machining", response_model=RateResponse)
def create_machining(item: RateCreate, db: Session = Depends(get_db)):
    db_item = MachiningRate(**item.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    send_n8n_webhook("create", "machining", db_item)
    return db_item

@router.put("/machining/{item_id}", response_model=RateResponse)
def update_machining(item_id: int, item: RateCreate, db: Session = Depends(get_db)):
    db_item = db.query(MachiningRate).filter(MachiningRate.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    for k, v in item.dict().items():
        setattr(db_item, k, v)
    db.commit()
    send_n8n_webhook("update", "machining", db_item)
    return db_item

@router.delete("/machining/{item_id}")
def delete_machining(item_id: int, db: Session = Depends(get_db)):
    db_item = db.query(MachiningRate).filter(MachiningRate.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(db_item)
    db.commit()
    return {"success": True}

# --- 外加工库 (Outsource) ---
@router.get("/outsource", response_model=List[RateResponse])
def get_outsource(db: Session = Depends(get_db)):
    return db.query(OutsourceRate).all()

@router.post("/outsource", response_model=RateResponse)
def create_outsource(item: RateCreate, db: Session = Depends(get_db)):
    db_item = OutsourceRate(**item.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    send_n8n_webhook("create", "outsource", db_item)
    return db_item

@router.put("/outsource/{item_id}", response_model=RateResponse)
def update_outsource(item_id: int, item: RateCreate, db: Session = Depends(get_db)):
    db_item = db.query(OutsourceRate).filter(OutsourceRate.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    for k, v in item.dict().items():
        setattr(db_item, k, v)
    db.commit()
    send_n8n_webhook("update", "outsource", db_item)
    return db_item

@router.delete("/outsource/{item_id}")
def delete_outsource(item_id: int, db: Session = Depends(get_db)):
    db_item = db.query(OutsourceRate).filter(OutsourceRate.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(db_item)
    db.commit()
    return {"success": True}

from fastapi import Body

@router.post("/batch_add")
def batch_add_rates(data: dict = Body(...), db: Session = Depends(get_db)):
    """
    批量添加缺失项到系统库中
    """
    mats = data.get("materials", [])
    machs = data.get("machining", [])
    outs = data.get("outsource", [])
    
    added_count = 0
    
    for m in mats:
        name = str(m.get("name") or "").strip()
        spec = str(m.get("spec") or "").strip()
        if not name: continue
        try: price = float(m.get("price") or 0)
        except: price = 0.0
        exists = db.query(Material).filter(Material.name == name, Material.spec == spec).first()
        if not exists:
            db.add(Material(name=name, spec=spec, unit="kg", price=price))
            added_count += 1
            
    for m in machs:
        name = str(m.get("name") or "").strip()
        if not name: continue
        try: price = float(m.get("price") or 0)
        except: price = 0.0
        exists = db.query(MachiningRate).filter(MachiningRate.name == name).first()
        if not exists:
            db.add(MachiningRate(name=name, unit="h", price=price))
            added_count += 1
            
    for m in outs:
        name = str(m.get("name") or "").strip()
        if not name: continue
        try: price = float(m.get("price") or 0)
        except: price = 0.0
        exists = db.query(OutsourceRate).filter(OutsourceRate.name == name).first()
        if not exists:
            db.add(OutsourceRate(name=name, unit="kg", price=price))
            added_count += 1
            
    try:
        db.commit()
        # 批量操作只在外抛新增了数据的才发通知
        if added_count > 0:
            send_n8n_webhook("batch", "all", {"mats": len(mats), "machs": len(machs), "outs": len(outs), "added": added_count})
        return {"success": True, "message": f"成功补充 {added_count} 项到系统库"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"写入失败: {str(e)}")

@router.post("/batch_delete")
def batch_delete_rates(data: dict = Body(...), db: Session = Depends(get_db)):
    """
    批量删除费率项
    """
    type_str = data.get("type")
    ids = data.get("ids", [])
    
    if not type_str or not ids:
        raise HTTPException(status_code=400, detail="缺少参数 type 或 ids")
        
    if type_str == "materials":
        model = Material
    elif type_str == "machining":
        model = MachiningRate
    elif type_str == "outsource":
        model = OutsourceRate
    else:
        raise HTTPException(status_code=400, detail="无效的数据类型")
        
    try:
        db.query(model).filter(model.id.in_(ids)).delete(synchronize_session=False)
        db.commit()
        send_n8n_webhook("delete_batch", type_str, {"ids": ids})
        return {"success": True, "message": f"成功删除 {len(ids)} 项"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

