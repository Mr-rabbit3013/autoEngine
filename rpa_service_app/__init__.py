# -*- coding:utf-8 -*-
"""
rpa_service_app — RPA 业务模块集合

每个子目录是一个业务模块，包含:
  - xxx_module.py: 业务函数，可被 invoke_native_method 远程调用
  - xxx_remote_object.py: 远程对象类，可被 @called_remote_function 调用

已注册模块:
  - card_game: 棋牌斗地主记牌器
  - reversal_control: 反控消息解析与触发逻辑 (系统级 + 用户级)
  - game_hall: 棋牌游戏大厅入口 (启动app + OCR点击, 带前后截图)

统一日志:
  - 通过 logger 模块使用统一的日志配置
  - 日志文件: {tempdir}/rpa_service_app/rpa_service_app_{date}.log
"""

# 统一日志模块
from rpa_service_app.logger import logger as app_logger

from rpa_service_app.card_game import (
    DeviceDeck,
    CardDeckManager,
    CardCounterRemoteObject,
    start_deck,
    reset_deck,
    calc_remaining_cards,
    calc_my_hand_remaining,
    get_card_stats,
    get_opponent_remaining,
    get_my_hand,
    set_played_cards,
    set_my_hand_cards,
    remove_deck,
    list_decks,
    get_card_ranks,
)

from rpa_service_app.reversal_control import (
    SysReversalHandler,
    UserReversalHandler,
    ReversalControlRemoteObject,
    sys_reversal_handler,
    user_reversal_handler,
    KNOWN_SYS_RES_IDS,
    KNOWN_USER_RES_IDS,
    get_reversal_status,
    list_known_res_ids,
    register_sys_handler,
    register_user_handler,
)

from rpa_service_app.game_hall import (
    enter_game_hall,
    GameEntryRemoteObject,
    take_screenshot,
    take_before_screenshot,
    take_after_screenshot,
)

__all__ = [
    # 统一日志
    "app_logger",
    # card_game
    "DeviceDeck",
    "CardDeckManager",
    "CardCounterRemoteObject",
    "start_deck",
    "reset_deck",
    "calc_remaining_cards",
    "calc_my_hand_remaining",
    "get_card_stats",
    "get_opponent_remaining",
    "get_my_hand",
    "set_played_cards",
    "set_my_hand_cards",
    "remove_deck",
    "list_decks",
    "get_card_ranks",
    # reversal_control
    "SysReversalHandler",
    "UserReversalHandler",
    "ReversalControlRemoteObject",
    "sys_reversal_handler",
    "user_reversal_handler",
    "KNOWN_SYS_RES_IDS",
    "KNOWN_USER_RES_IDS",
    "get_reversal_status",
    "list_known_res_ids",
    "register_sys_handler",
    "register_user_handler",
    # game_hall
    "enter_game_hall",
    "GameEntryRemoteObject",
    "take_screenshot",
    "take_before_screenshot",
    "take_after_screenshot",
]