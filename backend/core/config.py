import os
from pydantic_settings import BaseSettings
from typing import List, Dict

class Settings(BaseSettings):
    DIFY_BASE_URL: str = "https://api.dify.ai/v1"
    DIFY_API_KEY: str = ""
    API_TIMEOUT: int = 120
    DEMO_MODE: bool = True
    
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

    class Config:
        env_file = ".env"
        # 允许从环境变量覆盖
        env_file_encoding = 'utf-8'

# 实例化配置
settings = Settings()
