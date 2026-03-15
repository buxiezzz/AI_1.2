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
    st.markdown("### 📜 核价历史记录")

    history = db.load_pricing_history(limit=500)

    if not history:
        st.info("暂无历史核价记录，完成一次核价后将自动记录。")
        return

    # ── 摘要指标 ──
    df_all = pd.DataFrame(history)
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

    # ── 筛选栏 ──
    col_search, col_date = st.columns([3, 2])
    with col_search:
         keyword = st.text_input("🔍 搜索零件名/材料/文件名", placeholder="输入关键词...", key="hist_search")
    with col_date:
         date_filter = st.selectbox(
             "时间范围",
             ["全部", "今天", "近3天", "近7天", "近30天"],
             key="hist_date_filter"
         )

    df = df_all.copy()
    if keyword:
         kw = keyword.lower()
         mask = (
             df["part_name"].fillna("").str.lower().str.contains(kw) |
             df["material"].fillna("").str.lower().str.contains(kw) |
             df["file_name"].fillna("").str.lower().str.contains(kw)
         )
         df = df[mask]

    if date_filter != "全部":
         delta_map = {"今天": 1, "近3天": 3, "近7天": 7, "近30天": 30}
         cutoff = (_dt.now() - timedelta(days=delta_map.get(date_filter, 30))).strftime("%Y-%m-%d %H:%M:%S")
         df = df[df["created_at"] >= cutoff]

    st.caption(f"共 {len(df)} 条记录（总 {len(df_all)} 条）")
    if df.empty:
         st.info("没有符合条件的记录。")
         return

    display_cols = {
         "created_at": "核价时间", "part_name": "零件名称", "file_name": "图纸文件",
         "material": "材质", "surface_treatment": "表面处理",
         "quantity": "数量", "unit_price": "单价(元)", "total_price": "小计(元)",
    }
    df_show = df[list(display_cols.keys())].rename(columns=display_cols).reset_index(drop=True)
    df_show["单价(元)"] = df["unit_price"].values
    df_show["小计(元)"] = df["total_price"].values

    selected_rows = st.dataframe(
         df_show, use_container_width=True, hide_index=True,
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

    st.markdown("---")
    act_col1, act_col2, _ = st.columns([2, 2, 4])
    with act_col1:
         export_df = df[list(display_cols.keys())].rename(columns=display_cols)
         export_df["单价(元)"] = df["unit_price"].values
         export_df["小计(元)"] = df["total_price"].values
         excel_bytes = df_to_excel_bytes(export_df)
         st.download_button(
             label="📥 导出 Excel", data=excel_bytes,
             file_name="核价历史记录.xlsx",
             mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             use_container_width=True,
         )
    with act_col2:
         if st.button("🗑️ 清空全部历史", type="secondary", use_container_width=True, key="clear_hist_btn"):
             db.clear_pricing_history()
             st.toast("✅ 历史记录已清空")
             st.rerun()


if __name__ == "__main__":
    main()
