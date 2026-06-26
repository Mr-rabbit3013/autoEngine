# -*- coding:utf-8 -*-
"""Agent Service 配置层"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Agent 服务全局配置"""
    APP_NAME: str = "RPA-Agent-Service"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_DEBUG: bool = True

    # 反控心跳
    REVERSAL_HEARTBEAT_INTERVAL_SEC: float = 5.0

    # LLM 配置 (GLM-5.1)
    LLM_BASE_URL: str = "http://aiapi.tcy365.net:82/v1"
    LLM_API_KEY: str = "sk-t7l1jjstIfGWX2LUjOfj2BzK04gEuGSgPXx6bVx9z5tU7UsA"
    LLM_MODEL: str = "glm-5.1"
    LLM_TEMPERATURE: float = 0.7

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()