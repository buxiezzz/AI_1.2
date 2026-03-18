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
import os
import uuid
from celery_app import celery_app
from tasks import analyze_drawing_task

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
    pages: str = "first"
):
    """
    触发异步图纸分析
    """
    filename = file.filename
    file_bytes = await file.read()
    
    # 1. 确保上传目录存在
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    
    # 2. 赋予唯一任务 ID，并将大文件写入本地磁盘。
    task_id = str(uuid.uuid4())
    ext = filename.split(".")[-1] if "." in filename else "dat"
    file_path = os.path.join(upload_dir, f"{task_id}.{ext}")
    
    with open(file_path, "wb") as f:
        f.write(file_bytes)
        
    # 3. 压入 Celery 队列进行异步计算
    # 🚀 并将当前 FastAPI 内存中的系统配置同步下发，保持跨进程配置一致
    analyze_drawing_task.apply_async(
        args=(file_path, filename, file.content_type, dpi, pages),
        kwargs={
            "demo_mode": settings.DEMO_MODE,
            "dify_base_url": settings.DIFY_BASE_URL,
            "dify_api_key": settings.DIFY_API_KEY
        },
        task_id=task_id
    )
    
    return {
        "status": "processing",
        "task_id": task_id,
        "message": "文件已排队解析，请等候..."
    }

@router.get("/status/{task_id}")
async def check_status(task_id: str):
    """
    查询异步算价任务状态与结果
    """
    from celery.result import AsyncResult
    res = AsyncResult(task_id, app=celery_app)
    
    if res.state == 'PENDING':
        return {"status": "processing", "message": "排队或解析中..."}
    elif res.state == 'FAILURE':
        return {"status": "failed", "detail": str(res.result)}
    elif res.state == 'SUCCESS':
        # tasks.py 会返回 {"status": "success", "result": {...}}
        output = res.result
        return output
    else:
        return {"status": "processing", "state": res.state}
