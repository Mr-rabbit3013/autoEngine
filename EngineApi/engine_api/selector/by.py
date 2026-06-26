# -*- coding:utf-8 -*-
# Time:2/5/25 PM1:54
# Author:秋田
# FileName:by.py
# SoftWare:PyCharm
from typing import Optional

from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


class By(object):

    def __init__(self):
        self.class_name = ""

    @staticmethod
    def __get_selector():
        if hasattr(cloud_rpa_context, 'engine_current_client') is False:
            raise ValueError('By engine value error')
        if hasattr(cloud_rpa_context, 'current_devices_id') is False:
            raise ValueError('By engine value error')
        if hasattr(cloud_rpa_context, 'engine_client') is False:
            raise ValueError('By engine value error')
        from engine_core.client_devices_manager import client_device_manager
        engine_context = client_device_manager.get_current_engine_context()
        if engine_context == None:
            raise ValueError('By engine value error')
        else:
            if hasattr(engine_context, 'engine_modules'):
                engine_modules = engine_context.engine_modules
                if hasattr(engine_modules, "By"):
                    return engine_modules.By
                else:
                    raise ValueError('By engine value error')
            else:
                raise ValueError('By engine value error')

    @staticmethod
    def get_class_name():
        return By.__get_selector().get_class_name()

    @staticmethod
    def checkable(isCheckable: bool):
        return By.__get_selector().checkable(isCheckable)

    @staticmethod
    def index(index: int):
        return By.__get_selector().index(index)

    @staticmethod
    def checked(isChecked: bool):
        return By.__get_selector().checkable(isChecked)

    @staticmethod
    def clazz(className: str):
        return By.__get_selector().clazz(className)

    @staticmethod
    def clickable(isClickable: bool):
        return By.__get_selector().clickable(isClickable)

    @staticmethod
    def copy(original: BySelector):
        return By.__get_selector().copy(original)

    @staticmethod
    def depth(depth: int):
        return By.__get_selector().depth(depth)

    @staticmethod
    def desc(contentDescription: str):
        return By.__get_selector().desc(contentDescription)

    @staticmethod
    def desc_contains(substring: str):
        return By.__get_selector().desc_contains(substring)

    @staticmethod
    def desc_starts_with(substring: str):
        return By.__get_selector().desc_starts_with(substring)

    @staticmethod
    def desc_ends_with(substring: str):
        return By.__get_selector().desc_ends_with(substring)

    @staticmethod
    def enabled(isEnabled: bool):
        return By.__get_selector().enabled(isEnabled)

    @staticmethod
    def focusable(isFocusable: bool):
        return By.__get_selector().focusable(isFocusable)

    @staticmethod
    def focused(isFocused: bool):
        return By.__get_selector().focused(isFocused)

    @staticmethod
    def has_child(childSelector: BySelector):
        return By.__get_selector().has_child(childSelector)

    @staticmethod
    def has_descendant(descendantSelector: BySelector, maxDepth: Optional[int] = 1):
        return By.__get_selector().has_descendant(descendantSelector, maxDepth)

    @staticmethod
    def long_clickable(isLongClickable: bool):
        return By.__get_selector().long_clickable(isLongClickable)

    @staticmethod
    def pkg(applicationPackage: str):
        return By.__get_selector().pkg(applicationPackage)

    @staticmethod
    def res(resourceName: str):
        return By.__get_selector().res(resourceName)

    @staticmethod
    def scrollable(isScrollable: bool):
        return By.__get_selector().scrollable(isScrollable)

    @staticmethod
    def selected(isSelected: bool):
        return By.__get_selector().selected(isSelected)

    @staticmethod
    def text(textValue: str):
        return By.__get_selector().text(textValue)

    @staticmethod
    def text_contains(substring: str):
        return By.__get_selector().text_contains(substring)

    @staticmethod
    def text_starts_with(substring: str):
        return By.__get_selector().text_starts_with(substring)

    @staticmethod
    def text_ends_with(substring: str):
        return By.__get_selector().text_ends_with(substring)

    @staticmethod
    def xpath(xpath):
        return By.__get_selector().xpath(xpath)

    @staticmethod
    def tag(tag: str):
        return By.__get_selector().tag(tag)

    @staticmethod
    def tag_contains(substring: str):
        return By.__get_selector().tag_contains(substring)

    @staticmethod
    def tag_starts_with(substring: str):
        return By.__get_selector().tag_starts_with(substring)

    @staticmethod
    def tag_ends_with(substring: str):
        return By.__get_selector().tag_ends_with(substring)


if __name__ == '__main__':
    By.text('1234¢1')
