# -*- coding:utf-8 -*-
"""反控事件 API 端点"""
import asyncio
import threading
from typing import Optional

from fastapi import APIRouter, HTTPException

from agent_service.schemas.reversal import (
    SysReversalRequest, SysReversalResponse,
    UserReversalRequest, UserReversalResponse,
    UserReversalWaitRequest, UserReversalWaitResponse,
    ReversalEventListResponse,
)
from agent_service.agent.reversal_manager import get_reversal_manager

router = APIRouter()


@router.post("/sys", response_model=SysReversalResponse, summary="触发系统级反控事件")
async def trigger_sys_reversal(req: SysReversalRequest):
    """
    触发系统级反控回调 (common_sys_reversal_callback)。
    通过 EngineBridgeClient 发送 eventAction 到引擎服务，
    同时触发本地注册的系统级回调。
    """
    manager = get_reversal_manager()
    result = manager.trigger_sys_reversal(
        res_id=req.res_id,
        text=req.text,
        view_id=req.view_id,
        source="api",
    )
    return SysReversalResponse(
        ok=result.get("ok", False),
        res_id=result.get("resId", ""),
        error=result.get("error"),
    )


@router.post("/user", response_model=UserReversalResponse, summary="触发用户级反控事件")
async def trigger_user_reversal(req: UserReversalRequest):
    """
    触发用户级反控事件 (common_user_reversal_control)。
    通过 EngineBridgeClient 发送 eventAction 到引擎服务，
    同时唤醒本地等待中的 wait_for_user_reversal。
    """
    manager = get_reversal_manager()
    result = manager.trigger_user_reversal(
        res_id=req.res_id,
        text=req.text,
        view_id=req.view_id,
        source="api",
    )
    return UserReversalResponse(
        ok=result.get("ok", False),
        res_id=result.get("resId", ""),
        error=result.get("error"),
    )


@router.post("/wait", response_model=UserReversalWaitResponse, summary="等待用户级反控事件")
async def wait_for_user_reversal(req: UserReversalWaitRequest):
    """
    阻塞等待用户级反控事件，直到超时或收到事件。
    注意：此 API 会阻塞当前请求，超时时间不宜太长。
    """
    manager = get_reversal_manager()

    # 在线程池中执行阻塞等待
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        manager.wait_for_user_reversal,
        req.timeout_seconds,
    )

    if result is None:
        return UserReversalWaitResponse(ok=False, timeout=True)
    else:
        return UserReversalWaitResponse(ok=True, result=result, timeout=False)


@router.get("/events", response_model=ReversalEventListResponse, summary="查询反控事件历史")
async def list_reversal_events(limit: int = 20):
    """获取最近的反控事件历史记录"""
    manager = get_reversal_manager()
    events = manager.get_event_history(limit=limit)
    return ReversalEventListResponse(events=events, total=len(events))


@router.delete("/events", summary="清空反控事件历史")
async def clear_reversal_events():
    """清空反控事件历史记录"""
    manager = get_reversal_manager()
    manager.clear_event_history()
    return {"ok": True, "message": "事件历史已清空"}