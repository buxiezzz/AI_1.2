"""
图纸核价内部看板
基于 Streamlit + Dify API
支持：单件核价 / 批量汇总 BOM 两种模式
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

# ─────────────────────────────────────────────
# 页面配置
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="图纸核价系统",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# 全局 CSS：毛玻璃效果 + 深色主题
# ─────────────────────────────────────────────
GLASS_CSS = """
<style>
/* ── Google 字体 ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── 全局基础 ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif;
    color: #2D3436;
}

/* ── 浅色渐变背景 ── */
.stApp {
    background: linear-gradient(135deg, #F0F4F8 0%, #E2E8F0 100%);
    background-attachment: fixed;
}

/* ── 主内容区玻璃卡片 ── */
.glass-card {
    background: rgba(255, 255, 255, 0.7);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.8);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 20px;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.04);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.glass-card:hover {
    background: rgba(255, 255, 255, 0.85);
    border-color: rgba(108, 99, 255, 0.3);
    box-shadow: 0 8px 32px rgba(108, 99, 255, 0.08);
    transform: translateY(-1px);
}

/* ── 标题区 ── */
.hero-header {
    text-align: center;
    padding: 32px 0 16px;
}
.hero-title {
    font-size: 2.6rem;
    font-weight: 800;
    background: linear-gradient(135deg, #4A47A3, #6C63FF, #29B6F6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -1px;
    margin-bottom: 12px;
}
.hero-subtitle {
    color: #636E72;
    font-size: 1.05rem;
    font-weight: 400;
    letter-spacing: 0.2px;
}

/* ── 侧边栏 ── */
[data-testid="stSidebar"] {
    background: rgba(255, 255, 255, 0.8) !important;
    backdrop-filter: blur(20px);
    border-right: 1px solid rgba(0, 0, 0, 0.05);
}
[data-testid="stSidebarNav"] {
    background-color: transparent !important;
}
[data-testid="stSidebar"] .stMarkdown h3 {
    color: #4A47A3;
    font-size: 0.9rem;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    margin-top: 24px;
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(0,0,0,0.06);
}

/* ── 主要按钮 ── */
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #6C63FF, #4834D4);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 0.7rem 2.4rem;
    font-weight: 600;
    font-size: 1rem;
    letter-spacing: 0.2px;
    transition: all 0.25s ease;
    box-shadow: 0 4px 15px rgba(108, 99, 255, 0.3);
}
div[data-testid="stButton"] > button[kind="primary"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(108, 99, 255, 0.45);
    background: linear-gradient(135deg, #7D75FF, #5A48F5);
}

/* ── 上传区 ── */
[data-testid="stFileUploader"] {
    border: 2px dashed rgba(108, 99, 255, 0.25) !important;
    border-radius: 16px !important;
    background: rgba(108, 99, 255, 0.02) !important;
    padding: 12px !important;
    transition: all 0.3s ease;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(108, 99, 255, 0.6) !important;
    background: rgba(108, 99, 255, 0.05) !important;
}

/* ── 指标卡片 ── */
.metric-card {
    background: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.05);
    border-radius: 14px;
    padding: 18px 20px;
    text-align: center;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.02);
    transition: all 0.25s ease;
}
.metric-card:hover {
    background: #FAFAFF;
    border-color: rgba(108, 99, 255, 0.2);
    box-shadow: 0 8px 20px rgba(108, 99, 255, 0.06);
    transform: translateY(-2px);
}
.metric-label {
    font-size: 0.8rem;
    color: #636E72;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 8px;
}
.metric-value {
    font-size: 2rem;
    font-weight: 800;
    color: #4A47A3;
    line-height: 1;
}
.metric-unit {
    font-size: 0.9rem;
    color: #95A5A6;
    margin-top: 4px;
}

/* ── 详细核价卡片（单件模式）── */
.detail-card {
    background: rgba(255, 255, 255, 0.6);
    border: 1px solid rgba(0, 0, 0, 0.04);
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 16px;
}
.detail-card-title {
    font-size: 0.85rem;
    font-weight: 700;
    color: #4A47A3;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    margin-bottom: 14px;
}
.detail-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 0;
    border-bottom: 1px solid rgba(0, 0, 0, 0.03);
}
.detail-row:last-child { border-bottom: none; }
.detail-key {
    color: #636E72;
    font-size: 0.9rem;
    font-weight: 500;
}
.detail-val {
    color: #2D3436;
    font-weight: 600;
    font-size: 0.9rem;
}
.price-highlight {
    font-size: 2.6rem;
    font-weight: 800;
    background: linear-gradient(135deg, #10AC84, #0984E3);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

/* ── 状态徽章 ── */
.badge-success { background: #E3FAEF; color: #10AC84; padding: 4px 10px; border-radius: 20px; font-size: 0.8rem; font-weight: 700; }
.badge-error   { background: #FFEAEA; color: #EE5253; padding: 4px 10px; border-radius: 20px; font-size: 0.8rem; font-weight: 700; }
.badge-pending { background: #FFF9E6; color: #F1C40F; padding: 4px 10px; border-radius: 20px; font-size: 0.8rem; font-weight: 700; }

/* ── 分割线 ── */
hr { border-color: rgba(0, 0, 0, 0.06) !important; }

/* ── Tab 样式 ── */
[data-baseweb="tab-list"] {
    background: rgba(0, 0, 0, 0.03) !important;
    border-radius: 14px;
    padding: 6px;
    gap: 6px;
}
[data-baseweb="tab"] {
    border-radius: 10px !important;
    font-weight: 600 !important;
    color: #636E72 !important;
    transition: all 0.2s ease;
}
[data-baseweb="tab"][aria-selected="true"] {
    background-color: #FFFFFF !important;
    color: #6C63FF !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}

/* ── DataFrame 表格 ── */
[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(0, 0, 0, 0.06) !important;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.02);
}

/* ── 图片预览 ── */
.preview-img {
    border-radius: 14px;
    border: 1px solid rgba(0, 0, 0, 0.08);
    width: 100%;
    object-fit: contain;
    max-height: 400px;
    background: #FFFFFF;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03);
}

/* ── 演示模式提示横幅 ── */
.demo-banner {
    background: #FFF9E6;
    border: 1px solid #FFEAA7;
    border-radius: 12px;
    padding: 12px 18px;
    color: #D6A01D;
    font-size: 0.9rem;
    font-weight: 600;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ── 队列项 ── */
.queue-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    background: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.04);
    border-radius: 12px;
    margin-bottom: 8px;
    font-size: 0.9rem;
    font-weight: 500;
    color: #2D3436;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.01);
}

/* ── 信息提示框 ── */
[data-testid="stInfo"] {
    background: #EBF5FF !important;
    border-color: #D1E9FF !important;
    color: #0056B3 !important;
    border-radius: 12px !important;
}
</style>
"""

st.markdown(GLASS_CSS, unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 辅助渲染函数
# ─────────────────────────────────────────────

def render_header():
    """渲染顶部标题区"""
    st.markdown("""
    <div class="hero-header">
        <div class="hero-title">⚙️ 图纸智能核价系统</div>
        <div class="hero-subtitle">上传零件图纸 · AI 自动提取特征 · 精准报价</div>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """侧边栏：API 配置 + 核价设置"""
    with st.sidebar:
        st.markdown("## ⚙️ 系统配置")

        # ── Dify 连接配置 ──
        st.markdown("### 🔌 Dify 连接")
        demo_mode = st.toggle(
            "演示模式（不调用真实 API）",
            value=st.session_state.get("demo_mode", config.DEMO_MODE),
            help="开启后使用随机数据演示，无需 Dify 服务",
            key="demo_mode_toggle",
        )
        st.session_state["demo_mode"] = demo_mode

        if not demo_mode:
            dify_url = st.text_input(
                "Dify 服务地址",
                value=config.DIFY_BASE_URL,
                placeholder="https://api.dify.ai/v1",
                key="dify_url",
            )
            dify_key = st.text_input(
                "API Key",
                value=config.DIFY_API_KEY,
                type="password",
                placeholder="app-xxxxxxxxxx",
                key="dify_key",
            )
            timeout = st.slider("超时时间（秒）", 30, 300, config.API_TIMEOUT, step=10)
            st.session_state["dify_config"] = {
                "base_url": dify_url,
                "api_key": dify_key,
                "timeout": timeout,
            }
        else:
            st.markdown('<div class="demo-banner">🟡 演示模式已开启，数据为随机生成</div>',
                        unsafe_allow_html=True)

        st.markdown("---")

        # ── PDF 转图配置 ──
        st.markdown("### 📄 PDF 处理")
        pdf_dpi = st.select_slider(
            "PDF 渲染分辨率",
            options=[100, 150, 200, 300],
            value=200,
            key="pdf_dpi",
            help="越高越清晰，但文件越大。200 DPI 是图纸核价的最佳平衡点",
        )
        pdf_pages = st.radio(
            "PDF 转换页面",
            options=["first", "all"],
            index=0,
            key="pdf_pages",
            format_func=lambda x: "仅转第一页（推荐）" if x == "first" else "转换所有页",
            horizontal=True,
            help="多页模式下，每页独立调用一次 Dify 工作流",
        )
        st.session_state["pdf_config"] = {"dpi": pdf_dpi, "pages": pdf_pages}

        st.markdown("---")
        st.markdown("### 📐 核价参数")
        qty_val = st.number_input(
            "数量（留空由 AI 识别）",
            min_value=0, value=0, step=1,
            help="0 = 由 AI 从图纸中识别数量",
            key="qty_input",
        )
        st.session_state["quantity_override"] = qty_val if qty_val > 0 else None

        st.markdown("---")

        # ── 关于 ──
        st.markdown("### ℹ️ 关于")
        st.caption("版本：v1.0.0")
        st.caption("内网专用 | 数据不出局域网")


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
            result = parse_dify_response(raw, filename)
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

    # ── 状态行 ──
    if "❌" in str(status):
        st.markdown(f'<div class="badge-error">{status}</div>', unsafe_allow_html=True)
        st.error(f"错误信息：{notes}")
        return

    # ── 顶部：零件名 + 置信度 ──
    col_name, col_conf = st.columns([3, 1])
    with col_name:
        st.markdown(f"### 🔩 {part_name}")
        st.caption(f"图纸文件：{fname}")
    with col_conf:
        if confidence is not None:
            conf_pct = int(float(confidence) * 100) if float(confidence) <= 1 else int(confidence)
            st.metric("AI 置信度", f"{conf_pct}%")

    st.markdown("---")

    # ── 单价高亮 ──
    price_text = f"¥ {unit_p:,.2f}" if unit_p is not None else "¥ --"
    total_text = f"¥ {total_p:,.2f}" if total_p is not None else "¥ --"
    qty_text   = int(qty) if qty else 1

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">零件单价</div>
            <div class="price-highlight">{price_text}</div>
        </div>
        """, unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">数量</div>
            <div class="metric-value">{qty_text}</div>
            <div class="metric-unit">件</div>
        </div>
        """, unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">小计金额</div>
            <div class="metric-value" style="font-size:1.4rem">{total_text}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 特征信息 ──
    left_col, right_col = st.columns(2)
    with left_col:
        st.markdown("""
        <div class="detail-card">
            <div class="detail-card-title">📋 图纸特征</div>
        """, unsafe_allow_html=True)
        feature_rows = [
            ("材料",     material),
            ("表面处理", surface),
            ("主要工序", process),
        ]
        for k, v in feature_rows:
            st.markdown(f"""
            <div class="detail-row">
                <span class="detail-key">{k}</span>
                <span class="detail-val">{v or '-'}</span>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right_col:
        st.markdown("""
        <div class="detail-card">
            <div class="detail-card-title">💰 费用分项</div>
        """, unsafe_allow_html=True)
        if detail:
            cost_rows = [
                ("原材料成本", f"¥ {detail.get('raw_material_cost', '-'):,.2f}" if detail.get('raw_material_cost') else '-'),
                ("加工费用",   f"¥ {detail.get('machining_cost', '-'):,.2f}" if detail.get('machining_cost') else '-'),
                ("表面处理费", f"¥ {detail.get('surface_cost', '-'):,.2f}" if detail.get('surface_cost') else '-'),
                ("管理费用",   f"¥ {detail.get('overhead', '-'):,.2f}" if detail.get('overhead') else '-'),
            ]
        else:
            cost_rows = [("⚠️ 暂无分项数据", "请确认 Dify 工作流已配置分项输出")]
        for k, v in cost_rows:
            st.markdown(f"""
            <div class="detail-row">
                <span class="detail-key">{k}</span>
                <span class="detail-val">{v}</span>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # ── 技术规格（如有）──
    if detail:
        spec_items = {
            "材料规格": detail.get("material_spec"),
            "公差要求": detail.get("tolerance"),
            "粗糙度":   detail.get("roughness"),
            "重量":     detail.get("weight"),
        }
        if any(spec_items.values()):
            st.markdown("""
            <div class="detail-card">
                <div class="detail-card-title">🔧 技术规格</div>
            """, unsafe_allow_html=True)
            for k, v in spec_items.items():
                if v:
                    st.markdown(f"""
                    <div class="detail-row">
                        <span class="detail-key">{k}</span>
                        <span class="detail-val">{v}</span>
                    </div>
                    """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if notes and "演示" not in str(notes):
        st.caption(f"📝 备注：{notes}")


# ─────────────────────────────────────────────
# 主页面：单件核价 Tab
# ─────────────────────────────────────────────

def tab_single_pricing():
    """单件核价模式页面"""
    demo_mode = st.session_state.get("demo_mode", True)

    if demo_mode:
        st.markdown('<div class="demo-banner">🟡 演示模式：核价结果为随机生成数据，仅用于界面演示</div>',
                    unsafe_allow_html=True)

    # ── 上传区 ──
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 📤 上传图纸")
    uploaded = st.file_uploader(
        "将图纸文件拖拽至此处，或点击选择",
        type=config.SUPPORTED_TYPES,
        accept_multiple_files=False,
        key="single_uploader",
        help="支持 PDF、PNG、JPG、JPEG、WEBP 格式",
        label_visibility="collapsed",
    )
    st.markdown('</div>', unsafe_allow_html=True)

    if uploaded is None:
        st.markdown("""
        <div style="text-align:center; padding: 48px 0; color: rgba(200,200,230,0.4);">
            <div style="font-size: 3rem; margin-bottom: 12px;">📎</div>
            <div style="font-size: 1rem;">上传一张图纸后，AI 将自动提取特征并核算价格</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── 并排展示：预览 + 结果 ──
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### 🖼️ 图纸预览")
        render_file_preview(uploaded)
        st.caption(f"文件名：{uploaded.name}")
        st.caption(f"大小：{uploaded.size / 1024:.1f} KB")
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### 💡 核价结果")

        # 检查是否已有缓存结果
        cache_key = f"result_single_{uploaded.name}_{uploaded.size}"
        if cache_key not in st.session_state:
            with st.spinner("🤖 AI 正在分析图纸，请稍候..."):
                result = process_single_file(uploaded, demo_mode)
                st.session_state[cache_key] = result
            st.success("✅ 分析完成！")

        result = st.session_state[cache_key]
        render_detail_card(result)

        # 重新核价按钮
        if st.button("🔄 重新核价", key="redo_single", use_container_width=True):
            if cache_key in st.session_state:
                del st.session_state[cache_key]
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 主页面：批量汇总 BOM Tab
# ─────────────────────────────────────────────

def tab_batch_bom():
    """批量汇总 BOM 模式页面"""
    demo_mode = st.session_state.get("demo_mode", True)

    if demo_mode:
        st.markdown('<div class="demo-banner">🟡 演示模式：核价结果为随机生成数据，仅用于界面演示</div>',
                    unsafe_allow_html=True)

    # ── 上传区 ──
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 📤 批量上传图纸")
    uploaded_files = st.file_uploader(
        "将多张图纸拖拽至此处，或点击选择（可多选）",
        type=config.SUPPORTED_TYPES,
        accept_multiple_files=True,
        key="batch_uploader",
        help="支持 PDF、PNG、JPG 等格式，可同时选择多个文件",
        label_visibility="collapsed",
    )
    st.markdown('</div>', unsafe_allow_html=True)

    if not uploaded_files:
        st.markdown("""
        <div style="text-align:center; padding: 48px 0; color: rgba(200,200,230,0.4);">
            <div style="font-size: 3rem; margin-bottom: 12px;">📦</div>
            <div style="font-size: 1rem;">上传多张图纸后，系统将逐张核价并生成 BOM 汇总表</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── 文件队列预览 ──
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown(f"#### 📋 待处理队列（共 {len(uploaded_files)} 张）")
    cols = st.columns(min(len(uploaded_files), 4))
    for i, f in enumerate(uploaded_files):
        with cols[i % min(len(uploaded_files), 4)]:
            cache_key = f"batch_result_{f.name}_{f.size}"
            if cache_key in st.session_state:
                icon = "✅" if "❌" not in str(st.session_state[cache_key].get("status", "")) else "❌"
            else:
                icon = "⏳"
            st.markdown(f"""
            <div class="queue-item">
                {icon} &nbsp;{f.name}<br>
                <small style="color:rgba(200,200,230,0.4)">{f.size/1024:.1f} KB</small>
            </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # ── 开始核价按钮 ──
    already_done = all(
        f"batch_result_{f.name}_{f.size}" in st.session_state
        for f in uploaded_files
    )

    col_btn, col_reset = st.columns([3, 1])
    with col_btn:
        start_btn = st.button(
            "🚀 开始批量核价" if not already_done else "✅ 已完成核价 · 点击重新核价",
            type="primary",
            use_container_width=True,
            key="batch_start",
        )
    with col_reset:
        if already_done:
            if st.button("🗑️ 清空结果", use_container_width=True, key="batch_reset"):
                for f in uploaded_files:
                    k = f"batch_result_{f.name}_{f.size}"
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

    # ── 执行批量处理 ──
    if start_btn:
        # 清空旧结果
        for f in uploaded_files:
            k = f"batch_result_{f.name}_{f.size}"
            if k in st.session_state:
                del st.session_state[k]

        progress_bar = st.progress(0, text="准备开始核价...")
        status_placeholder = st.empty()

        for i, f in enumerate(uploaded_files):
            pct = int((i / len(uploaded_files)) * 100)
            progress_bar.progress(pct, text=f"正在处理 [{i+1}/{len(uploaded_files)}]：{f.name}")
            status_placeholder.markdown(
                f'<span class="badge-pending">⚙️ 正在核价：{f.name}</span>',
                unsafe_allow_html=True
            )
            result = process_single_file(f, demo_mode)
            st.session_state[f"batch_result_{f.name}_{f.size}"] = result

        progress_bar.progress(100, text="✅ 全部处理完成！")
        status_placeholder.markdown(
            f'<span class="badge-success">✅ {len(uploaded_files)} 张图纸核价完成</span>',
            unsafe_allow_html=True
        )
        time.sleep(0.5)
        st.rerun()

    # ── 汇总结果展示 ──
    results = [
        st.session_state[f"batch_result_{f.name}_{f.size}"]
        for f in uploaded_files
        if f"batch_result_{f.name}_{f.size}" in st.session_state
    ]

    if not results:
        return

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 📊 BOM 核价汇总表")

    # ── 汇总统计 ──
    success_count = sum(1 for r in results if "❌" not in str(r.get("status", "")))
    fail_count    = len(results) - success_count
    total_sum     = sum(
        float(r.get("total_price") or 0)
        for r in results if "❌" not in str(r.get("status", ""))
    )

    s1, s2, s3, s4 = st.columns(4)
    for col, label, value, unit in [
        (s1, "图纸总数",   len(results),    "张"),
        (s2, "核价成功",   success_count,   "张"),
        (s3, "核价失败",   fail_count,      "张"),
        (s4, "合计金额",   f"{total_sum:,.2f}", "元"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-unit">{unit}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── DataFrame ──
    df = results_to_dataframe(results)

    # 格式化数值列
    price_cols = ["单价（元）", "小计（元）"]
    for pc in price_cols:
        if pc in df.columns:
            df[pc] = df[pc].apply(
                lambda x: f"¥ {float(x):,.2f}" if x not in (None, "", float('nan')) else "-"
            )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=min(400, 60 + len(results) * 38),
    )

    # ── Excel 导出 ──
    st.markdown("<br>", unsafe_allow_html=True)
    export_df = results_to_dataframe(results)  # 用原始数值导出，方便 Excel 计算
    excel_bytes = df_to_excel_bytes(export_df)

    from datetime import datetime
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.download_button(
        label="📥 导出 BOM 核价表（Excel）",
        data=excel_bytes,
        file_name=f"BOM核价汇总_{ts}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
        type="primary",
        key="export_excel",
    )

    st.markdown('</div>', unsafe_allow_html=True)

    # ── 展开查看各件详情 ──
    with st.expander("🔍 查看各零件详细核价信息", expanded=False):
        for i, result in enumerate(results):
            st.markdown(f"---\n**零件 {i+1}：{result.get('file_name', '')}**")
            render_detail_card(result)


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────

def main():
    render_header()
    render_sidebar()

    st.markdown("---")

    # ── 模式选择 Tabs ──
    tab1, tab2 = st.tabs(["🔍 单件核价", "📋 批量汇总 BOM"])

    with tab1:
        tab_single_pricing()

    with tab2:
        tab_batch_bom()


if __name__ == "__main__":
    main()
