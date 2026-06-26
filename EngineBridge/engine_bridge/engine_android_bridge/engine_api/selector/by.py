#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: by.py
from typing import Optional

from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector
from engine_core.engine_bridge_remote import JObject


class By(JObject):

    def __init__(self):
        super().__init__()
        self.class_name = "com.cloud.engine.core.By"

    @staticmethod
    def get_class_name():
        return "com.cloud.engine.core.By"

    @staticmethod
    def checkable(isCheckable: bool):
        return BySelector().checkable(isCheckable)

    @staticmethod
    def index(index: int):
        return BySelector().index(index)

    @staticmethod
    def checked(isChecked: bool):
        return BySelector().checkable(isChecked)

    @staticmethod
    def clazz(className: str):
        return BySelector().clazz(className)

    @staticmethod
    def clickable(isClickable: bool):
        return BySelector().clickable(isClickable)

    @staticmethod
    def copy(original: BySelector):
        return BySelector().copy(original)

    @staticmethod
    def depth(depth: int):
        return BySelector().depth(depth)

    @staticmethod
    def desc(contentDescription: str):
        return BySelector().desc(contentDescription)

    @staticmethod
    def desc_contains(substring: str):
        return BySelector().desc_contains(substring)

    @staticmethod
    def desc_starts_with(substring: str):
        return BySelector().desc_starts_with(substring)

    @staticmethod
    def desc_ends_with(substring: str):
        return BySelector().desc_ends_with(substring)

    @staticmethod
    def tag(tag: str):
        return BySelector().tag(tag)

    @staticmethod
    def tag_contains(substring: str):
        return BySelector().tag_contains(substring)

    @staticmethod
    def tag_starts_with(substring: str):
        return BySelector().tag_starts_with(substring)

    @staticmethod
    def tag_ends_with(substring: str):
        return BySelector().tag_ends_with(substring)

    @staticmethod
    def enabled(isEnabled: bool):
        return BySelector().enabled(isEnabled)

    @staticmethod
    def focusable(isFocusable: bool):
        return BySelector().focusable(isFocusable)

    @staticmethod
    def focused(isFocused: bool):
        return BySelector().focused(isFocused)

    @staticmethod
    def has_child(childSelector: BySelector):
        return BySelector().has_child(childSelector)

    @staticmethod
    def has_descendant(descendantSelector: BySelector, maxDepth: Optional[int] = 1):
        return BySelector().has_descendant(descendantSelector, maxDepth)

    @staticmethod
    def long_clickable(isLongClickable: bool):
        return BySelector().long_clickable(isLongClickable)

    @staticmethod
    def pkg(applicationPackage: str):
        return BySelector().pkg(applicationPackage)

    @staticmethod
    def res(resourceName: str):
        return BySelector().res(resourceName)

    @staticmethod
    def scrollable(isScrollable: bool):
        return BySelector().scrollable(isScrollable)

    @staticmethod
    def selected(isSelected: bool):
        return BySelector().selected(isSelected)

    @staticmethod
    def text(textValue: str):
        return BySelector().text(textValue)

    @staticmethod
    def text_contains(substring: str):
        return BySelector().text_contains(substring)

    @staticmethod
    def text_starts_with(substring: str):
        return BySelector().text_starts_with(substring)

    @staticmethod
    def text_ends_with(substring: str):
        return BySelector().text_ends_with(substring)

    def __str__(self) -> str:
        # 返回一个表示此实例的字符串
        return f"BySelector({self.__name__()})"

    def __name__(self):
        return "com.cloud.engine.core.By.By"


if __name__ == '__main__':
    pass
