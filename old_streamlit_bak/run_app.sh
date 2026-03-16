#!/bin/bash

# ─────────────────────────────────────────────
# 一键启动 FastAPI + Vue 3 定价助手应用
# ─────────────────────────────────────────────

# 获取脚本所在目录
BASE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$BASE_DIR"

echo "🚀 [1/3] 正在启动 FastAPI 后端 (端口 8000)..."

# 如果本地有名为 .venv 的虚拟环境，则激活它
if [ -d "$BASE_DIR/.venv" ]; then
    source "$BASE_DIR/.venv/bin/activate"
fi

# 在后台启动后端
cd "$BASE_DIR/backend"
if [ ! -f "requirements.txt" ]; then
    echo "⚠️ 未找到 backend/requirements.txt"
fi

# 启动 uvicorn
nohup uvicorn main:app --host 0.0.0.0 --port 8000 > "$BASE_DIR/backend_server.log" 2>&1 &
BACKEND_PID=$!
echo "✅ 后端已在后台运行 (PID: $BACKEND_PID)。日志输出：backend_server.log"

echo "------------------------------------------------"

echo "🚀 [2/3] 正在启动 Vite 前端..."
cd "$BASE_DIR/frontend"

# 在后台启动前端
nohup npm run dev > "$BASE_DIR/frontend_server.log" 2>&1 &
FRONTEND_PID=$!
echo "✅ 前端已在后台运行 (PID: $FRONTEND_PID)。日志输出：frontend_server.log"

echo "------------------------------------------------"
echo "🚀 [3/3] 启动完成！"
echo "👉 后端 API 地址：http://localhost:8000/docs (Swagger UI)"
echo "👉 前端访问地址：http://localhost:5173"
echo "------------------------------------------------"
echo "💡 提示：若要终止程序，可运行以下命令："
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo "   或者：pkill -f 'uvicorn' && pkill -f 'vite'"
echo "------------------------------------------------"
