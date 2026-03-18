#!/bin/bash
# ==========================================
# 🚀 自动核算系统 - 本地异步测试启动脚本
# ==========================================

# 1. 启动 Redis
echo "✅ [1/3] 正在启动本地 Redis 缓存队列..."
brew services start redis > /dev/null 2>&1

# 2. 检查 Celery 依赖并安装
echo "✅ [2/3] 检查并确保 Python 算力包 (Celery, Redis)..."
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m pip install celery redis > /dev/null 2>&1

# 3. 后台启动 Celery Worker
echo "✅ [3/3] 正在后台配置 Celery 算价消费者..."
nohup /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m celery -A backend.celery_app worker -l info > celery_worker.log 2>&1 &
CELERY_PID=$!

echo "----------------------------------------"
echo "👑 唤醒主程序流水线 (FastAPI + Vue 3)"
echo "----------------------------------------"
./start_app.sh

echo "----------------------------------------"
echo "✅ 本地【异步】测试环境已全链拉起！"
echo "📊 Celery 任务日志: celery_worker.log"
echo "👉 请双击或查看浏览器: http://localhost:5173"
echo "----------------------------------------"

# 顺畅解脱，不需要阻塞等候
