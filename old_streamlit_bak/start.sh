#!/bin/bash

# =================================================================
# 图纸智能核价系统 - 一键启动脚本 (start.sh)
# 适用于：Linux/macOS 部署环境
# =================================================================

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # 无颜色

echo -e "${GREEN}🚀 启动图纸智能核价系统部署脚本...${NC}"

# 1. 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ 错误: 未检测到 python3，请先安装 Python。${NC}"
    exit 1
fi

# 2. 检查并创建虚拟环境
if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}📦 未检测到虚拟环境，正在创建 .venv...${NC}"
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 错误: 创建虚拟环境失败。${NC}"
        exit 1
    fi
fi

# 3. 激活虚拟环境并安装依赖
echo -e "${YELLOW}🔌 激活环境并同步依赖项...${NC}"
source .venv/bin/activate

if [ -f "requirements.txt" ]; then
    pip install --upgrade pip
    pip install -r requirements.txt
else
    echo -e "${RED}⚠️  警告: 未找到 requirements.txt，将尝试直接启动。${NC}"
fi

# 4. 检查必要目录
if [ ! -d "data" ]; then
    echo -e "${YELLOW}📁 创建数据存储目录 data/...${NC}"
    mkdir -p data
fi

# 5. 启动应用
PORT=8501
if [ ! -z "$1" ]; then
    PORT=$1
fi

echo -e "${GREEN}✅ 环境准备就绪！${NC}"
echo -e "${GREEN}🌐 正在后台启动 Streamlit 应用 (端口 ${PORT})...${NC}"

# 使用 nohup 后台静默启动，日志输出至 streamlit_server.log
nohup streamlit run app.py --server.port $PORT --server.headless true > streamlit_server.log 2>&1 &
echo $! > .streamlit.pid

echo -e "${GREEN}✨ 应用已启动！(PID: $(cat .streamlit.pid))${NC}"
echo -e "${YELLOW}运行日志可通过查看 streamlit_server.log 监控。${NC}"
