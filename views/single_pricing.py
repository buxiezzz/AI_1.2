"""
🔍 单件图纸核价视图 - 升级版
"""
import streamlit as st
import pandas as pd
from config import config
from components import (
    render_file_preview,
    process_single_file,
    render_detail_card,
    export_detail_excel,
    on_btn_click_reset_cache,
)

def main():
    demo_mode = st.session_state.get("demo_mode", True)

    # 顶部横条提示
    if demo_mode:
        st.markdown('<div class="demo-banner" style="padding:12px 24px; margin-bottom:16px;">💡 演示模式：使用随机生成数据进行界面展示</div>', unsafe_allow_html=True)

    # ── 1. 全宽顶置：上传区 ──
    with st.container(border=True):
        st.markdown("#### 📤 上传图纸")
        uploaded = st.file_uploader(
            "将图纸文件拖拽至此处，或点击选择",
            type=config.SUPPORTED_TYPES,
            accept_multiple_files=False,
            key="single_uploader",
            help="支持 PDF、PNG、JPG、JPEG、WEBP 格式",
            label_visibility="collapsed",
        )

    # ── 2. 空上传状态判断 ──
    if uploaded is None:
        st.markdown("""
        <div style="text-align:center; padding-top: 35vh; color: #94A3B8;">
            <div style="font-size: 2.5rem; margin-bottom: 8px;">📎</div>
            <div style="font-size: 0.95rem;">上传一张图纸后，AI 将自动提取特征并核算价格</div>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)  # 间距

    # ── 3. 并排展示：预览（左 1）+ 结果表单（右 2） ──
    left, right = st.columns([1, 2], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("##### 🖼️ 图纸预览")
            render_file_preview(uploaded)
            st.caption(f"文件名：{uploaded.name} | 大小：{uploaded.size / 1024:.1f} KB")

    with right:
        with st.container(border=True):
            st.markdown("##### 💡 核价参数与结果")

            cache_key = f"result_single_{uploaded.name}_{uploaded.size}"
            if cache_key not in st.session_state:
                with st.spinner("🤖 AI 正在分析图纸，请稍候..."):
                    result = process_single_file(uploaded, demo_mode)
                    st.session_state[cache_key] = result
                st.success("✅ 初始计算完成！")

            result = st.session_state[cache_key]

            st.markdown("---")
            st.markdown("#### 📝 参数复合核对")
            st.caption("以下为 AI 识别参数，您可以手动修正进行重算")

            with st.form(key=f"adjust_form_{uploaded.name}", border=False):
                lib_mat = st.session_state.get("lib_materials", [])
                options_mat = [m.get("name") for m in lib_mat] if lib_mat else []
                curr_mat = result.get("material", "未识别")
                if curr_mat not in options_mat and curr_mat != "未识别": options_mat.append(curr_mat)

                # 横排配置表单
                c1, c2, c3 = st.columns(3)
                with c1:
                    new_mat = st.selectbox("材料/材质", options=options_mat if options_mat else ["Q235-A"], index=0, key="adj_mat")
                with c2:
                    new_surface = st.text_input("表面处理/工艺", value=result.get("surface_treatment", "无"), key="adj_surface")
                with c3:
                    new_qty = st.number_input("单数数量(件)", min_value=1, value=int(result.get("quantity") or 1), step=1, key="adj_qty")

                st.markdown('<div style="text-align:right;">', unsafe_allow_html=True)
                submitted = st.form_submit_button("⚙️ 重新核算价格", type="primary", use_container_width=False)
                st.markdown('</div>', unsafe_allow_html=True)

                if submitted:
                    # 手动更新结果
                    result["material"] = new_mat
                    result["surface_treatment"] = new_surface
                    result["quantity"] = new_qty
                    # 直接算总价
                    u_p = result.get("unit_price", 0) or 0
                    result["total_price"] = round(u_p * new_qty, 2)
                    st.session_state[cache_key] = result
                    st.toast("✅ 参数已重载，自动重算总金额")

            st.markdown("---")

            # ── 显示最终卡片 ──
            render_detail_card(result)

            # 导出 / 重新核价按钮并排
            b1, b2 = st.columns(2)
            with b1:
                detail_bytes = export_detail_excel(result)
                part_name = result.get("part_name") or "零件"
                st.download_button(
                    label="📥 导出核价明细 (Excel)",
                    data=detail_bytes,
                    file_name=f"核价明细_{part_name}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    key="export_single_detail",
                )
            with b2:
                st.button(
                    "🔄 重置并重新分析", 
                    key="redo_single", 
                    use_container_width=True,
                    on_click=on_btn_click_reset_cache,
                    args=([cache_key],)
                )

if __name__ == "__main__":
    main()
