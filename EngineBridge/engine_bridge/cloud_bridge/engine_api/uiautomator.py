#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: hypotheses
# @Date: 2024/7/14
# @Last Modified by:  hypotheses
# @Last Modified time: 2024/7/14
# @File: __init__.py

from typing import Tuple

from engine_bridge.cloud_bridge.engine_api.direction import Direction
from engine_bridge.engine_android_bridge.engine_api import BySelector

FIND_TIMEOUT = 5.0


def touch(pos: Tuple[int, int], times: int = 1, ) -> bool:
    return True


def touch_by_selector(selector: BySelector, times: int = 1,
                      timeout: float = FIND_TIMEOUT) -> bool:
    return True


def hover(pos: Tuple[int, int]):
    """
    通过选择器定位元素并执行触摸操作。

    :param pos: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return


def hover_by_selector(selector: BySelector, timeout=None):
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return


def swipe(pos: Tuple[int, int, int, int], steps: int) -> bool:
    return True


def swipe_by_selector(selector: BySelector, direction: Direction, percent: float = 0.5, steps: int = 1,
                      times: int = 1,
                      timeout: float = FIND_TIMEOUT) -> bool:
    return True


def drag_by_selector(selector: BySelector, destX: int, destY: int, steps: int = 1, times: int = 1,
                     timeout: float = FIND_TIMEOUT) -> bool:
    return True


def drag(pos: Tuple[int, int, int, int], steps: int) -> bool:
    return True


def text(selector: BySelector, text: str,
         timeout: float = FIND_TIMEOUT) -> bool:
    return True


def get_text(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


def get_property(selector: BySelector, property: str, timeout: float = FIND_TIMEOUT) -> str:
    return ""


def exists(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


def wait(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


def get_parents(selector: BySelector):
    return


def get_child(selector: BySelector, index: int):
    return


def get_children_count(selector: BySelector):
    return


def get_selector_count(selector: BySelector):
    return


def home() -> None:
    pass


def back() -> None:
    pass


def recent() -> None:
    pass


def start_app(packageName: str) -> None:
    pass


def open_url(url: str) -> None:
    pass


def snapshot(path: str = "") -> str:
    return ""


def get_snapshot_file_key() -> str:
    return ""


def get_screen_shot() -> str:
    return ""


def dump(path: str = "") -> str:
    return ""


def execute_shell_command(shell: str) -> bool:
    return True


def find_selector_by_ocr(byText: str) -> str:
    return ""


def get_display_width() -> int:
    return 0


def get_display_height() -> int:
    return 0
