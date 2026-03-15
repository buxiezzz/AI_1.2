"""
工具函数模块
- 图片/PDF 预处理
- Dify 响应解析
- 演示模式随机数据生成
- DataFrame -> Excel 字节转换
"""
import io
import json
import random
import re
import string
from typing import Optional, Any
import pandas as pd


# ─────────────────────────────────────────────
# 文件处理工具
# ─────────────────────────────────────────────

def get_mime_type(filename: str) -> str:
    """根据文件名推断 MIME 类型"""
    ext = filename.lower().rsplit(".", 1)[-1]
    mime_map = {
        "pdf": "application/pdf",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "tiff": "image/tiff",
        "bmp": "image/bmp",
    }
    return mime_map.get(ext, "application/octet-stream")


def file_to_bytes(uploaded_file) -> bytes:
    """将 Streamlit UploadedFile 对象转为 bytes"""
    uploaded_file.seek(0)
    return uploaded_file.read()


# ─────────────────────────────────────────────
# Dify 响应解析
# ─────────────────────────────────────────────

# 核价字段提取优先级列表（兼容不同 Dify 工作流输出键名）
_FIELD_ALIASES = {
    "part_name":         ["part_name", "零件名称", "name", "part", "零件"],
    "material":          ["material", "材料", "material_name", "材质"],
    "surface_treatment": ["surface_treatment_type", "surface_treatment", "表面处理", "surface", "finish"],
    "process":           ["process", "工序", "processing", "加工方式", "工艺"],
    "quantity":          ["quantity", "数量", "qty", "count"],
    "unit_price":        ["unit_price", "单价", "price", "unit_cost", "报价"],
    "total_price":       ["total_price", "小计", "total", "total_cost", "合计"],
    "confidence":        ["confidence", "置信度", "score", "certainty"],
    "notes":             ["notes", "备注", "remark", "comment", "说明"],
}


def parse_dify_response(
    raw: Any, 
    filename: str = "", 
    lib_mat: list = None, 
    lib_mach: list = None, 
    lib_out: list = None, 
    rates: dict = None
) -> dict:
    """
    强大的 Dify 响应解析器 + 物理核价引擎 (支持维护库匹配)
    """
    if rates is None:
        rates = {"material": 6.0, "machining": 60.0, "surface": 2.0}

    data_to_search = {}

    def _flatten_data(source: Any):
        nonlocal data_to_search
        if isinstance(source, dict):
            for k, v in source.items():
                data_to_search[str(k).lower()] = v
                if isinstance(v, (dict, list)):
                    _flatten_data(v)
            if "result" in source and isinstance(source["result"], str):
                try:
                    s_clean = source["result"].replace("```json", "").replace("```", "").strip()
                    parsed = json.loads(s_clean)
                    _flatten_data(parsed)
                except: pass
            for wrapper in ["text", "result", "output", "data", "answer"]:
                if wrapper in source:
                    _flatten_data(source[wrapper])
        elif isinstance(source, str):
            s_clean = source.replace("```json", "").replace("```", "").strip()
            if (s_clean.startswith("{") and s_clean.endswith("}")) or \
               (s_clean.startswith("[") and s_clean.endswith("]")):
                try:
                    parsed = json.loads(s_clean)
                    _flatten_data(parsed)
                except: pass

    # 1. 深度打平数据源
    _flatten_data(raw)

    def _get(aliases: list, default=None):
        for key in aliases:
            if str(key).lower() in data_to_search:
                return data_to_search[str(key).lower()]
        return default

    result = {"file_name": filename, "status": "✅ 成功"}

    # 2. 基础字段提取
    for field, aliases in _FIELD_ALIASES.items():
        result[field] = _get(aliases, default=None)

    # 3. 智能补充：从备注提取信息
    notes = result.get("notes") or ""
    if notes:
        if result.get("weight") is None:
            weight_match = re.search(r'([0-9.]+)\s*kg', notes, re.I)
            if weight_match: result["weight"] = f"{weight_match.group(1)} kg"

    # ==========================================
    # 🚀 4. 核心算价引擎：多库匹配逻辑
    # ==========================================
    try:
        # A. 获取重量
        w_raw = _get(["weight_kg", "weight", "重量", "净重"], 0)
        weight_kg = float(str(w_raw).replace("kg", "").strip() or 0)
        
        # B. 获取材料单价 (库匹配)
        mat_name = str(result.get("material") or "").lower()
        mat_rate = float(rates.get("material", 6.0))
        if lib_mat:
            for m in lib_mat:
                m_name_lib = str(m.get("name") or "").lower()
                m_spec_lib = str(m.get("spec") or "").lower()
                if (m_name_lib and m_name_lib in mat_name) or (mat_name and mat_name in m_name_lib) or (m_spec_lib and m_spec_lib in mat_name):
                    mat_rate = float(m.get("price", mat_rate))
                    break

        # C. 计算加工费 (按工位独立单价匹配)
        h_raw = _get(["machining_hours", "hours", "加工工时", "工时", "machining_hours_dict"], 0)
        mach_total_cost = 0.0
        total_hours = 0.0
        base_mach_rate = float(rates.get("machining", 60.0))
        mach_breakdown = []  # 各工位明细

        if isinstance(h_raw, dict):
            for station, h_val in h_raw.items():
                # 过滤掉已在“外加工/表面处理费”中独立核算的项
                if any(x in str(station).lower() for x in ["表面处理", "surface treatment", "finish"]):
                    continue
                try:
                    h = float(h_val or 0)
                    total_hours += h
                    station_rate = base_mach_rate
                    if lib_mach:
                        for job in lib_mach:
                            if str(station).lower() in str(job.get("name")).lower():
                                station_rate = float(job.get("price", base_mach_rate))
                                break
                    cost = round(h * station_rate, 2)
                    mach_total_cost += cost
                    mach_breakdown.append({
                        "station": station,
                        "hours": h,
                        "rate": station_rate,
                        "cost": cost
                    })
                except: pass
        else:
            total_hours = float(str(h_raw or 0).replace("h", "").strip() or 0)
            mach_total_cost = total_hours * base_mach_rate
            if total_hours > 0:
                mach_breakdown.append({
                    "station": "综合加工",
                    "hours": total_hours,
                    "rate": base_mach_rate,
                    "cost": round(mach_total_cost, 2)
                })

        # D. 外加工/表面费 & 热处理 (库匹配)
        surf_cost_total = 0.0
        surf_breakdown = []
        
        # 1. 表面处理
        surf_name = str(_get(["surface_treatment_type", "surface_treatment", "表面处理"], "") or "").strip()
        if surf_name and surf_name.lower() not in ("无", "none", "nan"):
            surf_rate = float(rates.get("surface", 0.0))
            if lib_out:
                for out in lib_out:
                    out_name = str(out.get("name") or "").strip().lower()
                    if out_name and out_name == surf_name.lower():
                        surf_rate = float(out.get("price", surf_rate))
                        break
            surf_kg_raw = _get(["surface_treatment_kg", "surface_kg"], weight_kg)
            try: surf_weight = float(str(surf_kg_raw).replace("kg", "").strip() or weight_kg)
            except: surf_weight = weight_kg
            c_surf = round(surf_weight * surf_rate, 2)
            surf_cost_total += c_surf
            surf_breakdown.append({"name": surf_name, "rate": surf_rate, "kg": surf_weight, "cost": c_surf})

        # 2. 热处理
        heat_name = str(_get(["heat_treatment_type", "heat_treatment", "热处理"], "") or "").strip()
        if heat_name and heat_name.lower() not in ("无", "none", "nan"):
            heat_rate = float(rates.get("surface", 0.0))
            if lib_out:
                for out in lib_out:
                    out_name = str(out.get("name") or "").strip().lower()
                    if out_name and out_name == heat_name.lower():
                        heat_rate = float(out.get("price", heat_rate))
                        break
            heat_kg_raw = _get(["heat_treatment_kg", "heat_kg"], weight_kg)
            try: heat_weight = float(str(heat_kg_raw).replace("kg", "").strip() or weight_kg)
            except: heat_weight = weight_kg
            c_heat = round(heat_weight * heat_rate, 2)
            surf_cost_total += c_heat
            surf_breakdown.append({"name": heat_name, "rate": heat_rate, "kg": heat_weight, "cost": c_heat})

        # E. 开始最终核算
        raw_mat_c = round(weight_kg * mat_rate, 2)
        mach_c    = round(mach_total_cost, 2)
        surf_c    = round(surf_cost_total, 2)
        
        unit_price = round(raw_mat_c + mach_c + surf_c, 2)
        result["unit_price"] = unit_price
        
        # 计算总价 (小计)
        qty = result.get("quantity") or 1
        try:
            qty = float(str(qty).replace(",", "").strip())
        except:
            qty = 1
        result["total_price"] = round(unit_price * qty, 2)
        
        # 更新 _detail 用于 UI 显示
        result["_detail"] = {
            "raw_material_cost": raw_mat_c,
            "machining_cost":    mach_c,
            "surface_cost":      surf_c,
            "material_spec":     result.get("material", "未知材质"),
            "weight":            f"{weight_kg} kg",
            "hours":             f"{round(total_hours, 2)} h",
            "mat_rate":          f"{mat_rate} 元/kg",
            "surf_rate":         f"{surf_breakdown[0]['rate']} 元/kg" if surf_breakdown else "0.0 元/kg",
            "machining_breakdown": mach_breakdown,
            "surf_breakdown":    surf_breakdown,
        }
    except Exception as e:
        print(f"算价引擎执行出错: {e}")
        result["unit_price"] = result.get("unit_price") or 0
        if "_detail" not in result:
            result["_detail"] = {}

    # 5. 数体转换与清洗
    num_fields = ["quantity", "unit_price", "total_price", "confidence"]
    for f in num_fields:
        val = result.get(f)
        if val is not None:
            try:
                cleaned = str(val).replace(",", "").replace("元", "").replace("¥", "").strip()
                result[f] = float(cleaned)
            except: pass

    return result


def results_to_dataframe(results: list) -> pd.DataFrame:
    """将核价结果列表转为展示用的 DataFrame"""
    data = []
    for r in results:
        data.append({
            "状态": r.get("status", "未知"),
            "图纸名称": r.get("file_name", ""),
            "零件名称": r.get("part_name", ""),
            "材质": r.get("material", ""),
            "数量": r.get("quantity", 1),
            "单价(元)": r.get("unit_price", 0),
            "总价(元)": r.get("total_price", 0),
            "备注": r.get("notes", "")
        })
    return pd.DataFrame(data)


def df_to_excel_bytes(df: pd.DataFrame) -> bytes:
    """DataFrame 转 Excel 字节流"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="核价结果")
    return output.getvalue()


def generate_demo_result(filename: str) -> dict:
    """生成演示用的随机核价数据"""
    mat = random.choice(["Q235", "SUS304", "AL6061", "#45 Steel"])
    qty = random.randint(1, 50)
    # 单价在 50 - 500 之间
    u_price = round(random.uniform(50, 500), 2)
    t_price = round(u_price * qty, 2)
    
    return {
        "file_name": filename,
        "status": "✅ 成功 (演示)",
        "part_name": f"零件_{filename.split('.')[0]}",
        "material": mat,
        "surface_treatment": "本色",
        "process": "机加工",
        "quantity": qty,
        "unit_price": u_price,
        "total_price": t_price,
        "confidence": 0.95,
        "notes": "演示模式下自动生成的模拟数据",
        "_detail": {
            "raw_material_cost": round(u_price * 0.45, 2),
            "machining_cost":    round(u_price * 0.5, 2),
            "surface_cost":      round(u_price * 0.05, 2),
            "material_spec":     mat,
            "weight":            f"{random.uniform(0.5, 10.0):.2f} kg",
            "hours":             f"{random.uniform(0.2, 5.0):.1f} h",
            "mat_rate":          "25.0 元/kg",
            "surf_rate":         "5.0 元/kg",
        }
    }
