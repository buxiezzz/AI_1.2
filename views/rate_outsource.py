"""
🏭 外加工单价库维护视图
"""
import streamlit as st
from components import _rate_table_editor, _init_rate_library


def main():
    _init_rate_library()
    
    with st.container(border=True):
        st.markdown("#### 🏭 外加工单价库")
        st.caption("第三方委外项目的单价维护，如表面处理、热处理等。")
        _rate_table_editor(
            "lib_outsource",
            [("name", "委外项目"), ("unit", "单位"), ("price", "单价(元)")],
            "新增外加工项"
        )


if __name__ == "__main__":
    main()
