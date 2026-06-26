#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: by_selector.py
import re

from engine_core import RemoteEnvObject, remote_automator_call_selector_decorator


class BySelector(RemoteEnvObject):
    obj_cls_name = "auto_engine_client.api.by_selector.BySelector"

    def __init__(self):
        super().__init__(cls_name=self.obj_cls_name)
        self.remote_obj_point = None
        from engine_bridge.engine_automator_bridge.engine_api.selector.by import By
        self.by = By

    @remote_automator_call_selector_decorator()
    def clazz(self, class_name: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def xpath(self, xpath: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def tag(self, tag: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator
    def tag_contains(self, substring: str):
        return self

    @remote_automator_call_selector_decorator
    def tag_starts_with(self, substring: str):
        return self

    @remote_automator_call_selector_decorator
    def tag_ends_with(self, substring: str):
        return self

    @remote_automator_call_selector_decorator()
    def desc(self, content_description: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def desc_contains(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def desc_starts_with(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def desc_ends_with(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def desc(self, content_description_pattern: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def pkg(self, application_package: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def pkg(self, application_package_pattern: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def res(self, resource_name: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def text(self, text_value: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def text_contains(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def text_starts_with(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def text_ends_with(self, substring: str) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def checkable(self, is_checkable: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def checked(self, is_checked: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def enabled(self, is_enabled: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def focusable(self, is_focusable: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def focused(self, is_focused: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def long_clickable(self, is_long_clickable: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def scrollable(self, is_scrollable: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def selected(self, is_selected: bool) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def index(self, index: int) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def depth(self, min_depth: int, max_depth: int) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def min_depth(self, min_depth: int) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def max_depth(self, max_depth: int) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def has_child(self, child_selector: 'BySelector') -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def has_descendant(self, descendant_selector: 'BySelector') -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def has_descendant(self, descendant_selector: 'BySelector', max_depth: int) -> 'BySelector':
        return self

    @remote_automator_call_selector_decorator()
    def clickable(self, isClickable):
        return self

    def __name__(self):
        return self.obj_cls_name

    @staticmethod
    def get_class_name():
        return BySelector.obj_cls_name


if __name__ == '__main__':
    # BySelector().text('123')

    print(isinstance(BySelector(),RemoteEnvObject))