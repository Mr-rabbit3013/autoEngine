# -*- coding:utf-8 -*-
"""状态查询 API 端点"""
from fastapi import APIRouter

from agent_service.schemas.task import EngineStatusResponse
from agent_service.agent.engine_context_adapter import get_engine_context_adapter
from agent_service.agent.reversal_manager import get_reversal_manager

router = APIRouter()


@router.get("/status", response_model=EngineStatusResponse, summary="查询引擎状态")
async def get_engine_status():
    """查询与引擎服务的连接状态"""
    adapter = get_engine_context_adapter()
    connected = adapter.is_connected() if adapter else False
    return EngineStatusResponse(
        connected=connected,
        ws_url=adapter.ws_url if adapter else None,
        target_id=adapter.target_id if adapter else None,
    )


@router.get("/heartbeat", summary="心跳检查")
async def heartbeat():
    """服务心跳检查"""
    adapter = get_engine_context_adapter()
    manager = get_reversal_manager()
    return {
        "agent_service": "healthy",
        "engine_connected": adapter.is_connected() if adapter else False,
        "sys_callbacks_count": len(manager.get_system_callbacks()) if manager else 0,
        "event_history_count": len(manager.get_event_history(limit=9999)) if manager else 0,
    }