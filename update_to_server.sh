#!/bin/bash
# =====================================================================
# AI智能核价平台 - 一键更新同步脚本 (本地 -> 10.20.108.182)
# =====================================================================

SERVER_IP="10.20.108.182"
SERVER_USER="root"
SERVER_PATH="/var/www/ai_price"

echo "🚀 开始本地构建前端静态文件..."
cd frontend
if [ ! -d "node_modules" ]; then
  echo "📦 未检测到 node_modules，正在安装依赖..."
  npm install
fi

npx vite build
if [ $? -ne 0 ]; then
  echo "❌ 前端构建失败，停止更新！"
  exit 1
fi
cd ..

echo "📤 正在同步前端文件到服务器..."
scp -r frontend/dist/* ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/frontend/

echo "📤 正在同步后端代码到服务器..."
# 注意：排除本地的虚拟环境 .venv 和缓存 __pycache__
scp -r backend/* ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/backend/

echo "🔄 正在重启服务器端的后台服务..."
ssh ${SERVER_USER}@${SERVER_IP} "systemctl restart ai_price_backend"

echo "✅ 更新完成！"
echo "👉 访问地址: http://${SERVER_IP}:8080"
