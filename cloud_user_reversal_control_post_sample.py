# -*- coding: utf-8 -*-
"""
基层用户反转事件（reversal_control）消费示例 — 对齐 ``BaseAutoMMAgents.__get_next_command``。

流程：
1. ``async_main_with_websocket`` 连接云端机器人；
2. 循环 ``wait_for_user_reversal``，解析 ``resId`` / ``text`` / ``viewId``；
3. 按指令类型打印分发结果（模拟 Agent 主循环）。

外部可用 ``wy_robot_reversal_heartbeat_websocket.py`` 或 UI 上抛事件唤醒本脚本。

运行（CloudEngine 根目录，PYTHONPATH 含 EngineCore）::

    python test/cloud_user_reversal_control_post_sample.py

环境变量（可选）::
    REVERSAL_WS_URL=ws://127.0.0.1:8765
    REVERSAL_TARGET_ID=robot_target_id2
    REVERSAL_WAIT_TIMEOUT_SEC=120
    REVERSAL_MAX_COMMANDS=0          # 0=一直等待；>0 则处理 N 条后退出
    REVERSAL_SELF_DEMO_POST=1        # 自测：连接后 2s 本地 post 一条 ASK_LARGE_MODE
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from typing import Any, Dict, Optional, Tuple

from engine_core import finish_script
from engine_core.app import async_main_with_websocket
from engine_core.engine_bridge_remote.user_reversal_control import (
    common_user_reversal_control,
    wait_for_user_reversal,
)
from engine_core.engine_manager import client_device_manager
from engine_core.engine_route.cloud_engine_context import cloud_engine_context
from engine_core.logger import logger

# --- reversal_control 协议（与 qt_bridge_facade / Android CloudAppScriptApi 一致）---
VIEW_ID_REVERSAL_CONTROL = "reversal_control"
RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"
RES_PLANNING_ENSURE = "EVENT_PLANNING_ENSURE"
RES_PLANNING_REPLAY = "EVENT_PLANNING_REPLAY"

_KNOWN_RES_IDS = frozenset(
    {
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
    }
)

WS_URL = os.environ.get("REVERSAL_WS_URL", "ws://0.0.0.0:8765").strip()
TARGET_ID = os.environ.get("REVERSAL_TARGET_ID", "robot_target_id2").strip()
WAIT_TIMEOUT_SEC = float(os.environ.get("REVERSAL_WAIT_TIMEOUT_SEC", "120"))
MAX_COMMANDS = int(os.environ.get("REVERSAL_MAX_COMMANDS", "0") or 0)
SELF_DEMO_POST = os.environ.get("REVERSAL_SELF_DEMO_POST", "").strip() in ("1", "true", "yes")


def _random_view_id() -> str:
    return uuid.uuid4().hex[:12]


def string_to_action_type(value: str) -> str:
    """将 resId 字符串映射为已知动作类型（未知则原样返回）。"""
    res_id = str(value or "").strip()
    if res_id in _KNOWN_RES_IDS:
        return res_id
    if not res_id:
        return ""
    logger.warning("未知 resId=%r，按原值透传", res_id)
    return res_id


def get_next_reversal_command(
    *,
    timeout_seconds: Optional[float] = None,
) -> Tuple[str, str, str]:
    """
    获取用户下一步指令（对齐 ``BaseAutoMMAgents.__get_next_command``）。

    :return: ``(action_type, action_text, action_view)``
    """
    logger.info("waiting user_reversal :")
    user_reversal = wait_for_user_reversal(timeout_seconds=timeout_seconds)
    if user_reversal is None:
        return "", "", ""
    logger.info("user_reversal : %s", user_reversal)
    action_type = string_to_action_type(user_reversal.get("resId"))
    action_text = str(user_reversal.get("text") or "")
    action_view = str(user_reversal.get("viewId") or _random_view_id())
    return action_type, action_text, action_view


def dispatch_reversal_command(action_type: str, action_text: str, action_view: str) -> None:
    """示例分发：仅打印；真实 Agent 在此 switch action_type。"""
    logger.info(
        "dispatch reversal command type=%s view=%s text=%s",
        action_type,
        action_view,
        action_text[:200] if len(action_text) > 200 else action_text,
    )
    if action_type == RES_ASK_LARGE_MODE:
        logger.info("[ASK_LARGE_MODE] 用户大模型提问: %s", action_text)
    elif action_type == RES_PLANNING_ENSURE:
        logger.info("[EVENT_PLANNING_ENSURE] 用户确认规划: %s", action_text)
    elif action_type == RES_PLANNING_REPLAY:
        logger.info("[EVENT_PLANNING_REPLAY] 用户要求重规划: %s", action_text)
    elif not action_type:
        logger.info("[empty] 未收到有效指令")
    else:
        logger.info("[%s] 其他指令", action_type)


def _post_demo_reversal_control(res_id: str, text: str) -> None:
    """自测用：进程内上抛一条 reversal_control（唤醒 wait_for_user_reversal）。"""
    params: Dict[str, Any] = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": res_id,
        "text": text,
    }
    logger.info("SELF_DEMO post common_user_reversal_control params=%s", params)
    common_user_reversal_control(params)


def _start_self_demo_poster() -> None:
    def _worker() -> None:
        time.sleep(2.0)
        _post_demo_reversal_control(RES_ASK_LARGE_MODE, "来自 sample 的自测提问：帮我打开淘宝")

    threading.Thread(target=_worker, name="reversal-self-demo", daemon=True).start()


def switch_webdriver_robot() -> None:
    try:
        robot_clients = client_device_manager.engine_robot_clients.get(
            cloud_engine_context.current_devices_id, {}
        )
        for robot_type in robot_clients:
            if str(robot_type).endswith("Webdriver"):
                client_device_manager.switch_controller_robot(robot_type)
                logger.info("switch webdriver robot ok: %s", robot_type)
                return
        client_device_manager.switch_engine_context_by_type(engine_type="webdriver")
        logger.info("switch webdriver robot ok (fallback)")
    except BaseException as exc:
        logger.warning("switch webdriver skipped: %s", exc)


def run_reversal_command_loop() -> None:
    """主循环：反复 wait → parse → dispatch。"""
    handled = 0
    while True:
        if MAX_COMMANDS > 0 and handled >= MAX_COMMANDS:
            logger.info("已达 REVERSAL_MAX_COMMANDS=%s，退出", MAX_COMMANDS)
            break
        action_type, action_text, action_view = get_next_reversal_command(
            timeout_seconds=WAIT_TIMEOUT_SEC,
        )
        if not action_type and not action_text:
            logger.info("wait_for_user_reversal 超时或空结果，退出循环")
            break
        dispatch_reversal_command(action_type, action_text, action_view)
        handled += 1


if __name__ == "__main__":
    try:
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL, logger_switch=True, role="robot")
        switch_webdriver_robot()
        if SELF_DEMO_POST:
            _start_self_demo_poster()
        run_reversal_command_loop()
    except BaseException as exc:
        logger.error("reversal_control sample failed: %s", exc)
        raise
    finally:
        finish_script(
            json.dumps(
                {
                    "AutoAi": {
                        "completionProgress": 100,
                        "msg": "reversal_control wait sample finished",
                        "taskStatus": True,
                    }
                },
                ensure_ascii=False,
            )
        )
