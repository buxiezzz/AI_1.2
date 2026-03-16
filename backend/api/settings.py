from fastapi import APIRouter
from core.config import settings
from pydantic import BaseModel

router = APIRouter()

class SettingsUpdate(BaseModel):
    demo_mode: bool
    dify_base_url: str
    dify_api_key: str

@router.get("")
def get_current_settings():
    return {
        "demo_mode": settings.DEMO_MODE,
        "dify_base_url": settings.DIFY_BASE_URL,
        "dify_api_key": settings.DIFY_API_KEY
    }

@router.put("")
def update_current_settings(data: SettingsUpdate):
    settings.DEMO_MODE = data.demo_mode
    settings.DIFY_BASE_URL = data.dify_base_url
    settings.DIFY_API_KEY = data.dify_api_key
    return {"message": "配置已在内存中生效（重启将恢复默认）"}
