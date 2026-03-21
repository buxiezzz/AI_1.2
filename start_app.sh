#!/bin/bash

# ==========================================
# 🚀 武汉先惠 AI智能核价平台 - 一键启动脚本
# ==========================================

# 1. 端口参数化 (默认: 后端 8000, 前端 5173)
API_PORT=${1:-8000}
WEB_PORT=${2:-5173}

PID_FILE=".app.pid"

# 2. 状态防突检查
if [ -f "$PID_FILE" ]; then
  echo "⚠️  检测到程序可能正在运行 (存在 $PID_FILE)！"
  echo "💡 请先运行 `./stop_app.sh` 停止，或手动删除该文件再试。"
  exit 1
fi

echo "----------------------------------------"
echo "👑 正在一键启动 武汉先惠 AI智能核价平台"
echo "----------------------------------------"

# 3. 启动后端 (FastAPI)
echo "🚀 [1/4] 正在后台启动 FastAPI 后端 (端口 $API_PORT)..."
mkdir -p data
# 固定后端 DB 链路
echo "DATABASE_URL=sqlite:///./data/pricing_history.db" > backend/.env

nohup env PYTHONPATH=backend uvicorn backend.main:app --host 0.0.0.0 --port $API_PORT > backend_server.log 2>&1 &
BACKEND_PID=$!

# 新增：启动 Celery Worker (支撑图纸解析耗时任务)
echo "🚀 [2/4] 正在后台启动 Celery Worker..."
nohup env PYTHONPATH=backend celery -A backend.celery_app worker --loglevel=info > celery_worker.log 2>&1 &
CELERY_PID=$!

# 4. 链路对齐 (向前端注入环境变量)
echo "🚀 [3/4] 配套前端连接链路 (API ➡️ http://localhost:$API_PORT/api)..."
echo "VITE_API_URL=http://localhost:$API_PORT/api" > frontend/.env

# 5. 启动前端 (Vite/Vue)
echo "🚀 [4/4] 正在后台启动 Vue 3 前端 (端口 $WEB_PORT)..."
cd frontend
# 确保依赖已被安装，由于 Vite 很快，我们可以稍微等一会
nohup npx vite --port $WEB_PORT --host > ../frontend_server.log 2>&1 &
FRONTEND_PID=$!
cd ..

# 6. 保存状态
echo "$BACKEND_PID" > "$PID_FILE"
echo "$CELERY_PID" >> "$PID_FILE"
echo "$FRONTEND_PID" >> "$PID_FILE"

echo "----------------------------------------"
echo "✅ 平台已合流启动！"
echo "👉 后端 API 地址: http://localhost:$API_PORT/api"
echo "👉 前端访问地址: http://localhost:$WEB_PORT"
echo "----------------------------------------"
echo "💡 提示：若要终止程序，直接运行 ./stop_app.sh 即可。"
echo "📄 运行日志已输出至：backend_server.log 和 frontend_server.log"
