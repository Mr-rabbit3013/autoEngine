#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: by_selector.py
from typing import Optional

from engine_core.engine_bridge_remote import JObject
from engine_core import remote_java_call_selector_decorator


class BySelector(JObject):
    java_cls_name = "com.cloud.engine.core.BySelector"

    def __init__(self):
        super().__init__()
        self.obj = None
        self.create_new_remote_object(self.java_cls_name)
        from engine_bridge.engine_android_bridge.engine_api.selector.by import By
        self.by = By

    @staticmethod
    def get_class_name():
        return BySelector.java_cls_name

    def __str__(self) -> str:
        return str(self.obj)

    @remote_java_call_selector_decorator()
    def checkable(self, isCheckable: bool):
        return self

    @remote_java_call_selector_decorator()
    def checked(self, isChecked: bool):
        return self

    @remote_java_call_selector_decorator()
    def index(self, index: int):
        return self

    @remote_java_call_selector_decorator()
    def clazz(self, className: str):
        return self

    @remote_java_call_selector_decorator()
    def clickable(self, isClickable: bool):
        return self

    @remote_java_call_selector_decorator()
    def copy(self, selector: "BySelector"):
        return selector

    @remote_java_call_selector_decorator()
    def text(self, textValue: str):
        # 实现 text 方法的逻辑
        return self

    @remote_java_call_selector_decorator()
    def depth(self, min: int = 1, max: int = 1):
        return self

    @remote_java_call_selector_decorator()
    def desc(self, contentDescription: str):
        return self

    @remote_java_call_selector_decorator()
    def desc_contains(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def desc_starts_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def desc_ends_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def tag(self, tag: str):
        return self

    @remote_java_call_selector_decorator
    def tag_contains(self, substring: str):
        return self

    @remote_java_call_selector_decorator
    def tag_starts_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator
    def tag_ends_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def enabled(self, isEnabled: bool):
        return self

    @remote_java_call_selector_decorator()
    def focusable(self, isEnabled: bool):
        return self

    @remote_java_call_selector_decorator()
    def focused(self, isEnabled: bool):
        return self

    @remote_java_call_selector_decorator()
    def has_child(self, childSelector: "BySelector"):
        return self

    @remote_java_call_selector_decorator()
    def has_descendant(self, descendantSelector: "BySelector", maxDepth: Optional[int] = 0):
        return self

    @remote_java_call_selector_decorator()
    def long_clickable(self, isLongClickable: bool):
        return self

    @remote_java_call_selector_decorator()
    def pkg(self, applicationPackage: str):
        return self

    @remote_java_call_selector_decorator()
    def clazz(self, className: str):
        # 实现 text 方法的逻辑
        return self

    @remote_java_call_selector_decorator()
    def res(self, resourceName: str):
        return self

    @remote_java_call_selector_decorator()
    def scrollable(self, isScrollable: bool):
        return self

    @remote_java_call_selector_decorator()
    def selected(self, isSelected: bool):
        return self

    @remote_java_call_selector_decorator()
    def selected(self, isSelected: bool):
        return self

    @remote_java_call_selector_decorator()
    def text(self, text: str):
        return self

    @remote_java_call_selector_decorator()
    def text_contains(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def text_starts_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def text_ends_with(self, substring: str):
        return self

    @remote_java_call_selector_decorator()
    def xpath(self, xpath: str) -> 'BySelector':
        return self

    @remote_java_call_selector_decorator()
    def tag(self, tag: str) -> 'BySelector':
        return self

    def __name__(self):
        return BySelector.java_cls_name


if __name__ == '__main__':
    pass
