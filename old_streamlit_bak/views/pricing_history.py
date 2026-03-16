"""
📜 核价历史视图
"""
import streamlit as st
import pandas as pd
import sqlite3
import json
from datetime import datetime as _dt, timedelta
import database as db
from components import render_detail_card
from utils import df_to_excel_bytes


def main():
    history = db.load_pricing_history(limit=500)

    if not history:
        st.markdown("### 📜 核价历史记录")
        st.info("暂无历史核价记录，完成一次核价后将自动记录。")
        return

    df_all = pd.DataFrame(history)

    # ── Controller 逻辑前置 ──
    keyword = st.session_state.get("hist_search", "")
    date_range = st.session_state.get("hist_date_range", [])

    df = df_all.copy()
    if keyword:
        kw = keyword.lower()
        mask = (
            df["part_name"].fillna("").str.lower().str.contains(kw) |
            df["material"].fillna("").str.lower().str.contains(kw) |
            df["file_name"].fillna("").str.lower().str.contains(kw)
        )
        df = df[mask]

    # 日历范围筛选逻辑
    if date_range and isinstance(date_range, (list, tuple)) and len(date_range) > 0:
        start_d = date_range[0]
        if len(date_range) == 2:
            end_d = date_range[1]
            # 补齐时分秒来进行精确的 SQL 匹配
            start_str = start_d.strftime("%Y-%m-%d 00:00:00")
            end_str = (end_d + timedelta(days=1)).strftime("%Y-%m-%d 00:00:00")
            df = df[(df["created_at"] >= start_str) & (df["created_at"] < end_str)]
        else:
            # 用户仅点击了起始日期，未点击结束日期，暂时单日查看
            start_str = start_d.strftime("%Y-%m-%d 00:00:00")
            end_str = (start_d + timedelta(days=1)).strftime("%Y-%m-%d 00:00:00")
            df = df[(df["created_at"] >= start_str) & (df["created_at"] < end_str)]

    display_cols = {
        "created_at": "核价时间", "part_name": "零件名称", "file_name": "图纸文件",
        "material": "材质", "surface_treatment": "表面处理",
        "quantity": "数量", "unit_price": "单价(元)", "total_price": "小计(元)",
    }

    # ── 1. 顶部标题 ──
    st.markdown("### 📜 核价历史记录")

    # ── 2. 摘要指标 ──
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("总记录数", len(df_all))
    with c2:
        avg_price = df_all["unit_price"].dropna().mean()
        st.metric("平均单价", f"¥ {avg_price:,.2f}" if pd.notna(avg_price) else "—")
    with c3:
        total_sum = df_all["total_price"].dropna().sum()
        st.metric("历史累计金额", f"¥ {total_sum:,.2f}")

    st.markdown("---")

    # ── 3. 联合筛选 & 操作工具栏（一行流排布） ──
    col_search, col_date, col_exp, col_clear = st.columns([4.5, 2.5, 1.5, 1.5], gap="small")
    
    with col_search:
        st.text_input("🔍", placeholder="搜索零件名/材质/图纸...", key="hist_search", label_visibility="collapsed")
        
    with col_date:
        # 使用 st.date_input 选择范围，value=() 代表初始为空（显示“选择日期”）
        st.date_input("日期范围", value=(), key="hist_date_range", label_visibility="collapsed")

    with col_exp:
        if not df.empty:
            export_df = df[list(display_cols.keys())].rename(columns=display_cols)
            export_df["单价(元)"] = df["unit_price"].values
            export_df["小计(元)"] = df["total_price"].values
            excel_bytes = df_to_excel_bytes(export_df)
            st.download_button(
                label="📥 导出", data=excel_bytes,
                file_name="核价历史记录.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="hist_export_btn",
                help="导出当前已被筛选过滤出的结果"
            )
        else:
            st.button("📥 导出", disabled=True, use_container_width=True, key="hist_export_btn_dis")

    with col_clear:
        if st.button("🗑️ 清空", type="secondary", use_container_width=True, key="clear_hist_btn"):
            db.clear_pricing_history()
            st.toast("✅ 历史记录已清空")
            st.rerun()

    st.caption(f"共计 {len(df)} 条记录（总 {len(df_all)} 条）")
    if df.empty:
        st.info("没有符合条件的记录。")
        return

    # ── 4. 表格 + 内滚 ──
    df_show = df[list(display_cols.keys())].rename(columns=display_cols).reset_index(drop=True)
    df_show["单价(元)"] = df["unit_price"].values
    df_show["小计(元)"] = df["total_price"].values

    selected_rows = st.dataframe(
        df_show, use_container_width=True, hide_index=True, height=420,
        on_select="rerun", selection_mode="single-row", key="hist_table",
        column_config={
            "单价(元)": st.column_config.NumberColumn("单价(元)", format="¥ %.2f"),
            "小计(元)": st.column_config.NumberColumn("小计(元)", format="¥ %.2f"),
        }
    )

    sel = selected_rows.selection.get("rows", []) if selected_rows else []
    if sel:
        try:
            conn_temp = sqlite3.connect(db.DB_PATH)
            conn_temp.row_factory = sqlite3.Row
            record_id = int(df.iloc[sel[0]]["id"])
            full_row = conn_temp.execute(
                "SELECT raw_json FROM pricing_history WHERE id=?", [record_id]
            ).fetchone()
            conn_temp.close()
            if full_row and full_row["raw_json"]:
                full_result = json.loads(full_row["raw_json"])
                st.markdown("#### 📋 详细核价卡片")
                render_detail_card(full_result)
        except Exception as _e:
            st.warning(f"无法加载详情：{_e}")


if __name__ == "__main__":
    main()
