"""
公共组件与辅助逻辑模块
- 包含从 app.py 提取的跨页面复用 UI 视图
- 包含算价过程、Dify API 交互入口
- 包含费率库通用增删改查视图
"""
import io
import time
import base64
from pathlib import Path

import streamlit as st
import pandas as pd
from PIL import Image

from config import config
from utils import (
    get_mime_type,
    file_to_bytes,
    generate_demo_result,
    parse_dify_response,
    results_to_dataframe,
    df_to_excel_bytes,
)
import database as db


# ─────────────────────────────────────────────
# 常量与默认数据
# ─────────────────────────────────────────────
DEFAULT_MATERIALS = [
    {"name": "45号钢",  "spec": "Q235-A",   "unit": "kg", "price": 6.0},
    {"name": "铝合金",  "spec": "6061-T6",  "unit": "kg", "price": 28.0},
    {"name": "不锈钢",  "spec": "304SS",    "unit": "kg", "price": 22.0},
    {"name": "黄铜",    "spec": "H59",      "unit": "kg", "price": 55.0},
]
DEFAULT_MACHINING = [
    {"name": "车床",     "unit": "小时", "price": 60.0},
    {"name": "铣床",     "unit": "小时", "price": 70.0},
    {"name": "数控加工", "unit": "小时", "price": 120.0},
    {"name": "线切割",   "unit": "小时", "price": 130.0},
    {"name": "电火花",   "unit": "小时", "price": 90.0},
    {"name": "钻床",     "unit": "小时", "price": 40.0},
]
DEFAULT_OUTSOURCE = [
    {"name": "发黑",   "unit": "kg", "price": 3.0},
    {"name": "镀铬",   "unit": "kg", "price": 5.0},
    {"name": "发蓝",   "unit": "kg", "price": 8.0},
    {"name": "喷漆",   "unit": "kg", "price": 15.0},
    {"name": "热处理", "unit": "kg", "price": 12.0},
]


# ─────────────────────────────────────────────
# 辅助函数与回调
# ─────────────────────────────────────────────
def on_btn_click_reset_cache(cache_keys: list):
    """按钮点击回调：手动清除 session_state 中的缓存键"""
    for k in cache_keys:
        if k in st.session_state:
            del st.session_state[k]


def get_dify_client():
    """根据当前设置返回 DifyClient 实例"""
    from dify_client import DifyClient
    cfg = st.session_state.get("dify_config", {})
    return DifyClient(
        api_key=cfg.get("api_key", config.DIFY_API_KEY),
        base_url=cfg.get("base_url", config.DIFY_BASE_URL),
        timeout=cfg.get("timeout", config.API_TIMEOUT),
    )


def process_single_file(uploaded_file, demo_mode: bool) -> dict:
    """处理单张图纸：PDF 自动转图片 -> 调用 Dify API 或演示模式"""
    filename = uploaded_file.name
    if demo_mode:
        time.sleep(0.6)  # 模拟延迟
        return generate_demo_result(filename)
    else:
        try:
            from pdf_converter import is_pdf
            pdf_cfg = st.session_state.get("pdf_config", {"dpi": 200, "pages": "first"})
            client = get_dify_client()
            file_bytes = file_to_bytes(uploaded_file)
            mime = get_mime_type(filename)
            raw = client.analyze_drawing(
                file_bytes, filename, mime,
                pdf_dpi=pdf_cfg.get("dpi", 200),
                pdf_pages=pdf_cfg.get("pages", "first"),
            )
            rates_cfg = st.session_state.get("rates_config", {})
            result = parse_dify_response(
                raw, filename, 
                lib_mat=st.session_state.get("lib_materials"),
                lib_mach=st.session_state.get("lib_machining"),
                lib_out=st.session_state.get("lib_outsource"),
                rates=rates_cfg
            )
            result["_raw_response"] = raw
            db.save_pricing_record(result)
            return result
        except Exception as e:
            return {
                "file_name": filename,
                "status": "❌ 失败",
                "notes": str(e),
                "part_name": None,
                "material": None,
                "surface_treatment": None,
                "process": None,
                "quantity": None,
                "unit_price": None,
                "total_price": None,
                "confidence": None,
            }


def render_file_preview(uploaded_file):
    """渲染图纸预览：PDF 自动渲染首页为图片，图片直接显示"""
    fname = uploaded_file.name
    if fname.lower().endswith(".pdf"):
        try:
            from pdf_converter import pdf_to_first_image
            pdf_cfg = st.session_state.get("pdf_config", {"dpi": 150})
            uploaded_file.seek(0)
            pdf_bytes = uploaded_file.read()
            page_info = pdf_to_first_image(pdf_bytes, fname, dpi=pdf_cfg.get("dpi", 150))
            img = Image.open(io.BytesIO(page_info["image_bytes"]))
            st.image(img, caption=f"PDF 第 1 页预览 | {fname}", use_container_width=True)
        except ImportError:
            st.info(f"📄 PDF 图纸：{fname}\n\n（安装 PyMuPDF 后可显示预览）")
        except Exception as ex:
            st.warning(f"PDF 预览失败：{ex}")
    else:
        try:
            uploaded_file.seek(0)
            img = Image.open(uploaded_file)
            st.image(img, caption=uploaded_file.name, use_container_width=True)
        except Exception:
            st.warning("预览失败，请确认文件格式")


def render_detail_card(result: dict):
    """渲染单件核价详细卡片"""
    fname      = result.get("file_name", "-")
    part_name  = result.get("part_name",  "未识别")
    material   = result.get("material",   "未识别")
    surface    = result.get("surface_treatment", "无")
    process    = result.get("process",    "未识别")
    qty        = result.get("quantity",   1)
    unit_p     = result.get("unit_price")
    total_p    = result.get("total_price")
    confidence = result.get("confidence")
    notes      = result.get("notes",      "")
    detail     = result.get("_detail",    {})
    status     = result.get("status",     "")

    if "❌" in str(status):
        st.markdown(f'<div class="badge-error">{status}</div>', unsafe_allow_html=True)
        st.error(f"错误信息：{notes}")
        return

    col_name, col_conf = st.columns([3, 1])
    with col_name:
        st.markdown(f"### 🔩 {part_name}")
        st.caption(f"图纸文件：{fname}")
    with col_conf:
        if confidence is not None:
            conf_pct = int(float(confidence) * 100) if float(confidence) <= 1 else int(confidence)
            st.metric("AI 置信度", f"{conf_pct}%")

    st.markdown("---")

    price_text = f"¥ {unit_p:,.2f}" if unit_p is not None else "¥ --"
    total_text = f"¥ {total_p:,.2f}" if total_p is not None else "¥ --"
    qty_text   = int(qty) if qty else 1

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">零件单价</div><div class="price-highlight">{price_text}</div></div>""", unsafe_allow_html=True)
    with m2:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">数量</div><div class="metric-value">{qty_text} <span style="font-size:0.85rem; font-weight:400; color:#64748B;">件</span></div></div>""", unsafe_allow_html=True)
    with m3:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">小计金额</div><div class="metric-value" style="font-size:1.4rem">{total_text}</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("""<div class="detail-card"><div class="detail-card-title">💰 费用分项明细</div>""", unsafe_allow_html=True)

    # 材料费
    mat_cost = detail.get("raw_material_cost", 0) or 0
    mat_spec = detail.get("material_spec") or material or "-"
    weight   = detail.get("weight") or "-"
    mat_rate = detail.get("mat_rate") or "-"

    st.markdown(f"""
    <div class="detail-row" style="display: flex; justify-content: space-between; background:#f0f9ff; border-radius:6px; padding:6px 12px; margin-bottom:6px;">
        <span class="detail-key" style="font-weight:600; font-size:1.0em;">📦 材料费</span>
        <span class="detail-val" style="font-weight:600; color:#0369A1; font-size:1.0em;">¥ {mat_cost:,.2f}</span>
    </div>
    <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
        <span class="detail-key">材质</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{mat_spec}</span>
    </div>
    <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
        <span class="detail-key">重量</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{weight}</span>
    </div>
    <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
        <span class="detail-key">材料单价</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{mat_rate}</span>
    </div>
    """, unsafe_allow_html=True)

    # 加工费
    mach_cost = detail.get("machining_cost", 0) or 0
    hours     = detail.get("hours") or "-"

    st.markdown(f"""
    <div class="detail-row" style="display: flex; justify-content: space-between; background:#fff7ed; border-radius:6px; padding:6px 12px; margin-bottom:6px; margin-top:10px;">
        <span class="detail-key" style="font-weight:600; font-size:1.0em;">⚙️ 加工费</span>
        <span class="detail-val" style="font-weight:600; color:#C2410C; font-size:1.0em;">¥ {mach_cost:,.2f}</span>
    </div>
    <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
        <span class="detail-key">总工时</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{hours}</span>
    </div>
    """, unsafe_allow_html=True)

    mach_breakdown = detail.get("machining_breakdown")
    if mach_breakdown and isinstance(mach_breakdown, list):
        for mb in mach_breakdown:
            st.markdown(f"""
            <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:42px; padding-right:12px; margin-bottom:3px; font-size:0.88rem; color:#64748B;">
                <span class="detail-key">• {mb.get('station', '-')}</span>
                <span class="detail-val">{mb.get('hours', 0)}h × ¥{mb.get('rate', 0)}/h = <span style="font-weight:500; color:#1E293B;">¥{mb.get('cost', 0):,.2f}</span></span>
            </div>
            """, unsafe_allow_html=True)

    # 外加工
    surf_cost = detail.get("surface_cost", 0) or 0

    st.markdown(f"""
    <div class="detail-row" style="display: flex; justify-content: space-between; background:#fef3f2; border-radius:6px; padding:6px 12px; margin-bottom:6px; margin-top:10px;">
        <span class="detail-key" style="font-weight:600; font-size:1.0em;">🎨 外加工/表面处理/热处理费</span>
        <span class="detail-val" style="font-weight:600; color:#B91C1C; font-size:1.0em;">¥ {surf_cost:,.2f}</span>
    </div>
    """, unsafe_allow_html=True)

    surf_breakdown = detail.get("surf_breakdown", [])
    if surf_breakdown:
        for b in surf_breakdown:
            st.markdown(f"""
            <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
                <span class="detail-key">• {b.get('name', '-')}</span>
                <span class="detail-val">{b.get('kg', 0)}kg × ¥{b.get('rate', 0)}/kg = <span style="font-weight:500; color:#1E293B;">¥{b.get('cost', 0):,.2f}</span></span>
            </div>
            """, unsafe_allow_html=True)
    else:
        surf_rate = detail.get("surf_rate") or "-"
        st.markdown(f"""
        <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
            <span class="detail-key">表面处理</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{surface or '-'}</span>
        </div>
        <div class="detail-row" style="display: flex; justify-content: space-between; padding-left:32px; padding-right:12px; margin-bottom:4px; font-size:0.92rem; color:#475569;">
            <span class="detail-key">表面单价</span><span class="detail-val" style="color:#1E293B; font-weight:500;">{surf_rate}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    if notes and "演示" not in str(notes):
        st.caption(f"📝 备注：{notes}")

    raw_resp = result.get("_raw_response")
    if raw_resp:
        with st.expander("🛠️ Dify 原始响应数据 (调试用)"):
            st.json(raw_resp)


def export_detail_excel(result: dict) -> bytes:
    """将单件核价的详细费用明细导出为 Excel 字节流"""
    detail = result.get("_detail", {})
    rows = []

    rows.append({"分类": "基础信息", "项目": "零件名称", "参数": result.get("part_name", "-"), "金额(元)": ""})
    rows.append({"分类": "基础信息", "项目": "图纸文件", "参数": result.get("file_name", "-"), "金额(元)": ""})
    rows.append({"分类": "基础信息", "项目": "数量", "参数": result.get("quantity", 1), "金额(元)": ""})
    rows.append({"分类": "", "项目": "", "参数": "", "金额(元)": ""})

    # 材料费
    rows.append({"分类": "📦 材料费", "项目": "材质", "参数": detail.get("material_spec", "-"), "金额(元)": ""})
    rows.append({"分类": "", "项目": "重量", "参数": detail.get("weight", "-"), "金额(元)": ""})
    rows.append({"分类": "", "项目": "材料单价", "参数": detail.get("mat_rate", "-"), "金额(元)": ""})
    rows.append({"分类": "", "项目": "材料费小计", "参数": "", "金额(元)": detail.get("raw_material_cost", 0)})
    rows.append({"分类": "", "项目": "", "参数": "", "金额(元)": ""})

    # 加工费
    mach_breakdown = detail.get("machining_breakdown", [])
    rows.append({"分类": "⚙️ 加工费", "项目": "总工时", "参数": detail.get("hours", "-"), "金额(元)": ""})
    for mb in mach_breakdown:
        rows.append({
            "分类": "",
            "项目": f"  {mb.get('station', '-')}",
            "参数": f"{mb.get('hours', 0)}h × ¥{mb.get('rate', 0)}/h",
            "金额(元)": mb.get("cost", 0)
        })
    rows.append({"分类": "", "项目": "加工费小计", "参数": "", "金额(元)": detail.get("machining_cost", 0)})
    rows.append({"分类": "", "项目": "", "参数": "", "金额(元)": ""})

    # 外加工/表面处理费
    rows.append({"分类": "🎨 外加工/表面处理", "项目": "表面处理", "参数": result.get("surface_treatment", "-"), "金额(元)": ""})
    rows.append({"分类": "", "项目": "表面单价", "参数": detail.get("surf_rate", "-"), "金额(元)": ""})
    rows.append({"分类": "", "项目": "表面处理费小计", "参数": "", "金额(元)": detail.get("surface_cost", 0)})
    rows.append({"分类": "", "项目": "", "参数": "", "金额(元)": ""})

    # 合计
    rows.append({"分类": "💰 合计", "项目": "零件单价", "参数": "", "金额(元)": result.get("unit_price", 0)})
    total = (result.get("unit_price") or 0) * (result.get("quantity") or 1)
    rows.append({"分类": "", "项目": "总价", "参数": f"× {result.get('quantity', 1)} 件", "金额(元)": round(total, 2)})

    df = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="核价明细")
    return output.getvalue()


def _init_rate_library():
    """初始化费率库：从 SQLite 加载到 session_state（每个 session 只加载一次）"""
    if "_libs_loaded" not in st.session_state:
        st.session_state["lib_materials"] = db.load_library("lib_materials")
        st.session_state["lib_machining"]  = db.load_library("lib_machining")
        st.session_state["lib_outsource"]  = db.load_library("lib_outsource")
        st.session_state["_libs_loaded"] = True


@st.dialog("编辑详情")
def edit_rate_dialog(item_index, lib_key, columns):
    """弹出对话框进行编辑与删除"""
    item = st.session_state[lib_key][item_index]
    updated_vals = {}
    
    st.markdown(f"正在修改项：**{item.get('name', '未命名')}**")
    for key, label in columns:
        if key == "price":
            updated_vals[key] = st.number_input(
                label, min_value=0.0, step=0.1, format="%.2f", 
                value=float(item.get(key, 0.0)), key=f"edit_{lib_key}_{key}"
            )
        else:
            updated_vals[key] = st.text_input(
                label, value=str(item.get(key, "")), key=f"edit_{lib_key}_{key}"
            )
            
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 保存修改", type="primary", use_container_width=True):
            row_id = item.get("id")
            if row_id:
                db.update_item(lib_key, row_id, updated_vals)
            st.session_state[lib_key] = db.load_library(lib_key)
            st.rerun()
    with c2:
        if st.button("🗑️ 删除此项", type="secondary", use_container_width=True):
            row_id = item.get("id")
            if row_id:
                db.delete_item(lib_key, row_id)
            st.session_state[lib_key] = db.load_library(lib_key)
            st.rerun()


@st.dialog("新增记录")
def add_rate_dialog(lib_key: str, columns: list, add_label: str):
    """弹出新增记录表单"""
    with st.form(key=f"add_form_dlg_{lib_key}", border=False):
        input_vals = {}
        # 为了弹窗展现，纵向布局更舒适，一行一个
        for idx, (key, label) in enumerate(columns):
            if key == "price":
                input_vals[key] = st.number_input(label, min_value=0.0, step=0.1, format="%.2f", key=f"fidi_{lib_key}_{key}")
            else:
                input_vals[key] = st.text_input(label, key=f"fidi_{lib_key}_{key}")

        submitted = st.form_submit_button("✅ 确定添加", use_container_width=True)
        if submitted:
            if all(str(v).strip() for v in input_vals.values()):
                if db.item_exists(lib_key, input_vals):
                    st.error(f"⚠️ 该记录已存在，请勿重复添加。")
                else:
                    db.insert_item(lib_key, input_vals)
                    st.session_state[lib_key] = db.load_library(lib_key)
                    st.success("✅ 添加成功！")
                    time.sleep(0.5)
                    st.rerun()
            else:
                st.warning("请完整填写所有字段")


@st.dialog("批量导入")
def import_rate_dialog(lib_key: str, columns: list, add_label: str):
    """弹出批量从 Excel/CSV 导入面板"""
    st.markdown("#### 📥 批量上传文件")
    upload_ver = st.session_state.get(f"_upload_ver_{lib_key}", 0)
    up = st.file_uploader("点击或拖拽上传已填写的模版", type=["csv", "xlsx"], key=f"import_dlg_{lib_key}_{upload_ver}")

    if up:
        try:
            imp_df = pd.read_csv(up) if up.name.endswith(".csv") else pd.read_excel(up)
            st.dataframe(imp_df, hide_index=True, use_container_width=True, height=250)
            st.markdown("---")
            if st.button(f"🚀 确认导入 {len(imp_df)} 条记录", type="primary", use_container_width=True, key=f"merge_dlg_{lib_key}"):
                int_keys = [c[0] for c in columns]
                ext_keys = [c[1] for c in columns]
                remap = dict(zip(ext_keys, int_keys))
                records = imp_df.rename(columns=remap).to_dict(orient="records")
                inserted = 0
                skipped = 0
                for rec in records:
                    if db.item_exists(lib_key, rec): skipped += 1
                    else:
                        db.insert_item(lib_key, rec)
                        inserted += 1
                st.session_state[lib_key] = db.load_library(lib_key)
                st.session_state[f"_upload_ver_{lib_key}"] = upload_ver + 1
                msg = f"✅ 成功导入 {inserted} 条"
                if skipped > 0: msg += f"，⚠️ 跳过 {skipped} 条重复记录"
                st.session_state[f"_import_ok_{lib_key}"] = msg
                st.rerun()
        except Exception as e:
            st.error(f"解析失败: {e}")


def _rate_table_editor(lib_key: str, columns: list, add_label: str):
    """共用的费率表格编辑器（增删改查视图升级版）"""
    _init_rate_library()
    rows = st.session_state.get(lib_key, [])

    # 注入局部 CSS，锁定主屏滚动（防止整体页面随滚轮跑动），使该视图框架整体固定
    st.markdown("""
    <style>
        [data-testid="stMain"] {
            overflow: hidden !important;
        }
    </style>
    """, unsafe_allow_html=True)

    ok_key = f"_import_ok_{lib_key}"
    if st.session_state.get(ok_key):
        msg = st.session_state.pop(ok_key)
        st.toast(str(msg), icon="🎉")

    # ── 顶部工具栏（ conspicuous toolbar ） ──
    # 将 新增, 导入, 模版 按钮并排铺设在表格上方最显眼处
    c_search, c_add, c_imp, c_tpl = st.columns([5, 1.5, 1.5, 1.5], gap="small")

    with c_search:
        search_q = st.text_input(
            "🔍", placeholder=f"查找{add_label.replace('新增', '')}...", 
            label_visibility="collapsed", key=f"search_{lib_key}"
        )

    with c_add:
        if st.button("➕ 新增", type="primary", use_container_width=True, key=f"top_add_{lib_key}"):
            add_rate_dialog(lib_key, columns, add_label)

    with c_imp:
        if st.button("📥 导入", use_container_width=True, key=f"top_imp_{lib_key}"):
            import_rate_dialog(lib_key, columns, add_label)

    with c_tpl:
        template_cols = [c[1] for c in columns]
        template_df = pd.DataFrame(columns=template_cols)
        template_bytes = df_to_excel_bytes(template_df)
        st.download_button(
            label="📄 模板",
            data=template_bytes,
            file_name=f"{add_label.replace('新增', '')}导入模板.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key=f"top_tpl_{lib_key}"
        )

    filtered_data = []
    original_indices = []
    for idx, r in enumerate(rows):
        text_content = " ".join(str(v) for v in r.values()).lower()
        if not search_q or search_q.lower() in text_content:
            filtered_data.append(r)
            original_indices.append(idx)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)  # 间距

    if filtered_data:
        df_display = pd.DataFrame(filtered_data, columns=[c[0] for c in columns])
        df_display.columns = [c[1] for c in columns]
        
        event = st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            height=500,  # 限制高度，使超长数据在表格内原生滚动，从而固定工具栏
            on_select="rerun",
            selection_mode="multi-row",
            key=f"df_{lib_key}",
        )
        
        selected_rows = event.get("selection", {}).get("rows", [])
        selected_rows = [i for i in selected_rows if i < len(original_indices)]

        if selected_rows:
            n = len(selected_rows)
            st.markdown(f"**已选中 {n} 条**")
            act_cols = st.columns([2, 12])

            with act_cols[0]:
                sub_c1, sub_c2 = st.columns(2)
                with sub_c1:
                    if st.button(f"🗑️ 删除选中", type="secondary", use_container_width=True, key=f"bdel_{lib_key}"):
                        real_ids = [filtered_data[i].get("id") for i in selected_rows if i < len(filtered_data)]
                        for rid in real_ids:
                            if rid: db.delete_item(lib_key, rid)
                        st.session_state[lib_key] = db.load_library(lib_key)
                        st.toast(f"🗑️ 已删除 {len(real_ids)} 条记录", icon="✅")
                        st.rerun()

                with sub_c2:
                    if n == 1:
                        target_in_filtered = selected_rows[0]
                        if target_in_filtered < len(original_indices):
                            real_idx = original_indices[target_in_filtered]
                            if st.button(f"✏️ 编辑", type="primary", use_container_width=True, key=f"bedit_{lib_key}"):
                                edit_rate_dialog(real_idx, lib_key, columns)
        else:
            st.caption("💡 点击表格中的行可选中进行编辑或删除，按住 Shift 或 Ctrl 可多选。")
    else:
        st.info("没有找到匹配的条目。")
