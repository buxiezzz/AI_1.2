#!/bin/bash

# =================================================================
# 图纸智能核价系统 - 一键关闭脚本 (stop.sh)
# 适用于：Linux/macOS 部署环境
# =================================================================

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # 无颜色

PID_FILE=".streamlit.pid"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    echo -e "${YELLOW}🛑 正在关闭 Streamlit 应用 (PID: $PID)...${NC}"
    kill "$PID" 2>/dev/null
    rm -f "$PID_FILE"
    echo -e "${GREEN}✅ 应用已成功停止。${NC}"
else
    echo -e "${YELLOW}⚠️ 未找到 $PID_FILE 文件，尝试通过名称进行强制清理关闭...${NC}"
    pkill -f "streamlit run app.py" 2>/dev/null
    echo -e "${GREEN}✅ 应用已停止。${NC}"
fi
