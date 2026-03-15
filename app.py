"""
图纸核价内部看板 - 主入口
视觉级升级：仿制专业电商/报价系统（暗黑侧栏 + 白色白底主控区）
"""
import streamlit as st
import streamlit.components.v1 as st_components
import database as db
from config import config

# ─────────────────────────────────────────────
# 数据库初始化
# ─────────────────────────────────────────────
db.init_db()


# ─────────────────────────────────────────────
# 页面全局配置
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="图纸核价系统",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─────────────────────────────────────────────
# 全局 CSS：碳黑侧栏 + 白色主区 + 顶通导航
# ─────────────────────────────────────────────
GLASS_CSS = """
<style>
/* ── Google 字体 ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── 全局页边距与基础 ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, 'SF Pro Display', sans-serif;
}

/* ── 浅灰主底色（仿制展示图） ── */
.stApp {
    background-color: #F4F7F9; /* 浅灰白底色 */
    background-image: none;
}

/* ── 强制消除 Streamlit 默认顶部填充 ── */
[data-testid="stHeader"] {
    display: none !important;
}
[data-testid="stAppViewBlockContainer"] {
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
}

/* ── 顶通导航栏 (Top Nav) ── */
.top-nav-container {
    background-color: #ffffff;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 32px;
    margin: -1.5rem -4rem 1.5rem -4rem; /* 负外边距撑满屏幕 */
    border-bottom: 1px solid #E2E8F0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.03);
}
.nav-logo {
    font-size: 1.25rem;
    font-weight: 800;
    color: #1E293B;
    display: flex;
    align-items: center;
    gap: 8px;
}
.nav-links {
    display: flex;
    gap: 32px;
}
.nav-links span {
    color: #475569;
    font-weight: 500;
    font-size: 0.95rem;
    cursor: pointer;
    transition: all 0.2s;
    padding: 4px 2px;
}
.nav-links span.active {
    color: #2563EB; /* 激活深空蓝 */
    font-weight: 700;
    border-bottom: 2px solid #2563EB;
}
.nav-links span:hover:not(.active) {
    color: #2563EB;
}

/* ── 浅色侧边栏 (与右侧一致) ── */
[data-testid="stSidebar"] {
    background-color: #F4F7F9 !important; /* 与主视窗一致的浅灰 */
    color: #1E293B !important;
    border-right: 1px solid #E2E8F0 !important;
}
[data-testid="stSidebar"] > div:first-child {
    display: flex !important;
    flex-direction: column !important;
}
[data-testid="stSidebarUserContent"] {
    order: -1 !important; /* 强制排在 Nav 之前 */
}
[data-testid="stSidebar"] * {
    color: #475569 !important;
}
[data-testid="stSidebarNav"] {
    background-color: transparent !important;
}

/* ── 隐藏侧边栏收缩/展开按钮 (固定侧边栏) ── */
[data-testid="collapsedControl"] {
    display: none !important;
}

/* 侧栏标题/分组样式覆盖 */
[data-testid="stSidebar"] .stMarkdown h3 {
    color: #64748B !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-top: 12px !important; /* 缩小间隙 */
    padding-bottom: 4px;
    border-bottom: 1px solid #E2E8F0;
}

/* 侧栏原生列表 A 项样式覆盖 */
[data-testid="stSidebarNav"] a {
    color: #475569 !important;
    padding: 5px 16px !important; /* 恢复标准缩进，确保与其它子项一致 */
    border-radius: 8px !important;
    margin: 2px 8px !important;
    transition: all 0.2s !important;
}
[data-testid="stSidebarNav"] a:hover {
    background-color: rgba(0, 0, 0, 0.03) !important;
    color: #1E293B !important;
}

/* 加载激活态 */
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

/* ── 主内容区全白卡片 (White Panel) ── */
.glass-card {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 24px !important;
    margin-bottom: 16px !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04) !important;
}
.glass-card:hover {
    transform: none; /* 移除浮空漂移效果，更务实 */
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06) !important;
}

/* ── 统一提示型横条 ── */
.demo-banner {
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-radius: 8px;
    color: #1D4ED8;
    font-weight: 500;
}

/* ── metric 小片卡优化 ── */
.metric-card {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 16px;
    box-shadow: none;
}
.metric-value {
    color: #0F172A;
}

/* ── 上传框扁平化 ── */
[data-testid="stFileUploader"] {
    border-radius: 10px !important;
    border: 1px dashed #CBD5E1 !important;
    background-color: #F8FAFC !important;
}

/* ── 隐藏原生工具栏 ── */
#MainMenu { visibility: hidden !important; }
[data-testid="stStatusWidget"] { visibility: hidden !important; }
button[title="View app in Streamlit Community Cloud"] { display: none !important; }
</style>
"""

st.markdown(GLASS_CSS, unsafe_allow_html=True)

# 阻止 dataframe 滚动事件冲出容器
st_components.html("""
<script>
(function() {
    function lockDataframeScroll() {
        var frames = window.parent.document.querySelectorAll('[data-testid="stDataFrame"]');
        frames.forEach(function(el) {
            if (!el.dataset.scrollLocked) {
                el.dataset.scrollLocked = '1';
                el.addEventListener('wheel', function(e) { e.stopPropagation(); }, { passive: false });
            }
        });
    }
    var observer = new MutationObserver(lockDataframeScroll);
    observer.observe(window.parent.document.body, { childList: true, subtree: true });
    lockDataframeScroll();
})();
</script>
""", height=0)


# ─────────────────────────────────────────────
# 辅助渲染函数
# ─────────────────────────────────────────────

def render_header():
    """渲染顶通导航栏 (Horizontal Navbar)"""
    st.markdown("""
    <div class="top-nav-container">
        <div class="nav-links">
            <span class="active">智能报价</span>
            <span>费率配置</span>
            <span>关于我们</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """侧边栏面板管理 (仅作全局初始化与页脚显示)"""
    with st.sidebar:
        # ── 顶部系统名称 ──
        st.markdown("""
        <div style="text-align: center; padding: 12px 16px; margin-bottom: 8px; border-bottom: 1px solid #E2E8F0;">
            <div style="font-size: 1.15rem; font-weight: 800; color: #1E293B; letter-spacing: 1.5px;">🏭 武汉先惠</div>
            <div style="font-size: 0.8rem; font-weight: 600; color: #3B82F6; letter-spacing: 1.5px; margin-top: 4px;">自动核价系统</div>
        </div>
        """, unsafe_allow_html=True)

        # 初始化全局状态（确保单件页等不报错）
        if "demo_mode" not in st.session_state: st.session_state["demo_mode"] = config.DEMO_MODE
        if "dify_url" not in st.session_state: st.session_state["dify_url"] = config.DIFY_BASE_URL
        if "dify_key" not in st.session_state: st.session_state["dify_key"] = config.DIFY_API_KEY
        if "pdf_pages" not in st.session_state: st.session_state["pdf_pages"] = "first"
        
        st.markdown("---")
        st.caption("⚙️ 更多系统配置请前往主导航「系统配置」页设置。")


# ─────────────────────────────────────────────
# 主页面单向分派控制
# ─────────────────────────────────────────────

def main():
    # 启用全局 Sidebar
    render_sidebar()

    # ── 导航分组 ──
    pages = {
        "🏠 主页": [
            st.Page("views/home.py", title="Home", icon="🏠", default=True),
        ],
        "📊 智能核价": [
            st.Page("views/single_pricing.py", title="单件图纸核价", icon="🔍"),
            st.Page("views/batch_pricing.py", title="批量汇总 BOM", icon="📋"),
        ],
        "🗃️ 基础数据": [
            st.Page("views/rate_materials.py", title="材料价格库", icon="🔩"),
            st.Page("views/rate_machining.py", title="工型工时库", icon="⏱️"),
            st.Page("views/rate_outsource.py", title="外加工管理", icon="🏭"),
        ],
        "📜 系统记录": [
            st.Page("views/pricing_history.py", title="核价记录看板", icon="📜"),
        ],
        "⚙️ 系统设置": [
            st.Page("views/settings.py", title="系统配置", icon="⚙️"),
        ]
    }

    pg = st.navigation(pages)
    pg.run()


if __name__ == "__main__":
    main()
