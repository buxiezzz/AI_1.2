import time
import random
import re
import json
from typing import Any, List, Dict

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
    "heat_treatment":    ["heat_treatment_type", "heat_treatment", "热处理", "heat", "quenching", "淬火", "调质"],
    "sheet_metal_cost":  ["sheet_metal_cost", "钣金费", "钣金", "sheet_metal"],
    "special_process_cost": ["special_process_cost", "特殊工序费", "特殊工序", "special_process"],
    "gross_weight":      ["gross_weight", "毛重", "total_weight", "weight", "估算重量"],
    "net_weight":        ["net_weight", "净重", "finished_weight", "零件重量"],
    "utilization":       ["utilization_rate", "material_ratio", "利用率", "材料比", "出材率"],
}

def parse_dify_response(
    raw: Any, 
    filename: str = "", 
    lib_mat: list = None, 
    lib_mach: list = None, 
    lib_out: list = None, 
    rates: dict = None
) -> dict:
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

    _flatten_data(raw)

    def _get(aliases: list, default=None):
        for key in aliases:
            if str(key).lower() in data_to_search:
                return data_to_search[str(key).lower()]
        return default

    result = {"file_name": filename, "status": "✅ 成功"}

    for field, aliases in _FIELD_ALIASES.items():
        result[field] = _get(aliases, default=None)

    notes = result.get("notes") or ""
    if notes:
        if result.get("weight") is None:
            weight_match = re.search(r'([0-9.]+)\s*kg', notes, re.I)
            if weight_match: result["weight"] = f"{weight_match.group(1)} kg"

    try:
        missing_items = {"materials": [], "machining": [], "outsource": []}

        w_raw = _get(["raw_weight_kg", "weight_kg", "weight", "重量", "净重"], 0)
        weight_kg = float(str(w_raw).replace("kg", "").strip() or 0)
        
        mat_name = str(result.get("material") or "").lower()
        mat_rate = float(rates.get("material", 6.0))
        mat_found = False
        if lib_mat:
            for m in lib_mat:
                m_name_lib = str(m.get("name") or "").lower()
                m_spec_lib = str(m.get("spec") or "").lower()
                if (m_name_lib and m_name_lib in mat_name) or (mat_name and mat_name in m_name_lib) or (m_spec_lib and m_spec_lib in mat_name):
                    mat_rate = float(m.get("price", mat_rate))
                    mat_found = True
                    break
        if not mat_found and result.get("material"):
            missing_items["materials"].append({
                "name": result.get("material"),
                "spec": "",
                "price": mat_rate
            })

        h_raw = _get(["machining_hours", "hours", "加工工时", "工时", "machining_hours_dict"], 0)
        mach_total_cost = 0.0
        total_hours = 0.0
        base_mach_rate = float(rates.get("machining", 60.0))
        mach_breakdown = []

        if isinstance(h_raw, dict):
            for station, h_val in h_raw.items():
                if any(x in str(station).lower() for x in ["表面处理", "surface treatment", "finish", "热处理", "heat treatment", "淬火", "调质", "渗碳"]):
                    continue
                try:
                    h = float(h_val or 0)
                    total_hours += h
                    station_rate = base_mach_rate
                    mach_found = False
                    if lib_mach:
                        for job in lib_mach:
                            if str(station).lower() in str(job.get("name")).lower():
                                station_rate = float(job.get("price", base_mach_rate))
                                mach_found = True
                                break
                    if not mach_found:
                        missing_items["machining"].append({
                            "name": station,
                            "price": base_mach_rate
                        })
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

        surf_cost_total = 0.0
        surf_breakdown = []
        
        surf_name = str(result.get("surface_treatment") or "").strip()
        if surf_name and surf_name.lower() not in ("无", "none", "nan"):
            surf_rate = float(rates.get("surface", 0.0))
            surf_found = False
            if lib_out:
                for out in lib_out:
                    out_name = str(out.get("name") or "").strip().lower()
                    if out_name and out_name == surf_name.lower():
                        surf_rate = float(out.get("price", surf_rate))
                        surf_found = True
                        break
            if not surf_found:
                missing_items["outsource"].append({
                    "name": surf_name,
                    "price": surf_rate
                })
            surf_kg_raw = _get(["surface_treatment_kg", "surface_kg"], weight_kg)
            try: surf_weight = float(str(surf_kg_raw).replace("kg", "").strip() or weight_kg)
            except: surf_weight = weight_kg
            c_surf = round(surf_weight * surf_rate, 2)
            surf_cost_total += c_surf
            surf_breakdown.append({"name": surf_name, "rate": surf_rate, "kg": surf_weight, "cost": c_surf})

        heat_name = str(result.get("heat_treatment") or "").strip()
        if heat_name and heat_name.lower() not in ("无", "none", "nan", ""):
            heat_rate = float(rates.get("surface", 0.0))
            heat_found = False
            if lib_out:
                for out in lib_out:
                    out_name = str(out.get("name") or "").strip().lower()
                    if out_name and out_name == heat_name.lower():
                        heat_rate = float(out.get("price", heat_rate))
                        heat_found = True
                        break
            if not heat_found:
                missing_items["outsource"].append({
                    "name": heat_name,
                    "price": heat_rate
                })
            heat_kg_raw = _get(["heat_treatment_kg", "heat_kg", "热处理重量"], weight_kg)
            try: heat_weight = float(str(heat_kg_raw).replace("kg", "").strip() or weight_kg)
            except: heat_weight = weight_kg
            c_heat = round(heat_weight * heat_rate, 2)
            surf_cost_total += c_heat
            surf_breakdown.append({"name": heat_name, "rate": heat_rate, "kg": heat_weight, "cost": c_heat})

        raw_mat_c = round(weight_kg * mat_rate, 2)
        mach_c    = round(mach_total_cost, 2)
        surf_c    = round(surf_cost_total, 2)
        
        # 提取钣金与特殊工序费（含税）
        sheet_metal_c  = float(_get(["sheet_metal_cost", "钣金费", "钣金"], 0.0) or 0.0)
        special_proc_c = float(_get(["special_process_cost", "特殊工序费", "特殊工序"], 0.0) or 0.0)
        
        unit_price = round(raw_mat_c + mach_c + surf_c + sheet_metal_c + special_proc_c, 2)
        result["unit_price"] = unit_price
        
        qty = result.get("quantity") or 1
        try: qty = float(str(qty).replace(",", "").strip())
        except: qty = 1
        result["total_price"] = round(unit_price * qty, 2)
        
        # 优先从 Dify 原始字段提取毛重、净重与利用率
        gross_w = _get(_FIELD_ALIASES["gross_weight"], weight_kg)
        net_w   = _get(_FIELD_ALIASES["net_weight"], None)
        util    = _get(_FIELD_ALIASES["utilization"], None)
        
        # 格式化处理
        try: 
            gw = float(str(gross_w).replace("kg", "").strip())
        except: gw = weight_kg
        
        try:
            if util:
                ur = float(str(util).replace("%", "").strip())
                if ur > 1: ur /= 100.0
            else: ur = 1.0 # 如果没传比例，默认 1.0
        except: ur = 1.0

        try:
            if net_w:
                nw = float(str(net_w).replace("kg", "").strip())
            else:
                nw = round(gw * ur, 2) if ur < 1.0 else gw
        except: 
            nw = gw

        # 如果 Dify 没传比例但传了两个不同的重量，反推比例
        if not util and gw > 0 and nw > 0 and nw != gw:
            ur = round(nw / gw, 2)

        result["_detail"] = {
            "raw_material_cost": raw_mat_c,
            "machining_cost":    mach_c,
            "surface_cost":      surf_c,
            "sheet_metal_cost":  sheet_metal_c,
            "special_process_cost": special_proc_c,
            "material_spec":     result.get("material", "未知材质"),
            "weight":            f"{gw} kg",
            "net_weight":        f"{nw} kg",
            "utilization_rate":  f"{round(ur*100, 1)}%",
            "hours":             f"{round(total_hours, 2)} h",
            "mat_rate":          f"{mat_rate} 元/kg",
            "surf_rate":         f"{surf_breakdown[0]['rate']} 元/kg" if surf_breakdown else "0.0 元/kg",
            "machining_breakdown": mach_breakdown,
            "surf_breakdown":    surf_breakdown,
        }
        result["missing_items"] = missing_items

    except Exception as e:
        print(f"算价引擎执行出错: {e}")
        result["unit_price"] = result.get("unit_price") or 0
        if "_detail" not in result: result["_detail"] = {}

    num_fields = ["quantity", "unit_price", "total_price", "confidence"]
    for f in num_fields:
        val = result.get(f)
        if val is not None:
            try: result[f] = float(str(val).replace(",", "").replace("元", "").replace("¥", "").strip())
            except: pass

    return result

def generate_demo_result(filename: str) -> dict:
    mat = random.choice(["Q235", "SUS304", "AL6061", "#45 Steel"])
    qty = random.randint(1, 10)
    u_price = round(random.uniform(50, 500), 2)
    return {
        "file_name": filename,
        "status": "✅ 成功 (演示)",
        "part_name": f"零件_{filename.split('.')[0]}",
        "material": mat,
        "surface_treatment": "本色",
        "process": "机加工",
        "quantity": qty,
        "unit_price": u_price,
        "total_price": round(u_price * qty, 2),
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
        },
        "missing_items": {
            "materials": [{ "name": "演示材质_Ti-6Al-4V", "spec": "", "price": 180.0 }],
            "machining": [{ "name": "演示工序_电火花穿孔", "price": 120.0 }],
            "outsource": [{ "name": "演示外协_阳极硬化", "price": 30.0 }]
        }
    }
