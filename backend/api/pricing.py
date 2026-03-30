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

@router.post("/export_details")
async def export_details(results: list = Body(...)):
    """接收核价明细列表，生成“一零件一横行”的平铺式深度核价表 (仿照用户图片样式)"""
    import io
    import pandas as pd
    try:
        # 1. 扫描所有结果，获取所有出现过的加工工序名称，保持出现顺序
        all_stations = []
        for r in results:
            detail = r.get("_detail")
            if not isinstance(detail, dict): detail = r
            mach_breakdown = detail.get("machining_breakdown") or []
            if isinstance(mach_breakdown, list):
                for m in mach_breakdown:
                    if isinstance(m, dict) and m.get("station"):
                        st_name = m["station"]
                        if st_name not in all_stations:
                            all_stations.append(st_name)
        
        # 2. 构建平铺数据行
        rows = []
        for r in results:
            filename = r.get("file_name", "")
            partname = r.get("part_name", "")
            material = r.get("material", "")
            quantity = r.get("quantity", 1)
            
            detail = r.get("_detail")
            if not isinstance(detail, dict): detail = r
            
            # --- 基础与材料信息与容错逻辑 ---
            gw_raw = str(detail.get("weight", "")).replace("kg", "").strip()
            if gw_raw in ("None", "nan", ""): gw_raw = "0"
            
            nw_raw = str(detail.get("net_weight", "")).replace("kg", "").strip()
            util_raw = str(detail.get("utilization_rate", "90%")).replace("%", "").strip()
            
            # 补齐逻辑（针对缺少净重的旧数据）
            if nw_raw in ("None", "nan", ""):
                try:
                    g_val = float(gw_raw)
                    u_val = float(util_raw) / 100.0 if float(util_raw) > 1 else float(util_raw)
                    nw_raw = str(round(g_val * u_val, 2))
                except:
                    nw_raw = gw_raw

            row = {
                "图号/文件名": filename,
                "零件名称": partname,
                "材质类型": detail.get("material_spec", material),
                "数量": quantity,
                "表面处理": r.get("surface_treatment", "") or detail.get("surface_treatment", ""),
                "材料比": f"{util_raw}%" if "%" not in str(detail.get("utilization_rate","")) else detail.get("utilization_rate"), 
                "毛重(KG)": gw_raw,
                "净重(KG)": nw_raw,
                "材料单价(元/kg)": str(detail.get("mat_rate", "")).replace("元/kg", "").strip(),
                "材料费用": detail.get("raw_material_cost", 0),
            }
            
            # --- 填充动态加工工序列 ---
            for st in all_stations:
                row[st] = 0 # 缺失则补 0
            
            mach_breakdown = detail.get("machining_breakdown") or []
            if isinstance(mach_breakdown, list):
                for m in mach_breakdown:
                    if isinstance(m, dict) and m.get("station"):
                        row[m["station"]] = m.get("cost", 0)
            
            # --- 填充汇总项 ---
            # 尝试从 surf_breakdown 提取热处理费（如果有）
            heat_treat_cost = 0
            surf_breakdown = detail.get("surf_breakdown") or []
            if isinstance(surf_breakdown, list):
                for s in surf_breakdown:
                    if isinstance(s, dict) and ("热处理" in s.get("name", "") or "淬火" in s.get("name", "")):
                        heat_treat_cost += s.get("cost", 0)

            row.update({
                "钣金费": detail.get("sheet_metal_cost", 0),
                "特殊工序费": detail.get("special_process_cost", 0),
                "加工费汇总": detail.get("machining_cost", 0),
                "热处理费": heat_treat_cost,
                "表面处理费": detail.get("surface_cost", 0) - heat_treat_cost if heat_treat_cost > 0 else detail.get("surface_cost", 0),
                "合计单价": r.get("unit_price", 0),
                "总价金额": r.get("total_price", 0),
                "备注": r.get("notes", "")
            })
            
            rows.append(row)

        # 3. 确定最终列顺序
        base_cols = ["图号/文件名", "零件名称", "材质类型", "数量", "表面处理", "材料比", "毛重(KG)", "净重(KG)", "材料单价(元/kg)", "材料费用"]
        summary_cols = ["钣金费", "特殊工序费", "加工费汇总", "热处理费", "表面处理费", "合计单价", "总价金额", "备注"]
        final_cols = base_cols + all_stations + summary_cols

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.reindex(columns=final_cols)

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="核价明细表")
            
        return Response(
            content=output.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=Deep_Pricing_Report.xlsx"}
        )
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"图片样式导出失败: {str(e)}")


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

@router.post("/recalculate")
async def recalculate(data: dict = Body(...)):
    """
    不经过 AI，仅根据传入的明细（包含 _detail，且可能已被用户修正）重新计算价格。
    """
    try:
        detail = data.get("_detail", {})
        if not detail:
            raise HTTPException(status_code=400, detail="缺少 _detail 明细数据")

        # 1. 提取数量和重量
        qty = float(data.get("quantity") or 1)
        weight_str = str(detail.get("weight") or "0").replace("kg", "").strip()
        weight_kg = float(weight_str or 0)
        
        # 2. 提取并计算材料费
        mat_rate_str = str(detail.get("mat_rate") or "0").replace("元/kg", "").strip()
        mat_rate = float(mat_rate_str or 0)
        raw_mat_c = round(weight_kg * mat_rate, 2)
        
        # 3. 计算加工费明细及合计
        mach_breakdown = detail.get("machining_breakdown", [])
        mach_total_cost = 0.0
        total_hours = 0.0
        for item in mach_breakdown:
            try:
                h = float(item.get("hours") or 0)
                r = float(item.get("rate") or 0)
                c = round(h * r, 2)
                item["cost"] = c
                mach_total_cost += c
                total_hours += h
            except: pass
        mach_c = round(mach_total_cost, 2)
        
        # 4. 计算外加工/表饰费及合计
        surf_breakdown = detail.get("surf_breakdown", [])
        surf_cost_total = 0.0
        for item in surf_breakdown:
            try:
                kg = float(item.get("kg") or weight_kg)
                r = float(item.get("rate") or 0)
                c = round(kg * r, 2)
                item["cost"] = c
                surf_cost_total += c
            except: pass
        surf_c = round(surf_cost_total, 2)
        
        # 4.5 提取钣金费和特殊工序费（人工修正重算）
        sheet_metal_c  = float(detail.get("sheet_metal_cost") or 0.0)
        special_proc_c = float(detail.get("special_process_cost") or 0.0)
        
        # 5. 单价及总价汇总
        unit_price = round(raw_mat_c + mach_c + surf_c + sheet_metal_c + special_proc_c, 2)

        total_price = round(unit_price * qty, 2)
        
        # 6. 覆盖并写回 data 字典结构
        data["unit_price"] = unit_price
        data["total_price"] = total_price
        data["quantity"] = int(qty)
        
        detail["raw_material_cost"] = raw_mat_c
        detail["machining_cost"] = mach_c
        detail["surface_cost"] = surf_c
        detail["weight"] = f"{weight_kg} kg"
        detail["hours"] = f"{round(total_hours, 2)} h"
        detail["mat_rate"] = f"{mat_rate} 元/kg"
        if surf_breakdown:
            detail["surf_rate"] = f"{surf_breakdown[0]['rate']} 元/kg"
            
        data["_detail"] = detail
        return {"status": "success", "result": data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重新核算系统异常: {str(e)}")
