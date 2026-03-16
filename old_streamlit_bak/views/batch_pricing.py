"""
📋 批量汇总 BOM 视图
"""
import streamlit as st
import time
from datetime import datetime
from config import config
from components import (
    process_single_file,
    on_btn_click_reset_cache,
    render_detail_card,
)
from utils import results_to_dataframe, df_to_excel_bytes


def main():
    demo_mode = st.session_state.get("demo_mode", True)

    if demo_mode:
        st.markdown('<div class="demo-banner">🟡 演示模式：核价结果为随机生成数据，仅用于界面演示</div>',
                    unsafe_allow_html=True)

    # ── 上传区 ──
    with st.container(border=True):
        st.markdown("#### 📤 批量上传图纸")
        uploaded_files = st.file_uploader(
            "将多张图纸拖拽至此处，或点击选择（可多选）",
            type=config.SUPPORTED_TYPES,
            accept_multiple_files=True,
            key="batch_uploader",
            help="支持 PDF、PNG、JPG 等格式，可同时选择多个文件",
            label_visibility="collapsed",
        )

    if not uploaded_files:
        st.markdown("""
        <div style="text-align:center; padding-top: 35vh; color: rgba(148, 163, 184, 0.6);">
            <div style="font-size: 2.5rem; margin-bottom: 8px;">📦</div>
            <div style="font-size: 0.95rem;">上传多张图纸后，系统将逐张核价并生成 BOM 汇总表</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── 文件队列预览 ──
    with st.container(border=True):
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

    # ── 开始核价按钮 ──
    already_done = all(f"batch_result_{f.name}_{f.size}" in st.session_state for f in uploaded_files)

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
            st.button(
                "🗑️ 清空结果", 
                use_container_width=True, 
                key="batch_reset",
                on_click=on_btn_click_reset_cache,
                args=([f"batch_result_{f.name}_{f.size}" for f in uploaded_files],)
            )

    if start_btn:
        for f in uploaded_files:
            k = f"batch_result_{f.name}_{f.size}"
            if k in st.session_state:
                del st.session_state[k]

        progress_bar = st.progress(0, text="准备开始核价...")
        status_placeholder = st.empty()

        for i, f in enumerate(uploaded_files):
            pct = int((i / len(uploaded_files)) * 100)
            progress_bar.progress(pct, text=f"正在处理 [{i+1}/{len(uploaded_files)}]：{f.name}")
            status_placeholder.markdown(f'<span class="badge-pending">⚙️ 正在核价：{f.name}</span>', unsafe_allow_html=True)
            result = process_single_file(f, demo_mode)
            st.session_state[f"batch_result_{f.name}_{f.size}"] = result

        progress_bar.progress(100, text="✅ 全部处理完成！")
        status_placeholder.markdown(f'<span class="badge-success">✅ {len(uploaded_files)} 张图纸核价完成</span>', unsafe_allow_html=True)
        time.sleep(0.5)
        st.rerun()

    results = [st.session_state[f"batch_result_{f.name}_{f.size}"] for f in uploaded_files if f"batch_result_{f.name}_{f.size}" in st.session_state]

    if not results:
        return

    with st.container(border=True):
        st.markdown("#### 📊 BOM 核价汇总表")

        # 汇总统计
        success_count = sum(1 for r in results if "❌" not in str(r.get("status", "")))
        fail_count    = len(results) - success_count
        total_sum     = sum(float(r.get("total_price") or 0) for r in results if "❌" not in str(r.get("status", "")))

        s1, s2, s3, s4 = st.columns(4)
        for col, label, value, unit in [(s1, "图纸总数", len(results), "张"), (s2, "核价成功", success_count, "张"), (s3, "核价失败", fail_count, "张"), (s4, "合计金额", f"{total_sum:,.2f}", "元")]:
            with col:
                st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value} <span style="font-size:0.85rem; font-weight:400; color:#64748B;">{unit}</span></div></div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        df = results_to_dataframe(results)
        price_cols = ["单价（元）", "小计（元）"]
        for pc in price_cols:
             if pc in df.columns:
                 df[pc] = df[pc].apply(lambda x: f"¥ {float(x):,.2f}" if x not in (None, "", float('nan')) else "-")

        st.dataframe(df, use_container_width=True, hide_index=True, height=min(400, 60+len(results)*38))

        st.markdown("<br>", unsafe_allow_html=True)
        export_df = results_to_dataframe(results)
        excel_bytes = df_to_excel_bytes(export_df)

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

    with st.expander("🔍 查看各零件详细核价信息", expanded=False):
        for i, result in enumerate(results):
            st.markdown(f"---\n**零件 {i+1}：{result.get('file_name', '')}**")
            render_detail_card(result)


if __name__ == "__main__":
    main()
