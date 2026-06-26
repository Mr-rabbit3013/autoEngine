# -*- coding:utf-8 -*-
"""
Agent 业务模块 — 可被 invoke_native_method 远程调用的业务函数

远程调用示例:
  invoke_native_method(
      className='agent_client.agent_module',
      methodName='submit_agent_task',
      params=['帮我打开淘宝']
  )
"""
import json
import threading
import time
from typing import Any, Dict, List, Optional

# 视图 ID 常量
VIEW_ID_REVERSAL_CONTROL = "reversal_control"

RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"
RES_PLANNING_ENSURE = "EVENT_PLANNING_ENSURE"
RES_PLANNING_REPLAY = "EVENT_PLANNING_REPLAY"
RES_BUSY = "BUSY"

KNOWN_RES_IDS = frozenset({
    RES_ASK_LARGE_MODE,
    RES_PLANNING_ENSURE,
    RES_PLANNING_REPLAY,
    "EVENT_MAKE_QT_SCRIPT",
    "EVENT_MAKE_PERSONAL_SCRIPT",
    "EVENT_REPLAY_PERSONAL_SCRIPT",
    "EVENT_TEST_PLUGIN",
    "EVENT_REPLAY_PLUGIN",
    "EVENT_SWITCH_SESSION",
    "EVENT_CREATE_SESSION",
    RES_BUSY,
})


# ============================================================
# 全局任务存储
# ============================================================
class AgentTaskStore:
    """内存任务存储"""
    _tasks: Dict[str, Dict[str, Any]] = {}
    _lock = threading.Lock()
    _task_counter = 0

    @classmethod
    def create_task(cls, instruction: str, task_type: str = "autonomous") -> str:
        with cls._lock:
            cls._task_counter += 1
            task_id = "task_{}_{}".format(int(time.time() * 1000), cls._task_counter)
            cls._tasks[task_id] = {
                "task_id": task_id,
                "instruction": instruction,
                "task_type": task_type,
                "status": "pending",
                "created_at": time.time(),
                "updated_at": time.time(),
                "result": None,
                "logs": [],
            }
            return task_id

    @classmethod
    def get_task(cls, task_id: str) -> Optional[Dict[str, Any]]:
        with cls._lock:
            return cls._tasks.get(task_id)

    @classmethod
    def update_task(cls, task_id: str, **kwargs) -> bool:
        with cls._lock:
            if task_id not in cls._tasks:
                return False
            cls._tasks[task_id].update(kwargs)
            cls._tasks[task_id]["updated_at"] = time.time()
            return True

    @classmethod
    def list_tasks(cls, limit: int = 20) -> List[Dict[str, Any]]:
        with cls._lock:
            sorted_tasks = sorted(
                cls._tasks.values(),
                key=lambda x: x.get("updated_at", 0),
                reverse=True,
            )
            return sorted_tasks[:limit]


_task_store = AgentTaskStore()


# ============================================================
# 业务函数: 任务管理
# ============================================================
def submit_agent_task(instruction: str, task_type: str = "autonomous") -> str:
    """提交 Agent 任务，返回 task_id"""
    task_id = AgentTaskStore.create_task(instruction, task_type)

    def _run_task():
        task = AgentTaskStore.get_task(task_id)
        if not task:
            return
        try:
            AgentTaskStore.update_task(task_id, status="running", logs=["开始执行任务..."])
            time.sleep(0.5)
            result_text = "任务执行完成: {}".format(instruction)
            AgentTaskStore.update_task(
                task_id,
                status="completed",
                result={"message": result_text, "success": True},
                logs=task.get("logs", []) + ["任务执行完成"],
            )
        except Exception as e:
            AgentTaskStore.update_task(
                task_id,
                status="failed",
                result={"message": str(e), "success": False},
            )

    thread = threading.Thread(target=_run_task, daemon=True)
    thread.start()
    return task_id


def get_task_status(task_id: str) -> Dict[str, Any]:
    """查询任务状态"""
    task = AgentTaskStore.get_task(task_id)
    if task is None:
        return {"error": "task not found", "task_id": task_id}
    return {
        "task_id": task["task_id"],
        "status": task["status"],
        "instruction": task["instruction"],
        "result": task.get("result"),
        "logs": task.get("logs", []),
    }


def list_agent_tasks(limit: int = 20) -> List[Dict[str, Any]]:
    """列出最近的任务"""
    return AgentTaskStore.list_tasks(limit)


# ============================================================
# 业务函数: 反控触发
# ============================================================
def trigger_sys_reversal(res_id: str, text: str) -> Dict[str, Any]:
    """触发系统级反控回调"""
    try:
        from engine_core.client_devices_manager import client_device_manager
        params = {
            "viewId": VIEW_ID_REVERSAL_CONTROL,
            "resId": str(res_id or "").strip(),
            "text": str(text or ""),
        }
        client_device_manager.call_event_handler("common_sys_reversal_callback", params)
        return {"ok": True, "resId": res_id, "message": "系统反控已触发"}
    except Exception as e:
        return {"ok": False, "resId": res_id, "error": str(e)}


def trigger_user_reversal(res_id: str, text: str) -> Dict[str, Any]:
    """触发用户级反控事件"""
    try:
        from auto_engine_client.models.action_event_model import ActionEventModel
        from auto_engine_client.cloud_engine_core import CloudEngineCore

        params = {
            "viewId": VIEW_ID_REVERSAL_CONTROL,
            "resId": str(res_id or "").strip(),
            "text": str(text or ""),
        }

        event = ActionEventModel()
        event.data.methodName = "common_user_reversal_control"
        event.data.params = params

        engine_core = CloudEngineCore.get_instance()
        if engine_core and hasattr(engine_core, 'post_cloud_rpa_event'):
            engine_core.post_cloud_rpa_event(event)
            return {"ok": True, "resId": res_id, "message": "用户反控已触发"}
        else:
            return {"ok": False, "resId": res_id, "error": "engine_core not available"}
    except Exception as e:
        return {"ok": False, "resId": res_id, "error": str(e)}


def wait_user_reversal(timeout_seconds: float = 30.0) -> Optional[Dict[str, Any]]:
    """等待用户级反控指令"""
    try:
        from engine_core.engine_bridge_remote.user_reversal_control import (
            wait_for_user_reversal as _wait,
        )
        result = _wait(timeout_seconds=timeout_seconds)
        if result is None:
            return None
        return {
            "resId": str(result.get("resId") or ""),
            "text": str(result.get("text") or ""),
            "viewId": str(result.get("viewId") or ""),
        }
    except Exception as e:
        print("[agent_module] wait_user_reversal error: {}".format(e))
        return None


# ============================================================
# 业务函数: 引擎状态
# ============================================================
def get_engine_status() -> Dict[str, Any]:
    """获取引擎连接状态"""
    try:
        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        from engine_core.client_devices_manager import client_device_manager

        has_client = (
            hasattr(cloud_rpa_context, 'engine_current_client')
            and cloud_rpa_context.engine_current_client is not None
        )
        engine_context = client_device_manager.get_current_engine_context() if has_client else None

        return {
            "connected": has_client,
            "devices_id": getattr(cloud_rpa_context, 'current_devices_id', None),
            "engine_type": getattr(engine_context, 'engine_type', None) if engine_context else None,
        }
    except Exception as e:
        return {"connected": False, "error": str(e)}


def get_reversal_events(limit: int = 20) -> List[Dict[str, Any]]:
    """获取反控事件历史"""
    return []


__all__ = [
    "submit_agent_task",
    "get_task_status",
    "list_agent_tasks",
    "trigger_sys_reversal",
    "trigger_user_reversal",
    "wait_user_reversal",
    "get_engine_status",
    "get_reversal_events",
    "VIEW_ID_REVERSAL_CONTROL",
    "RES_ASK_LARGE_MODE",
    "RES_PLANNING_ENSURE",
    "RES_PLANNING_REPLAY",
    "RES_BUSY",
    "KNOWN_RES_IDS",
]