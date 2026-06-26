#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: hypotheses
# @Date: 2024/7/14
# @Last Modified by:  hypotheses
# @Last Modified time: 2024/7/14
# @File: __init__.py.py

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.api.click_event_type import ClickEvent
from auto_engine_client.drivers.automation_impl.automator_client_impl import engine_automator

from typing import Any

FIND_TIMEOUT = 5.0


def preload_engine(shell_cmd: str, args: str):
    return engine_automator.preload_win_automator(shell_cmd, args)


def close(target: str = "") -> bool:
    """
    关闭 Windows 应用：
    - target 为空：关闭当前前台窗口
    - target 非空：关闭标题包含 target 的窗口（或 kill xxx.exe）
    """
    return engine_automator.close(target)


def get_page() -> str:
    """
    获取当前 UIAutomator(Windows) 控制页面句柄信息：
    - 返回当前前台窗口标题（Win32）
    """
    return engine_automator.get_page()


def get_view_hierarchy() -> list[str]:
    """
    获取当前 Win32 可切换视图集合（targetIds）。
    """
    return engine_automator.get_view_hierarchy()


def switch_view(target: str, ext_params: Any = None) -> bool:
    """
    Win32 端切换应用：
    - target：应用名（或你们用于匹配的窗口标题/进程标识的子串）
    - ext_params 可选：
        - child_title：子窗口标题子串（可选）
    """
    if ext_params is None:
        ext_params = {}
    if not isinstance(ext_params, dict):
        ext_params = {"child_title": str(ext_params)}
    return bool(engine_automator.switch_view(target=target, ext_params=ext_params))



def click(x, y, times: int = 1, click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param y:
    :param x:
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    click_type = click_event
    if isinstance(click_event, ClickEvent):
        click_type = click_event.value
    return engine_automator.touch_location(x=x, y=y, times=times, key_event=click_type)


def click_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT,
                      click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param selector:
    :param timeout:
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    click_type = click_event
    if isinstance(click_event, ClickEvent):
        click_type = click_event.value
    return engine_automator.touch(selector, times, timeout, click_type)


def touch(x, y, times: int = 1) -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param y:
    :param x:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    return engine_automator.touch_location(x, y, times)


def touch_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT) -> bool:
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param times: 触摸次数，默认为 1。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 操作是否成功。
    """
    return engine_automator.touch(selector, times, timeout)


def hover(x, y) -> bool:
    """
    启动指定包名的应用程序。

    :param y:
    :param x:
    :return: None
    """
    return engine_automator.hover_location(x, y)


def hover_by_selector(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """
    启动指定包名的应用程序。

    :param timeout:
    :param selector:
    :return: None
    """
    return engine_automator.hover(selector, timeout)


def swipe(*args) -> bool:
    """
    在屏幕上从起始坐标滑动到结束坐标。

    :param pos: 滑动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 滑动的步数。
    :return: 操作是否成功。
    """
    if isinstance(args[0], (tuple)):
        return engine_automator.swipe_location(args[0][0], args[0][1], args[0][2], args[0][3], args[1])
    elif isinstance(args[0], (int)):
        return engine_automator.swipe_location(args[0], args[1], args[2], args[3], args[4])
    return None


def drag(*args) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param pos: 拖动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    if isinstance(args[0], (tuple)):
        return engine_automator.drag_location(args[0][0], args[0][1], args[0][2], args[0][3], args[1])
    elif isinstance(args[0], (int)):
        return engine_automator.drag_location(args[0], args[1], args[2], args[3], args[4])
    return None


def swipe_by_points(point_array, steps):
    """
        在屏幕上从起始坐标拖动到结束坐标。

        :param point_array: 拖动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
        :param steps: 拖动的步数。
        :return: 操作是否成功。
    """
    return engine_automator.swipe_array(arrayPoints=point_array, steps=steps)


def drag_by_points(point_array, steps):
    """
        在屏幕上从起始坐标拖动到结束坐标。

        :param point_array: 拖动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
        :param steps: 拖动的步数。
        :return: 操作是否成功。
    """
    return engine_automator.drag_array(arrayPoints=point_array, steps=steps)


def text(selector: BySelector, text: str, timeout: float = FIND_TIMEOUT, is_clear: bool = True) -> bool:
    """
    在指定元素中输入文本。

    :param selector: 元素选择器。
    :param text: 要输入的文本。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 操作是否成功。
    """
    return engine_automator.text(selector, text, timeout, is_clear)


def get_text(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """
    获取指定元素的文本内容。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 操作是否成功。
    """
    return engine_automator.get_text(selector, timeout)


def get_property(selector: BySelector, property_str: str, timeout: float = FIND_TIMEOUT) -> str:
    """
    获取指定元素的属性值。

    :param selector: 元素选择器。
    :param property_str: 要获取的属性名称。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 属性值。
    """
    return engine_automator.get_property(selector, property_str, timeout)


def exists(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """
    检查指定元素是否存在。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 元素是否存在。
    """
    return engine_automator.exists(selector, timeout)


def wait(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """
    等待指定元素出现。

    :param selector: 元素选择器。
    :param timeout: 等待的超时时间，默认为 FIND_TIMEOUT。
    :return: 元素是否在超时时间内出现。
    """
    return engine_automator.wait(selector, timeout)


def get_parents(selector: BySelector, timeout: float = FIND_TIMEOUT):
    """
    获取指定元素的所有父元素。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 父元素列表。
    """
    return engine_automator.get_parents(selector, timeout)


def get_child(selector: BySelector, index: int, timeout: float = FIND_TIMEOUT):
    """
    获取指定元素的第 index 个子元素。

    :param selector: 元素选择器。
    :param index: 子元素的索引（从 0 开始）。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 子元素对象。
    """
    return engine_automator.get_child(selector, index, timeout)


def get_children_count(selector: BySelector, timeout: float = FIND_TIMEOUT):
    """
    获取指定元素的子元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 子元素的数量。
    """
    return engine_automator.get_children_count(selector, timeout)


def get_selector_count(selector: BySelector, timeout: float = FIND_TIMEOUT):
    """
    获取匹配选择器的元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 FIND_TIMEOUT。
    :return: 匹配选择器的元素数量。
    """
    return engine_automator.get_selector_count(selector, timeout)


def home() -> None:
    """
    模拟按下设备的 Home 键。

    :return: None
    """
    return engine_automator.home()


def back() -> None:
    """
    模拟按下设备的返回键。

    :return: None
    """
    return engine_automator.back()


def recent() -> None:
    """
    模拟按下设备的最近任务键（显示最近使用的应用）。

    :return: None
    """
    return engine_automator.recent()


def start_app(name: str, paramters: (list, str)) -> None:
    """
    启动指定包名的应用程序。

    :param name: 应用程序的包名。
    :return: None
    """
    return engine_automator.start_app(name, paramters)


def open_url(url: str) -> None:
    """
    在设备上打开指定的 URL。

    :param url: 要打开的 URL。
    :return: None
    """
    return engine_automator.open_url(url)


def snapshot(path: str = "") -> str:
    """
    截取当前屏幕的快照并保存到指定路径。

    :param path: 快照保存路径。如果为空，则使用默认路径。
    :return: 快照文件的路径。
    """
    return engine_automator.snapshot(path)


def get_snapshot_file_key() -> str:
    """
    获取快照文件的唯一标识（未实现）。

    :return: 空字符串。
    """
    return ""


def get_screen_shot() -> str:
    """
    获取当前屏幕的截图（未实现）。

    :return: 空字符串。
    """
    return ""


def dump(path: str = "") -> str:
    """
    将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

    :param path: 转储文件的保存路径。如果为空，则使用默认路径。
    :return: 转储文件的路径。
    """
    return engine_automator.dump(path)


def dump_tree():
    return engine_automator.dump_tree()


def execute_shell_command(shell: str) -> bool:
    """
    在设备上执行指定的 shell 命令。

    :param shell: 要执行的 shell 命令。
    :return: 命令是否成功执行。
    """
    return engine_automator.execute_shell_command(shell)


def find_selector_by_ocr(byText: str) -> str:
    """
    通过 OCR 技术查找包含指定文本的元素选择器（未实现）。

    :param byText: 要查找的文本内容。
    :return: 空字符串。
    """
    return engine_automator.find_selector_by_ocr(byText)


def get_display_width() -> int:
    """
    获取设备屏幕的宽度（以像素为单位）。

    :return: 设备屏幕的宽度。
    """
    return engine_automator.get_display_width()


def get_display_height() -> int:
    """
    获取设备屏幕的高度（以像素为单位）。

    :return: 设备屏幕的高度。
    """
    return engine_automator.get_display_height()


def send_keyboard(key_text: str):
    """
    向当前焦点控件发送键盘输入。

    该函数通过调用 `engine_webdriver.send_keyboard()` 方法，将指定的文本发送到当前焦点的控件上。
    它可以用于模拟用户在输入框或其他可交互控件中输入文字的行为。

    参数:
        key_text (str): 要发送的文本内容。
                        - 文本可以包含普通字符（如字母、数字）或特殊键（如回车键、Tab 键等）。
                        - 如果需要发送特殊键，请确保底层实现支持这些键的解析和处理。

    返回值:
        返回 `engine_webdriver.send_keyboard()` 的执行结果。
        - 具体返回值取决于 `engine_webdriver.send_keyboard()` 的实现。
          例如，可能返回布尔值表示操作是否成功，或者返回 None 表示无返回值。

    示例:
        # 示例 1：发送普通文本
        send_keyboard("Hello, World!")

        # 示例 2：发送特殊键（假设底层支持）
        send_keyboard("{ENTER}")  # 模拟按下回车键

    注意事项:
        1. 确保在调用此函数之前，目标控件已经获得焦点。
           - 如果目标控件未聚焦，可能导致输入内容发送到错误的控件。
        2. 底层实现依赖于 `engine_webdriver.send_keyboard()`，请确保该方法已正确配置并支持所需的输入类型。
        3. 如果目标页面是动态加载的，可能需要等待页面元素加载完成后再调用此函数。
    """
    return engine_automator.send_keyboard(key_text)


def save_element_screenshot(selector: BySelector, save_path: str, timeout: float = FIND_TIMEOUT) -> bool:
    """
    保存控件截图到指定路径。
    
    该函数使用 Windows UI Automation 获取控件的边界框，然后截取该区域的屏幕截图。
    
    参数:
        selector (BySelector): 元素选择器，用于定位目标控件。
        save_path (str): 截图保存的路径。如果路径中的目录不存在，会自动创建。
        timeout (float): 查找元素的超时时间，默认为 FIND_TIMEOUT（5.0秒）。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from auto_engine_client.api.by import By
        
        # 通过控件名称选择器保存截图
        selector = By.desc('登录按钮')
        save_element_screenshot(selector, './login_button.png')
        
        # 使用自定义超时时间
        save_element_screenshot(selector, './element.png', timeout=10.0)
    
    注意事项:
        1. 该函数会截取控件所在区域的屏幕截图。
        2. 保存路径中的目录如果不存在，会自动创建。
        3. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return engine_automator.save_element_screenshot(selector, save_path, timeout)


def upload_files(selector: BySelector, file_paths, timeout: float = FIND_TIMEOUT) -> bool:
    """
    上传文件到指定的文件输入控件（RPA 方式）。
    
    该函数使用 RPA 方式上传文件：
    1. 点击文件上传控件，打开系统文件管理器对话框
    2. 在文件对话框的地址栏输入文件路径
    3. 按回车确认并选择文件
    
    注意：只支持单文件上传，如果传入多个文件，只会使用第一个文件。
    
    参数:
        selector (BySelector): 元素选择器，用于定位文件输入控件。
        file_paths: 文件路径，可以是单个文件路径字符串，或文件路径列表（只使用第一个）。
        timeout (float): 查找元素的超时时间，默认为 FIND_TIMEOUT（5.0秒）。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from auto_engine_client.api.by import By
        
        # 单文件上传
        selector = By.desc('选择文件')
        upload_files(selector, 'C:\\Users\\user\\Documents\\file.png')
        
        # 传入列表（只使用第一个）
        selector = By.clazz('Button')
        upload_files(selector, ['C:\\file1.png', 'C:\\file2.jpg'])
        
        # 使用自定义超时时间
        upload_files(selector, 'C:\\file.png', timeout=10.0)
    
    注意事项:
        1. 函数会自动验证文件是否存在，不存在的文件会导致上传失败。
        2. 如果传入多个文件，只会使用第一个文件，其他文件会被忽略。
        3. 该函数使用 RPA 方式操作文件对话框，需要文件对话框能够正常打开。
        4. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return engine_automator.upload_files(selector, file_paths, timeout)
