import os
import json
import asyncio
from celery_app import celery_app
from services.dify import dify_client
from services.pricing import parse_dify_response, generate_demo_result
from models.rate import Material, MachiningRate, OutsourceRate
from models.history import PricingHistory
from db.session import SessionLocal
from core.config import settings

@celery_app.task(name="backend.tasks.analyze_drawing_task")
def analyze_drawing_task(file_path: str, filename: str, content_type: str, dpi: int = 200, pages: str = "first", demo_mode: bool = None, dify_base_url: str = None, dify_api_key: str = None, **kwargs):
    """
    异步图纸分析任务
    :param file_path: 本地暂存的文件路径
    :param filename: 原始文件名
    :param content_type: 文件 MIME 类型
    :param dpi: 分辨率
    :param pages: PDF页数
    """
    if not os.path.exists(file_path):
        return {"status": "failed", "detail": f"文件未找到: {file_path}"}
    
    # 1. 读出暂存文件字节流
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    
    db = SessionLocal()
    result = {}
    
    # 🚀 局部覆盖配置，高度安全同步 FastAPI 跨进程上下文
    is_demo = demo_mode if demo_mode is not None else settings.DEMO_MODE
    
    try:
        if is_demo:
            print(f"📣 [AI_PRICE_DEMO] 演示模式已生效，本次核价完全跳过 Dify 外部 API 连接！(文件: {filename})")
            # 模拟耗时
            import time
            time.sleep(1.0)
            result = generate_demo_result(filename)
        else:
            # 2. 调用 Dify 分析
            # 🚀 根据动态传入的 credentials 实例化 DifyClient
            from services.dify import DifyClient
            active_client = DifyClient(api_key=dify_api_key, base_url=dify_base_url) if dify_api_key else dify_client
            
            raw_resp = active_client.analyze_drawing(
                file_bytes=file_bytes,
                filename=filename,
                mime_type=content_type,
                pdf_dpi=dpi,
                pdf_pages=pages
            )
            
            # 3. 解析结果 (复用原来接口逻辑)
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
            
        # 4. 写历史记录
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
            net_weight=str(detail.get("net_weight") or ""),
            machining_hours=str(mach_hours or ""),
            notes=str(result.get("notes") or ""),
            raw_json=json.dumps(result, ensure_ascii=False)
        )
        db.add(history_item)
        db.commit()
        db.refresh(history_item)
        result["id"] = history_item.id
        
        return {"status": "success", "result": result}
        
    except Exception as e:
        db.rollback()
        print(f"Celery 任务失败: {e}")
        return {"status": "failed", "detail": str(e)}
    finally:
        db.close()
        # 算完了，可选清理本地缓存文件
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"清理文件失败: {e}")
