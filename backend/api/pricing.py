from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Body
from fastapi.responses import Response
from sqlalchemy.orm import Session
from db.session import get_db
from core.config import settings
from services.dify import dify_client
from services.pricing import parse_dify_response, generate_demo_result
from models.rate import Material, MachiningRate, OutsourceRate
from models.history import PricingHistory
import datetime
import json

router = APIRouter()

@router.post("/preview")
async def get_file_preview(file: UploadFile = File(...), dpi: int = 150):
    """提取上传文件的预览图（特指将 PDF 转为 PNG）"""
    filename = file.filename
    file_bytes = await file.read()
    
    from services.pdf import is_pdf, pdf_to_first_image
    if is_pdf(filename):
        try:
            page = pdf_to_first_image(file_bytes, filename, dpi=dpi)
            return Response(content=page["image_bytes"], media_type="image/png")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    else:
        # 图片直接返回
        return Response(content=file_bytes, media_type=file.content_type)

@router.post("/export_bom")
async def export_bom(results: list = Body(...)):
    """接收核价明细列表，转换为 Excel 并返回字节流"""
    import io
    import pandas as pd
    try:
        data = []
        for r in results:
            data.append({
                "状态": r.get("status", "未知"),
                "图纸/文件": r.get("file_name", ""),
                "零件名称": r.get("part_name", ""),
                "材质": r.get("material", ""),
                "数量": r.get("quantity", 1),
                "单价(元)": r.get("unit_price", 0),
                "总计(元)": r.get("total_price", 0),
                "备注": r.get("notes", "")
            })
        df = pd.DataFrame(data)
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="核价汇总BOM")
            
        return Response(
            content=output.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=BOM_Export.xlsx"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")

@router.post("/analyze")
async def analyze_drawing(
    file: UploadFile = File(...),
    dpi: int = 200,
    pages: str = "first",
    db: Session = Depends(get_db)
):
    filename = file.filename
    file_bytes = await file.read()
    
    if settings.DEMO_MODE:
        import asyncio
        await asyncio.sleep(0.6)
        result = generate_demo_result(filename)
    else:
        try:
            raw_resp = dify_client.analyze_drawing(
                file_bytes=file_bytes,
                filename=filename,
                mime_type=file.content_type,
                pdf_dpi=dpi,
                pdf_pages=pages
            )
            
            db_mats = db.query(Material).all()
            db_machs = db.query(MachiningRate).all()
            db_outs = db.query(OutsourceRate).all()
            lib_mat = [{"name": m.name, "spec": m.spec, "price": m.price} for m in db_mats]
            lib_mach = [{"name": m.name, "price": m.price} for m in db_machs]
            lib_out = [{"name": m.name, "price": m.price} for m in db_outs]
            
            rates_cfg = {"material": 6.0, "machining": 60.0, "surface": 2.0}
            result = parse_dify_response(
                raw_resp, filename,
                lib_mat=lib_mat, lib_mach=lib_mach, lib_out=lib_out,
                rates=rates_cfg
            )
            result["_raw_response"] = raw_resp
            
        except Exception as e:
             raise HTTPException(status_code=500, detail=str(e))

    try:
        qty = result.get("quantity") or 1
        detail = result.get("_detail", {})
        mach_hours = detail.get("hours")
        weight = detail.get("weight")
        
        history_item = PricingHistory(
            file_name=filename,
            part_name=str(result.get("part_name") or ""),
            material=str(result.get("material") or ""),
            surface_treatment=str(result.get("surface_treatment") or ""),
            process=str(result.get("process") or ""),
            quantity=float(qty),
            unit_price=float(result.get("unit_price") or 0),
            total_price=float(result.get("total_price") or 0),
            weight=str(weight or ""),
            machining_hours=str(mach_hours or ""),
            notes=str(result.get("notes") or ""),
            raw_json=json.dumps(result, ensure_ascii=False)
        )
        db.add(history_item)
        db.commit()
        db.refresh(history_item)
        result["id"] = history_item.id
    except Exception as db_err:
        print(f"Failed to save history: {db_err}")

    return result
