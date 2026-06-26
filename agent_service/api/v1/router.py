# -*- coding:utf-8 -*-
"""API v1 路由汇总"""
from fastapi import APIRouter

from agent_service.api.v1.endpoints import reversal, task, status, devices

api_router = APIRouter()

api_router.include_router(reversal.router, prefix="/reversal", tags=["反控事件"])
api_router.include_router(task.router, prefix="/agent", tags=["智能体任务"])
api_router.include_router(status.router, prefix="/status", tags=["状态查询"])
api_router.include_router(devices.router, prefix="/devices", tags=["设备注册"])