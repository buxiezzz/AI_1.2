from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Dict

class Settings(BaseSettings):
    DIFY_BASE_URL: str = "https://api.dify.ai/v1"
    DIFY_API_KEY: str = ""
    API_TIMEOUT: int = 120
    DEMO_MODE: bool = True
    
    # n8n Webhook 配置
    N8N_WEBHOOK_URL: str = ""
    
    # Celery & Redis 异步配置
    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    UPLOAD_DIR: str = "data/uploads"
    
    SUPPORTED_TYPES: List[str] = ["pdf", "png", "jpg", "jpeg", "webp", "tiff", "bmp"]
    
    BOM_COLUMNS: Dict[str, str] = {
        "file_name": "图纸文件名",
        "part_name": "零件名称",
        "material": "材料",
        "surface_treatment": "表面处理",
        "process": "主要工序",
        "quantity": "数量",
        "unit_price": "单价（元）",
        "total_price": "小计（元）",
        "confidence": "置信度",
        "status": "处理状态",
        "notes": "备注",
    }

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        extra='ignore'  # 忽略多余的环境变量
    )

# 实例化配置
settings = Settings()
