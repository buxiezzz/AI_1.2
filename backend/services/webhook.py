import requests
import json
import logging
from typing import Dict, Any, List
from core.config import settings
from pydantic import BaseModel

logger = logging.getLogger(__name__)

def send_n8n_webhook(action: str, category: str, data: Any) -> bool:
    """
    发送数据到 n8n webhook
    :param action: 动作类型，如 'create', 'update', 'batch'
    :param category: 数据类别，如 'materials', 'machining', 'outsource'
    :param data: 具体的数据项或数据列表
    """
    webhook_url = settings.N8N_WEBHOOK_URL
    if not webhook_url:
        logger.debug("n8n Webhook URL is not configured, skipping sync.")
        return False

    payload = {
        "action": action,
        "category": category,
        "data": data if isinstance(data, (list, dict)) else data.model_dump() if isinstance(data, BaseModel) else data
    }

    try:
        response = requests.post(
            webhook_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=5  # 设置较短的超时时间，避免阻塞主线程
        )
        response.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to send webhook to n8n: {str(e)}")
        # 根据业务需求，通常 webhook 失败不应阻断主业务流程
        return False
