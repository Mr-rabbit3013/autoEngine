#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: by_selector.py
import re
from typing import List, Optional, Pattern


class BySelector(object):
    obj_cls_name = "auto_engine_client.api.BySelector"

    def __init__(self):
        super().__init__()
        self.remote_obj_point = None
        self.by = None

    def clazz(self, class_name: str) -> 'BySelector':
        return self

    def xpath(self, xpath: str) -> 'BySelector':
        return self

    def desc(self, content_description: str) -> 'BySelector':
        return self

    def desc_contains(self, substring: str) -> 'BySelector':
        return self

    def desc_starts_with(self, substring: str) -> 'BySelector':
        return self

    def desc_ends_with(self, substring: str) -> 'BySelector':
        return self

    def pkg(self, application_package_pattern: str) -> 'BySelector':
        return self

    def res(self, resource_name: str) -> 'BySelector':
        return self

    def text(self, text_value: str) -> 'BySelector':
        return self

    def text_contains(self, substring: str) -> 'BySelector':
        return self

    def text_starts_with(self, substring: str) -> 'BySelector':
        return self

    def text_ends_with(self, substring: str) -> 'BySelector':
        return self

    def checkable(self, is_checkable: bool) -> 'BySelector':
        return self

    def checked(self, is_checked: bool) -> 'BySelector':
        return self

    def clickable(self, is_clickable: bool) -> 'BySelector':
        return self

    def enabled(self, is_enabled: bool) -> 'BySelector':
        return self

    def focusable(self, is_focusable: bool) -> 'BySelector':
        return self

    def focused(self, is_focused: bool) -> 'BySelector':
        return self

    def long_clickable(self, is_long_clickable: bool) -> 'BySelector':
        return self

    def scrollable(self, is_scrollable: bool) -> 'BySelector':
        return self

    def selected(self, is_selected: bool) -> 'BySelector':
        return self

    def index(self, index: int) -> 'BySelector':
        return self

    def depth(self, min_depth: int, max_depth: int) -> 'BySelector':
        return self

    def min_depth(self, min_depth: int) -> 'BySelector':
        return self

    def max_depth(self, max_depth: int) -> 'BySelector':
        return self

    def has_child(self, child_selector: 'BySelector') -> 'BySelector':
        return self

    def has_descendant(self, descendant_selector: 'BySelector') -> 'BySelector':
        return self

    def __name__(self):
        return self.obj_cls_name

    def get_class_name(self):
        return self.obj_cls_name

    def tag(self, tag):
        return self


if __name__ == '__main__':
    pass
