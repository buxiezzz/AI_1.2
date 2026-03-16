"""
⚙️ 系统配置 / 设置视图
"""
import streamlit as st
from config import config


def main():
    st.markdown("### ⚙️ 系统设置")
    st.caption("在这里调整 Dify 连接、处理模式以及其他全局项。")

    # 初始化全局状态（双向绑定）
    if "demo_mode" not in st.session_state: st.session_state["demo_mode"] = config.DEMO_MODE
    if "dify_url" not in st.session_state: st.session_state["dify_url"] = config.DIFY_BASE_URL
    if "dify_key" not in st.session_state: st.session_state["dify_key"] = config.DIFY_API_KEY
    if "pdf_pages" not in st.session_state: st.session_state["pdf_pages"] = "first"

    # ── Dify 配置 ──
    with st.container(border=True):
        st.markdown("#### 🔌 DIFY 连接")
        
        demo_mode = st.toggle(
            "演示模式 (打开后不调用 Dify 真实算价 API)",
            value=st.session_state["demo_mode"],
            key="set_demo_mode_toggle"
        )
        st.session_state["demo_mode"] = demo_mode

        if not demo_mode:
            dify_url = st.text_input(
                "Dify 服务地址", 
                value=st.session_state["dify_url"], 
                key="set_dify_url"
            )
            st.session_state["dify_url"] = dify_url

            dify_key = st.text_input(
                "API Key", 
                value=st.session_state["dify_key"], 
                type="password", 
                key="set_dify_key"
            )
            st.session_state["dify_key"] = dify_key
        else:
            st.markdown('<div class="demo-banner" style="padding:10px; font-size:0.9rem">✅ 演示模式已开启。任何点击计算都将生成静态模型数值，无需配置 API。</div>', unsafe_allow_html=True)

    # ── PDF 特征提取配置 ──
    with st.container(border=True):
        st.markdown("#### 📄 处理配置 (PDF 控制)")
        
        pdf_pages = st.radio(
            "PDF 转换页面控制", 
            options=["first", "all"], 
            index=0 if st.session_state["pdf_pages"] == "first" else 1, 
            key="set_pdf_pages_radio",
            format_func=lambda x: "仅第一页 (推荐，速度快)" if x == "first" else "全部转换 (适合多页图纸)"
        )
        st.session_state["pdf_pages"] = pdf_pages
        st.session_state["pdf_config"] = {"dpi": 200, "pages": pdf_pages}

    st.success("📝 配置已同步并常驻 session_state，切换页面工作流时不丢失。")


if __name__ == "__main__":
    main()
