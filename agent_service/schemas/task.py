# -*- coding:utf-8 -*-
"""任务请求/响应模型"""
from typing import List, Optional
from pydantic import BaseModel, Field


class AgentTaskRequest(BaseModel):
    """自然语言任务请求"""
    instruction: str = Field(..., description="自然语言指令，如 '帮我打开淘宝'")
    timeout: float = Field(120.0, description="执行超时秒数")


class AgentTaskResponse(BaseModel):
    """自然语言任务响应"""
    task_id: str = Field("", description="任务 ID")
    status: str = Field("success", description="任务状态")
    message: str = Field("", description="任务结果消息")
    execution_log: List[str] = Field(default_factory=list, description="执行日志")


class EngineStatusResponse(BaseModel):
    """引擎状态响应"""
    connected: bool = Field(..., description="是否已连接引擎服务")
    ws_url: Optional[str] = Field(None, description="引擎服务 WebSocket URL")
    target_id: Optional[str] = Field(None, description="目标设备 ID")