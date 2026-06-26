# -*- coding:utf-8 -*-
"""反控事件请求/响应模型"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SysReversalRequest(BaseModel):
    """系统级反控触发请求"""
    res_id: str = Field(..., description="资源 ID，如 BUSY")
    text: str = Field("", description="反控文本内容")
    view_id: str = Field("reversal_control", description="视图 ID")


class SysReversalResponse(BaseModel):
    """系统级反控触发响应"""
    ok: bool = Field(..., description="是否成功")
    res_id: str = Field("", description="资源 ID")
    error: Optional[str] = Field(None, description="错误信息")


class UserReversalRequest(BaseModel):
    """用户级反控触发请求"""
    res_id: str = Field(..., description="资源 ID，如 ASK_LARGE_MODE")
    text: str = Field("", description="反控文本内容")
    view_id: str = Field("reversal_control", description="视图 ID")


class UserReversalResponse(BaseModel):
    """用户级反控触发响应"""
    ok: bool = Field(..., description="是否成功")
    res_id: str = Field("", description="资源 ID")
    error: Optional[str] = Field(None, description="错误信息")


class UserReversalWaitRequest(BaseModel):
    """等待用户级反控请求"""
    timeout_seconds: float = Field(120.0, description="等待超时秒数")


class UserReversalWaitResponse(BaseModel):
    """等待用户级反控响应"""
    ok: bool = Field(..., description="是否收到反控")
    result: Optional[Dict[str, Any]] = Field(None, description="反控结果")
    timeout: bool = Field(False, description="是否超时")


class ReversalEventItem(BaseModel):
    """反控事件历史项"""
    timestamp: float
    datetime: str
    methodName: str
    params: Dict[str, Any]
    source: str


class ReversalEventListResponse(BaseModel):
    """反控事件历史列表响应"""
    events: List[ReversalEventItem]
    total: int