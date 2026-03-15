"""
🏠 系统主页 / 看板视图
"""
import streamlit as st
import pandas as pd
import database as db


def main():
    st.markdown("### 🏠 系统主页")
    st.caption("欢迎使用图纸智能核价内部看板，以下为系统大盘概览。")

    with st.container(border=True):
        st.markdown("#### 📊 核心数据大盘")

        # 从数据库加载历史记录进行简单汇总统计
        history = db.load_pricing_history(limit=1000)
        
        if history:
            df = pd.DataFrame(history)
            total_count = len(df)
            avg_price = df["unit_price"].dropna().mean()
            total_sum = df["total_price"].dropna().sum()
        else:
            total_count = 0
            avg_price = 0.0
            total_sum = 0.0

        # 水平指标汇总
        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">累计核价单数</div>
                <div class="metric-value">{total_count} <span style="font-size: 0.85rem; font-weight: 400; color: #64748B;">单</span></div>
            </div>
            """, unsafe_allow_html=True)
        with m2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">平均核价单价</div>
                <div class="metric-value">¥ {avg_price:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
        with m3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">历史累计物料总额</div>
                <div class="metric-value" style="color:#2563EB">¥ {total_sum:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)

        # 增加底部间距，防止底层卡片边框与外层容器重合
        st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)

    # 快捷操作
    with st.container(border=True):
        st.markdown("#### ⚡ 快速开始")
        st.markdown("""
        - 点击左侧菜单 **[🔍 单件图纸核价]** 开始上传单张零件图纸，AI 将自动拆解特征并算出参考价。
        - 如有批次组件，可前往 **[📋 批量汇总 BOM]**。
        - 在右上角调整 “演示模式” 可以非连接 Dify 测试流程运行。
        """)


if __name__ == "__main__":
    main()
