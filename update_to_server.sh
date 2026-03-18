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

echo "📤 正在同步后端代码到服务器 (防止本地数据库覆盖)..."
# 🚀 使用 rsync 并排除本地 .db、.venv、缓存等文件，确保线上数据安全
if command -v rsync >/dev/null 2>&1; then
  rsync -avz --exclude='*.db' --exclude='__pycache__' --exclude='.venv' backend/ ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/backend/
else
  echo "⚠️  本地未检测到 rsync，退回使用 scp (请手动规避覆盖线上 .db 文件)..."
  scp -r backend/* ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/backend/
fi

echo "🔄 正在重启服务器端的后台服务..."
# 🚀 涵盖主 FastIA 和异步 Celery 算力守护进程（若您开启了 systemd）
ssh ${SERVER_USER}@${SERVER_IP} "systemctl restart ai_price_backend; systemctl restart ai_price_celery || echo '⚠️  未检测到 ai_price_celery，请确保算力后台同步重启'"

echo "✅ 更新完成！"
echo "👉 访问地址: http://${SERVER_IP}:8080"
