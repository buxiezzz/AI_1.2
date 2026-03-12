"""
配置管理模块
从 .env 文件读取配置，提供默认值
"""
import os
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


class Config:
    """应用配置类"""

    # Dify API 配置
    DIFY_BASE_URL: str = os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")
    DIFY_API_KEY: str = os.getenv("DIFY_API_KEY", "")
    API_TIMEOUT: int = int(os.getenv("API_TIMEOUT", "120"))

    # 演示模式（无 Dify 服务时使用随机数据演示）
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() == "true"

    # 支持上传的文件格式
    SUPPORTED_TYPES: list = ["pdf", "png", "jpg", "jpeg", "webp", "tiff", "bmp"]

    # BOM 表列名映射
    BOM_COLUMNS: dict = {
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


config = Config()
