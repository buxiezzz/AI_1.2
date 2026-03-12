"""
工具函数模块
- 图片/PDF 预处理
- Dify 响应解析
- 演示模式随机数据生成
- DataFrame -> Excel 字节转换
"""
import io
import random
import string
from typing import Optional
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
    "surface_treatment": ["surface_treatment", "表面处理", "surface", "finish"],
    "process":           ["process", "工序", "processing", "加工方式", "工艺"],
    "quantity":          ["quantity", "数量", "qty", "count"],
    "unit_price":        ["unit_price", "单价", "price", "unit_cost", "报价"],
    "total_price":       ["total_price", "小计", "total", "total_cost", "合计"],
    "confidence":        ["confidence", "置信度", "score", "certainty"],
    "notes":             ["notes", "备注", "remark", "comment", "说明"],
}


def parse_dify_response(raw: dict, filename: str = "") -> dict:
    """
    从 Dify 工作流原始输出字典中提取标准核价字段
    支持中英文键名兼容
    """
    def _get(aliases: list, default=None):
        for key in aliases:
            if key in raw:
                return raw[key]
        return default

    result = {"file_name": filename, "status": "✅ 成功"}

    for field, aliases in _FIELD_ALIASES.items():
        result[field] = _get(aliases, default=None)

    # 数值类型转换
    for num_field in ("quantity", "unit_price", "total_price", "confidence"):
        val = result.get(num_field)
        if val is not None:
            try:
                result[num_field] = float(str(val).replace(",", "").replace("元", "").strip())
            except (ValueError, TypeError):
                result[num_field] = None

    # 若没有小计，尝试自动计算
    if result.get("total_price") is None:
        qty = result.get("quantity") or 1
        price = result.get("unit_price")
        if price is not None:
            try:
                result["total_price"] = round(float(qty) * float(price), 2)
            except (TypeError, ValueError):
                pass

    return result


# ─────────────────────────────────────────────
# 演示模式：生成随机核价数据
# ─────────────────────────────────────────────

_DEMO_MATERIALS = ["45# 钢", "铝合金 6061", "不锈钢 304", "黄铜 H62", "ABS 塑料", "尼龙 PA66"]
_DEMO_SURFACES  = ["发黑", "镀锌", "阳极氧化", "喷粉", "无处理", "镀镍"]
_DEMO_PROCESSES = ["车削", "铣削", "磨削", "线切割", "激光切割", "冲压"]


def generate_demo_result(filename: str) -> dict:
    """演示模式：为单张图纸生成随机核价结果"""
    material = random.choice(_DEMO_MATERIALS)
    process  = random.choice(_DEMO_PROCESSES)
    surface  = random.choice(_DEMO_SURFACES)
    qty      = random.randint(1, 50)
    unit_p   = round(random.uniform(12.0, 880.0), 2)
    total_p  = round(unit_p * qty, 2)

    # 随机生成零件名
    part_suffix = "".join(random.choices(string.digits, k=4))
    part_name = f"零件-{part_suffix}"

    return {
        "file_name":         filename,
        "part_name":         part_name,
        "material":          material,
        "surface_treatment": surface,
        "process":           process,
        "quantity":          qty,
        "unit_price":        unit_p,
        "total_price":       total_p,
        "confidence":        round(random.uniform(0.75, 0.99), 2),
        "notes":             "演示数据（未连接 Dify API）",
        "status":            "✅ 成功（演示）",
        # 详细单件核价分项（演示用）
        "_detail": {
            "raw_material_cost": round(unit_p * 0.35, 2),
            "machining_cost":    round(unit_p * 0.40, 2),
            "surface_cost":      round(unit_p * 0.15, 2),
            "overhead":          round(unit_p * 0.10, 2),
            "material_spec":     f"{material}，硬度 HRC28-32",
            "tolerance":         f"±0.{random.randint(1,5):02d} mm",
            "roughness":         f"Ra {random.choice(['0.8','1.6','3.2'])} μm",
            "weight":            f"{round(random.uniform(0.05, 5.0), 3)} kg",
        }
    }


# ─────────────────────────────────────────────
# DataFrame 工具
# ─────────────────────────────────────────────

def results_to_dataframe(results: list[dict]) -> pd.DataFrame:
    """
    将核价结果列表转换为展示用 DataFrame
    只保留 BOM 列，去除内部字段（以 _ 开头）
    """
    from config import config
    public_cols = list(config.BOM_COLUMNS.keys())
    rows = []
    for r in results:
        row = {col: r.get(col, "") for col in public_cols}
        rows.append(row)
    df = pd.DataFrame(rows)
    df.rename(columns=config.BOM_COLUMNS, inplace=True)
    return df


def df_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "BOM核价汇总") -> bytes:
    """将 DataFrame 写入内存 Excel 文件并返回字节"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        # 自动调整列宽
        ws = writer.sheets[sheet_name]
        for col_cells in ws.columns:
            max_len = max(
                len(str(cell.value)) if cell.value else 0
                for cell in col_cells
            )
            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 40)
    return output.getvalue()
