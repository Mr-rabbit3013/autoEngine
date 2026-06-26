#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: __init__.py

from typing import Tuple

from engine_bridge.engine_android_bridge.engine_api.selector.direction import Direction
from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector
from engine_core import remote_file_to_local, parse_xml_json
from engine_core import remote_java_func_decorator

FIND_TIMEOUT = 5.0


@remote_java_func_decorator()
def preload_engine(shell_cmd: str, args: str):
    return True


@remote_java_func_decorator(tuple_fields=("x", "y"))
def click(pos: Tuple[int, int], times: int = 1, click_event: str = 'left_click') -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param y:
    :param x:
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    return True


@remote_java_func_decorator()
def click_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT
                      , click_event: str = 'left_click') -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param selector:
    :param timeout:
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    return True


@remote_java_func_decorator(tuple_fields=("x", "y"))
def touch(pos: Tuple[int, int], times: int = 1, ) -> bool:
    return True


@remote_java_func_decorator(function_alias="touch")
def touch_by_selector(selector: BySelector, times: int = 1,
                      timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator()
def hover(pos: Tuple[int, int]):
    """
    通过选择器定位元素并执行触摸操作。

    :param pos: 元素选择器。
    :return: 操作是否成功。
    """
    return


@remote_java_func_decorator()
def hover_by_selector(selector: BySelector, timeout: float = 10.0):
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return


@remote_java_func_decorator(tuple_fields=("startX", "startY", "endX", "endY"))
def swipe(pos: Tuple[int, int, int, int], steps: int) -> bool:
    return True


@remote_java_func_decorator(function_alias="swipe")
def swipe_by_selector(selector: BySelector, direction: Direction, percent: float = 0.5, steps: int = 1,
                      times: int = 1,
                      timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator(function_alias="drag")
def drag_by_selector(selector: BySelector, destX: int, destY: int, steps: int = 1, times: int = 1,
                     timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator(tuple_fields=("startX", "startY", "endX", "endY"))
def drag(pos: Tuple[int, int, int, int], steps: int) -> bool:
    return True


@remote_java_func_decorator(cast_name=False, cast_java=False)
def swipe_by_points(point_array: list, steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_java_func_decorator(cast_name=False, cast_java=False)
def drag_by_points(point_array: list, steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_java_func_decorator
def text(selector: BySelector, text: str,
         timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator
def get_text(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator
def get_property(selector: BySelector, property: str, timeout: float = FIND_TIMEOUT) -> str:
    return ""


@remote_java_func_decorator
def exists(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator
def wait(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return True


@remote_java_func_decorator
def get_parents(selector: BySelector):
    return


@remote_java_func_decorator
def get_child(selector: BySelector, index: int):
    return


@remote_java_func_decorator
def get_children_count(selector: BySelector):
    return


@remote_java_func_decorator
def home() -> None:
    pass


@remote_java_func_decorator
def back() -> None:
    pass


@remote_java_func_decorator
def recent() -> None:
    pass


@remote_java_func_decorator
def start_app(packageName: str) -> None:
    pass


@remote_java_func_decorator
def open_url(url: str) -> None:
    pass


@remote_java_func_decorator()
def switch_view(target: str, ext_params: dict = {}) -> bool:
    """
    通知前端/引擎切换控制视图（control context）。
    - Android：切换 Activity（由 target / ext_params 决定）
    """
    return True


@remote_java_func_decorator
def close(target: str = "") -> bool:
    """
    关闭 Android/UIAutomator 自动化目标：
    - target 为空：关闭当前前台应用
    - target 非空：按包名关闭指定应用
    """
    return True


@remote_java_func_decorator
def get_page() -> str:
    """
    获取当前 Android/UIAutomator 页面句柄信息。
    - 返回当前前台页面标识（如 activity）
    """
    return ""


@remote_java_func_decorator()
def get_view_hierarchy() -> list:
    """
    获取当前引擎可切换页面层级（targetIds）。
    """
    return []



@remote_java_func_decorator
def snapshot(path: str = "") -> str:
    return ""


@remote_java_func_decorator
def get_snapshot_file_key() -> str:
    return ""


@remote_java_func_decorator(return_func=remote_file_to_local)
def get_screen_shot() -> str:
    return ""


@remote_java_func_decorator(return_func=remote_file_to_local)
def get_remote_file_to_local(file_descriptor: str) -> str:
    """
    根据远端返回的文件描述符（ws_file_transfer/oss://）拉取文件并保存到本地，返回本地路径。
    """
    return ""


@remote_java_func_decorator(return_func=parse_xml_json, print_return_value=False)
def dump(path: str = "") -> str:
    return ""


@remote_java_func_decorator(return_func=parse_xml_json, print_return_value=False)
def find_node_by_child_has_key(text: str = ''):
    """
       将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

       :param text: 转储文件的保存路径。如果为空，则使用默认路径。
       :return: 转储文件的路径。
       """
    return ''


@remote_java_func_decorator(return_func=parse_xml_json, print_return_value=False)
def find_node_by_key(text: str = ''):
    """
       将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

       :param text: 转储文件的保存路径。如果为空，则使用默认路径。
       :return: 转储文件的路径。
       """
    return ''


@remote_java_func_decorator
def execute_shell_command(shell: str) -> bool:
    return True


@remote_java_func_decorator
def find_selector_by_ocr(byText: str) -> str:
    return ""


@remote_java_func_decorator
def get_display_width() -> int:
    return 0


@remote_java_func_decorator
def get_display_height() -> int:
    return 0


@remote_java_func_decorator()
def send_keyboard(key_text: str) -> bool:
    return


@remote_java_func_decorator()
def save_element_screenshot(selector: BySelector, save_path: str, timeout: float = FIND_TIMEOUT) -> bool:
    """
    保存控件截图到指定路径。
    
    该函数使用 Android UI Automation 获取控件的边界框，然后截取该区域的屏幕截图。
    
    参数:
        selector (BySelector): 元素选择器，用于定位目标控件。
        save_path (str): 截图保存的路径。如果路径中的目录不存在，会自动创建。
        timeout (float): 查找元素的超时时间，默认为 FIND_TIMEOUT（5.0秒）。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector
        from engine_bridge.engine_android_bridge.engine_api.uiautomation.uiautomator import save_element_screenshot
        
        # 通过控件ID选择器保存截图
        selector = BySelector().res('logo')
        save_element_screenshot(selector, './logo.png')
        
        # 使用自定义超时时间
        save_element_screenshot(selector, './element.png', timeout=10.0)
    
    注意事项:
        1. 该函数会截取控件所在区域的屏幕截图。
        2. 保存路径中的目录如果不存在，会自动创建。
        3. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return False


@remote_java_func_decorator()
def upload_files(selector: BySelector, file_paths: list, timeout: float = FIND_TIMEOUT) -> bool:
    """
    上传文件到指定的文件输入控件（Android 方式）。
    
    该函数使用 Android UI Automation 操作文件选择器上传文件。
    注意：只支持单文件上传，如果传入多个文件，只会使用第一个文件。
    
    参数:
        selector (BySelector): 元素选择器，用于定位文件输入控件。
        file_paths: 文件路径，可以是单个文件路径字符串，或文件路径列表（只使用第一个）。
        timeout (float): 查找元素的超时时间，默认为 FIND_TIMEOUT（5.0秒）。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector
        from engine_bridge.engine_android_bridge.engine_api.uiautomation.uiautomator import upload_files
        
        # 单文件上传
        selector = BySelector().res('file_upload_button')
        upload_files(selector, '/sdcard/Download/file.png')
        
        # 传入列表（只使用第一个）
        selector = BySelector().desc('选择文件')
        upload_files(selector, ['/sdcard/file1.png', '/sdcard/file2.jpg'])
        
        # 使用自定义超时时间
        upload_files(selector, '/sdcard/file.png', timeout=10.0)
    
    注意事项:
        1. 函数会自动验证文件是否存在，不存在的文件会导致上传失败。
        2. 如果传入多个文件，只会使用第一个文件，其他文件会被忽略。
        3. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return False
