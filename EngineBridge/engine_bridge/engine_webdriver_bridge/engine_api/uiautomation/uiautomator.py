#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: __init__.py
from typing import Tuple

from engine_core import parse_zip_json, remote_file_to_local
from engine_bridge.engine_webdriver_bridge.engine_api.selector.by_selector import BySelector as BySelector
from engine_core.engine_impl.bridge_client_core import remote_func_decorator

FIND_TIMEOUT = 5.0


@remote_func_decorator()
def preload_engine(shell_cmd: str, args: str):
    return True


@remote_func_decorator(tuple_fields=("x", "y"))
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


@remote_func_decorator()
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


@remote_func_decorator(tuple_fields=("x", "y"))
def touch(pos: Tuple[int, int], times: int = 1) -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param pos: 触摸位置的坐标 (x, y)。
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator()
def touch_by_selector(selector: BySelector, times: int = 1, timeout: float = 10.0) -> bool:
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param times: 触摸次数，默认为 1。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator(tuple_fields=("x", "y"))
def hover(pos: Tuple[int, int]):
    """
    通过选择器定位元素并执行触摸操作。

    :param pos: 元素选择器。
    :return: 操作是否成功。
    """
    return


@remote_func_decorator()
def hover_by_selector(selector: BySelector, timeout: float = 10.0):
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return


@remote_func_decorator(tuple_fields=("startX", "startY", "endX", "endY"))
def swipe(pos: Tuple[int, int, int, int], steps: int) -> bool:
    """
    在屏幕上从起始坐标滑动到结束坐标。

    :param pos: 滑动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 滑动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator(tuple_fields=("startX", "startY", "endX", "endY"))
def drag(pos: Tuple[int, int, int, int], steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param pos: 拖动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator()
def drag_by_points(point_array: list, steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator()
def swipe_by_points(point_array: list, steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator()
def text(selector: BySelector, text: str, timeout: float = 10.0) -> bool:
    """
    在指定元素中输入文本。

    :param selector: 元素选择器。
    :param text: 要输入的文本。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return 0


@remote_func_decorator()
def get_text(selector: BySelector, timeout: float = 10.0) -> str:
    """
    获取指定元素的文本内容。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 文本内容。
    """
    return ""


@remote_func_decorator()
def get_property(selector: BySelector, property: str, timeout: float = 10.0) -> str:
    """
    获取指定元素的属性值。

    :param selector: 元素选择器。
    :param property: 要获取的属性名称。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 属性值。
    """
    return ""


@remote_func_decorator()
def exists(selector: BySelector, timeout: float = 10.0) -> bool:
    """
    检查指定元素是否存在。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 元素是否存在。
    """
    return 0


@remote_func_decorator()
def wait(selector: BySelector, timeout: float = 10.0) -> bool:
    """
    等待指定元素出现。

    :param selector: 元素选择器。
    :param timeout: 等待的超时时间，默认为 10.0 秒。
    :return: 元素是否在超时时间内出现。
    """
    return 0


@remote_func_decorator()
def get_parents(selector: BySelector, timeout: float = 10.0):
    """
    获取指定元素的所有父元素。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 父元素列表。
    """
    return []


@remote_func_decorator()
def get_child(selector: BySelector, index: int, timeout: float = 10.0):
    """
    获取指定元素的第 index 个子元素。

    :param selector: 元素选择器。
    :param index: 子元素的索引（从 0 开始）。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 子元素对象。
    """
    return None


@remote_func_decorator()
def get_children_count(selector: BySelector, timeout: float = 10.0):
    """
    获取指定元素的子元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 子元素的数量。
    """
    return 0


@remote_func_decorator()
def get_selector_count(selector: BySelector, timeout: float = 10.0):
    """
    获取匹配选择器的元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 匹配选择器的元素数量。
    """
    return 0


@remote_func_decorator()
def home() -> None:
    """
    模拟按下设备的 Home 键。

    :return: None
    """
    return None


@remote_func_decorator()
def back() -> None:
    """
    模拟按下设备的返回键。

    :return: None
    """
    return None


@remote_func_decorator()
def recent() -> None:
    """
    模拟按下设备的最近任务键（显示最近使用的应用）。

    :return: None
    """
    return None


@remote_func_decorator()
def start_app(name: str, args: str = '') -> None:
    """
    启动指定包名的应用程序。

    :param args:
    :param name: 应用程序的包名。
    :return: None
    """
    return None


@remote_func_decorator()
def open_url(url: str) -> None:
    """
    在设备上打开指定的 URL。

    :param url: 要打开的 URL。
    :return: None
    """
    return None


@remote_func_decorator()
def switch_view(target: str, ext_params: dict = {}) -> bool:
    """
    通知前端/引擎切换控制视图（control context）。
    - Web：切换 tab（由 target/ext_params 决定）
    """
    return True


@remote_func_decorator()
def close(target: str = "") -> bool:
    """
    关闭 Web 自动化目标：
    - target 为空：关闭浏览器
    - target 非空：按 URL 关闭对应 TAB
    """
    return True


@remote_func_decorator()
def get_page() -> str:
    """
    获取当前 Web 自动化页面句柄信息。
    - 返回当前 URL
    """
    return ""


@remote_func_decorator()
def get_view_hierarchy() -> list:
    """
    获取当前引擎可切换页面层级（targetIds）。
    Web 端：通常对应当前 Tab/窗口等。
    """
    return []


@remote_func_decorator()
def snapshot(path: str = "") -> str:
    """
    截取当前屏幕的快照并保存到指定路径。

    :param path: 快照保存路径。如果为空，则使用默认路径。
    :return: 快照文件的路径。
    """
    return ""


@remote_func_decorator()
def get_snapshot_file_key() -> str:
    """
    获取快照文件的唯一标识（未实现）。

    :return: 空字符串。
    """
    return ""


@remote_func_decorator(return_func=remote_file_to_local)
def get_screen_shot() -> str:
    """
    获取当前屏幕的截图（未实现）。

    :return: 空字符串。
    """
    return ""


@remote_func_decorator(return_func=remote_file_to_local)
def get_remote_file_to_local(file_descriptor: str) -> str:
    """
    根据远端返回的文件描述符（ws_file_transfer/oss://）拉取文件并保存到本地，返回本地路径。
    """
    return ""


@remote_func_decorator(return_func=parse_zip_json, print_return_value=False)
def dump(path: str = "") -> str:
    """
    将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

    :param path: 转储文件的保存路径。如果为空，则使用默认路径。
    :return: 转储文件的路径。
    """
    return ""


@remote_func_decorator(return_func=parse_zip_json, print_return_value=False)
def find_node_by_child_has_key(text: str = ''):
    """
       将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

       :param text: 转储文件的保存路径。如果为空，则使用默认路径。
       :return: 转储文件的路径。
       """
    return ''


@remote_func_decorator(return_func=parse_zip_json, print_return_value=False)
def find_node_by_key(text: str = ''):
    """
       将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

       :param text: 转储文件的保存路径。如果为空，则使用默认路径。
       :return: 转储文件的路径。
       """
    return ''


@remote_func_decorator()
def execute_shell_command(shell: str) -> bool:
    """
    在设备上执行指定的 shell 命令。

    :param shell: 要执行的 shell 命令。
    :return: 命令是否成功执行。
    """
    return 0


@remote_func_decorator()
def find_selector_by_ocr(byText: str) -> str:
    """
    通过 OCR 技术查找包含指定文本的元素选择器（未实现）。

    :param byText: 要查找的文本内容。
    :return: 空字符串。
    """
    return ""


@remote_func_decorator()
def get_display_width() -> int:
    """
    获取设备屏幕的宽度（以像素为单位）。

    :return: 设备屏幕的宽度。
    """
    return 0


@remote_func_decorator()
def get_display_height() -> int:
    """
    获取设备屏幕的高度（以像素为单位）。

    :return: 设备屏幕的高度。
    """
    return 0


@remote_func_decorator()
def send_keyboard(key_text: str) -> bool:
    return


@remote_func_decorator()
def save_element_screenshot(selector: BySelector, save_path: str, timeout: float = 10.0) -> bool:
    """
    保存控件截图到指定路径。
    
    该函数优先尝试下载原图（如果是图片元素），以确保高清大图；如果无法获取原图，则使用截图方式截取控件。
    
    参数:
        selector (BySelector): 元素选择器，用于定位目标控件。
        save_path (str): 截图保存的路径。如果路径中的目录不存在，会自动创建。
        timeout (float): 查找元素的超时时间，默认为 10.0 秒。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.engine_webdriver_bridge.engine_api.selector.by_selector import BySelector
        from engine_bridge.engine_webdriver_bridge.engine_api.uiautomation.uiautomator import save_element_screenshot
        
        # 通过 id 选择器保存截图
        selector = BySelector().res('logo')
        save_element_screenshot(selector, './logo.png')
        
        # 通过 xpath 选择器保存截图
        selector = BySelector().xpath('//img[@class="banner"]')
        save_element_screenshot(selector, './banner.png')
        
        # 使用自定义超时时间
        save_element_screenshot(selector, './element.png', timeout=15.0)
    
    注意事项:
        1. 对于图片元素（img标签），函数会尝试下载原图，这样可以获得更高质量的图片。
        2. 如果元素不是图片或无法下载原图，函数会自动切换到截图方式。
        3. 保存路径中的目录如果不存在，会自动创建。
        4. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return False


@remote_func_decorator()
def upload_files(selector: BySelector, file_paths: list, timeout: float = 10.0) -> bool:
    """
    上传文件到指定的文件输入控件。
    
    该函数支持单文件和多文件上传，自动兼容处理。优先使用 `set_input_files` 方法，
    如果失败则自动切换到 `filechooser` 方式。
    
    参数:
        selector (BySelector): 元素选择器，用于定位文件输入控件（通常是 input[type="file"]）。
        file_paths: 文件路径，可以是单个文件路径字符串，或文件路径列表。
        timeout (float): 查找元素的超时时间，默认为 10.0 秒。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.engine_webdriver_bridge.engine_api.selector.by_selector import BySelector
        from engine_bridge.engine_webdriver_bridge.engine_api.uiautomation.uiautomator import upload_files
        
        # 单文件上传
        selector = BySelector().res('file-upload')
        upload_files(selector, '/path/to/file.png')
        
        # 多文件上传
        selector = BySelector().xpath('//input[@type="file"]')
        upload_files(selector, ['/path/to/file1.png', '/path/to/file2.jpg'])
        
        # 使用自定义超时时间
        upload_files(selector, '/path/to/file.png', timeout=15.0)
    
    注意事项:
        1. 函数会自动验证文件是否存在，不存在的文件会被跳过。
        2. 函数会等待上传完成，包括上传进度指示器消失和成功提示出现。
        3. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
        4. 支持单文件和多文件上传，传入字符串或列表都可以。
    """
    return False
