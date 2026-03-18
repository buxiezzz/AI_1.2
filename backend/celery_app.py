import os
import sys
from celery import Celery

# 强制将上一级目录加入 Python 搜索路径，防止后台 Worker 找不到 backend 模块
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# 🚀 1. 允许从 backend.tasks 导入
sys.path.append(os.path.dirname(CURRENT_DIR))
# 🚀 2. 允许 tasks 内部使用 from core/services 等相对 backend 的模块导入
sys.path.append(CURRENT_DIR)

from core.config import settings

celery_app = Celery(
    "ai_pricing",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=False,
    include=["backend.tasks"] # 核心任务执行入口
)
