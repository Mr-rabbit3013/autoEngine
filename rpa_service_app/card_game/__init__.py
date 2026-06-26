# -*- coding:utf-8 -*-
"""
card_game — 棋牌游戏业务模块（多设备版）

每个设备 ID 拥有独立的牌局状态，支持并发。

远程调用示例:
  invoke_native_method(
      className='rpa_service_app.card_game.card_counter_module',
      methodName='start_deck',
      parameterTypes=['str'],
      params=['device_001']
  )
"""
from rpa_service_app.card_game.card_counter_module import (
    DeviceDeck,
    CardDeckManager,
    DoudizhuCardLocator,
    DoudizhuCardClassifier,
    CARD_RANKS,
    CARD_TOTAL_COUNT,
    CARD_DISPLAY_NAMES,
    TOTAL_CARDS,
    start_deck,
    reset_deck,
    calc_remaining_cards,
    calc_my_hand_remaining,
    get_card_stats,
    get_opponent_remaining,
    get_my_hand,
    set_played_cards,
    set_my_hand_cards,
    set_card_locator_params,
    get_my_hand_coords,
    set_card_classifier_params,
    classify_card_position,
    get_card_classifier_regions,
    remove_deck,
    list_decks,
    get_card_ranks,
)

from rpa_service_app.card_game.card_counter_remote_object import CardCounterRemoteObject

__all__ = [
    "DeviceDeck",
    "CardDeckManager",
    "DoudizhuCardLocator",
    "DoudizhuCardClassifier",
    "CARD_RANKS",
    "CARD_TOTAL_COUNT",
    "CARD_DISPLAY_NAMES",
    "TOTAL_CARDS",
    "start_deck",
    "reset_deck",
    "calc_remaining_cards",
    "calc_my_hand_remaining",
    "get_card_stats",
    "get_opponent_remaining",
    "get_my_hand",
    "set_played_cards",
    "set_my_hand_cards",
    "set_card_locator_params",
    "get_my_hand_coords",
    "set_card_classifier_params",
    "classify_card_position",
    "get_card_classifier_regions",
    "remove_deck",
    "list_decks",
    "get_card_ranks",
    "CardCounterRemoteObject",
]