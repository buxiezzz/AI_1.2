#!/bin/bash

# ==========================================
# 🛑 武汉先惠 AI智能核价平台 - 一键停止脚本
# ==========================================

PID_FILE=".app.pid"

echo "----------------------------------------"
echo "🛑 正在准备停止 AI 智能核价平台进程..."
echo "----------------------------------------"

if [ -f "$PID_FILE" ]; then
  while IFS= read -r pid
  do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null
      echo "✅ 已杀死进程: $pid"
    else
      echo "💡 进程 $pid 已不存在，跳过。"
    fi
  done < "$PID_FILE"
  
  rm -f "$PID_FILE"
  echo "🎉 平台已完全停止 🟢"
else
  echo "💡 未检测到 .app.pid 状态文件。"
  echo "💡 尝试使用兜底清理命令："
  echo "   pkill -f 'uvicorn' && pkill -f 'vite'"
fi

# 额外防漏杀手段
pkill -f 'uvicorn backend.main:app' 2>/dev/null || true
pkill -f 'vite' 2>/dev/null || true
pkill -f 'celery' 2>/dev/null || true

echo "🟢 清理完毕。"
