"""
🧠 材料价格维护视图
"""
import streamlit as st
from components import _rate_table_editor, _init_rate_library


def main():
    _init_rate_library()
    
    with st.container(border=True):
        st.markdown("#### 🧠 材料价格库")
        st.caption("维护常规板材、型材的每公斤/平方/米的基础采购单价。")
        _rate_table_editor(
            "lib_materials",
            [("name", "材料名称"), ("unit", "计价单位"), ("price", "单价(元)")],
            "新增材料项"
        )


if __name__ == "__main__":
    main()
