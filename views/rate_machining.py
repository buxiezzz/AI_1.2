"""
⏱️ 工型工时库维护视图
"""
import streamlit as st
from components import _rate_table_editor, _init_rate_library


def main():
    _init_rate_library()
    
    with st.container(border=True):
        st.markdown("#### ⏱️ 工型工时库")
        st.caption("不同工种/机加件的每小时标准加工工时费用配置。")
        _rate_table_editor(
            "lib_machining",
            [("name", "工序名称"), ("unit", "单位"), ("price", "单价(元/小时)")],
            "新增工型工时"
        )


if __name__ == "__main__":
    main()
