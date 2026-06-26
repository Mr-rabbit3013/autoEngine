# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:19
# Author:秋田
# FileName:selector.py
# SoftWare:PyCharm
from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector as BaseSelector
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


class BySelector(BaseSelector):

    def __init__(self):
        super().__init__()

    @staticmethod
    def __get_selector():
        if hasattr(cloud_rpa_context, 'engine_current_client') is False:
            raise ValueError('BySelector engine value error')
        if hasattr(cloud_rpa_context, 'current_devices_id') is False:
            raise ValueError('BySelector engine value error')
        if hasattr(cloud_rpa_context, 'engine_client') is False:
            raise ValueError('BySelector engine value error')
        from engine_core.client_devices_manager import client_device_manager
        engine_context = client_device_manager.get_current_engine_context()
        if engine_context == None:
            raise ValueError('BySelector engine value error')
        else:
            if hasattr(engine_context, 'engine_modules'):
                engine_modules = engine_context.engine_modules
                if engine_modules == None:
                    raise ValueError('BySelector engine value error')
                if hasattr(engine_modules, "By"):
                    return engine_modules.By
            else:
                raise ValueError('BySelector engine value error')

    @staticmethod
    def get_class_name():
        return BySelector.__get_selector().java_cls_name

    def tag(self, tag: str):
        return BySelector.__get_selector().tag(tag)

    def tag_contains(self, substring: str):
        return BySelector.__get_selector().tag_contains(substring)

    def tag_starts_with(self, substring: str):
        return BySelector.__get_selector().tag_starts_with(substring)

    def tag_ends_with(self, substring: str):
        return BySelector.__get_selector().tag_ends_with(substring)

    def xpath(self, xpath: str) -> 'BySelector':
        return BySelector.__get_selector().xpath(xpath)

    def checkable(self, isCheckable: bool):
        return BySelector.__get_selector().checkable(isCheckable)

    def checked(self, isChecked: bool):
        return BySelector.__get_selector().checked(isChecked)

    def index(self, index: int):
        return BySelector.__get_selector().index(index)

    def clazz(self, className: str):
        return BySelector.__get_selector().clazz(className)

    def clickable(self, isClickable: bool):
        return BySelector.__get_selector().clickable(isClickable)

    def copy(self, selector: "BySelector"):
        return selector

    def text(self, textValue: str):
        # 实现 text 方法的逻辑
        return BySelector.__get_selector().text(textValue)

    def depth(self, min: int = 1, max: int = 1):
        return BySelector.__get_selector().depth(min, max)

    def desc(self, contentDescription: str):
        return BySelector.__get_selector().desc(contentDescription)

    def desc_contains(self, substring: str):
        return BySelector.__get_selector().desc_contains(substring)

    def desc_starts_with(self, substring: str):
        return BySelector.__get_selector().desc_starts_with(substring)

    def desc_ends_with(self, substring: str):
        return BySelector.__get_selector().desc_ends_with(substring)

    def enabled(self, isEnabled: bool):
        return BySelector.__get_selector().enabled(isEnabled)

    def focusable(self, isEnabled: bool):
        return BySelector.__get_selector().focusable(isEnabled)

    def focused(self, isEnabled: bool):
        return BySelector.__get_selector().focused(isEnabled)

    def has_child(self, childSelector: "BySelector"):
        return BySelector.__get_selector().has_child(childSelector)

    def has_descendant(self, descendantSelector: "BySelector", maxDepth):
        return BySelector.__get_selector().has_descendant(descendantSelector, maxDepth)

    def long_clickable(self, isLongClickable: bool):
        return BySelector.__get_selector().long_clickable(isLongClickable)

    def pkg(self, applicationPackage: str):
        return BySelector.__get_selector().pkg(applicationPackage)

    def res(self, resourceName: str):
        return BySelector.__get_selector().res(resourceName)

    def scrollable(self, isScrollable: bool):
        return BySelector.__get_selector().scrollable(isScrollable)

    def selected(self, isSelected: bool):
        return BySelector.__get_selector().selected(isSelected)

    def text_contains(self, substring: str):
        return BySelector.__get_selector().text_contains(substring)

    def text_starts_with(self, substring: str):
        return BySelector.__get_selector().text_starts_with(substring)

    def text_ends_with(self, substring: str):
        return BySelector.__get_selector().text_ends_with(substring)


if __name__ == '__main__':
    pass
