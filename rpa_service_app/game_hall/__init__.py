# -*- coding:utf-8 -*-
"""
game_hall — 棋牌游戏大厅入口模块

启动手机 app，通过 OCR 识别进入棋牌游戏对局。
每个状态变化操作（start_app、click）前后自动截图保存到本地。

远程调用示例:
  invoke_native_method(
      className='rpa_service_app.game_hall.game_entry_module',
      methodName='enter_game_hall',
      parameterTypes=['str'],
      params=['device_001']
  )
"""
from rpa_service_app.game_hall.game_entry_module import (
    enter_game_hall,
    close_game_app,
    start_next_round,
    ready_game,
    into_room,
    detect_game_perception,
    detect_hosted_perception,
    call_card_recognition_api,
    execute_scene_action,
    cancel_event_wait,
    enable_hosting,
    bid_landlord,
    EVENT_GAME_TURN_START,
    EVENT_GAME_RECOGNITION_ERROR,
    EVENT_GAME_OVER,
    EVENT_GAME_HOSTED,
    ACTION_PLAY,
    ACTION_PASS,
    _start_app_with_screenshot,
    _ocr_find_and_click,
)
from rpa_service_app.game_hall.game_entry_remote_object import GameEntryRemoteObject
from rpa_service_app.game_hall.screenshot_helper import (
    take_screenshot,
    take_before_screenshot,
    take_after_screenshot,
    _SCREENSHOT_BASE_DIR,
)

__all__ = [
    "enter_game_hall",
    "close_game_app",
    "start_next_round",
    "ready_game",
    "into_room",
    "detect_game_perception",
    "detect_hosted_perception",
    "call_card_recognition_api",
    "execute_scene_action",
    "cancel_event_wait",
    "enable_hosting",
    "bid_landlord",
    "EVENT_GAME_TURN_START",
    "EVENT_GAME_RECOGNITION_ERROR",
    "EVENT_GAME_OVER",
    "EVENT_GAME_HOSTED",
    "ACTION_PLAY",
    "ACTION_PASS",
    "_start_app_with_screenshot",
    "_ocr_find_and_click",
    "GameEntryRemoteObject",
    "take_screenshot",
    "take_before_screenshot",
    "take_after_screenshot",
    "_SCREENSHOT_BASE_DIR",
]