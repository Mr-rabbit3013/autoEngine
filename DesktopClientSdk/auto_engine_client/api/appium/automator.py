#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Time:2026/3/19
# Author:自动生成
# FileName:automator.py
# SoftWare:PyCharm
"""
Appium 自动化 API（与 api/web、api/app 的使用形态保持一致）。

说明：
- 这里维护一个轻量级的单例 EngineAppiumClient，便于脚本直接调用 close()；
- 初始化建议仍由业务侧显式调用 init_appium/init_webdriver；
  若未初始化就调用 close，会直接返回 False。
"""

from typing import Any, Dict

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.api.click_event_type import ClickEvent
from auto_engine_client.drivers.appium_impl import EngineAppiumClient

FIND_TIMEOUT = 5.0

engine_appium = EngineAppiumClient()


def init_webdriver() -> bool:
    return engine_appium.init_webdriver()


def init_appium(remote_url: str, desired_caps: Dict[str, Any]) -> bool:
    return engine_appium.init_appium(remote_url=remote_url, desired_caps=desired_caps)


def stop_webdriver() -> bool:
    return engine_appium.stop_webdriver()


def preload_engine(shell_cmd: str, args: str):
    return engine_appium.preload_webdriver_automator(shell_cmd, args)


def close(target: str = "") -> bool:
    """
    关闭 Appium 场景下的应用：
    - target 为空：关闭当前会话对应 app（由 caps 的 appPackage 推断）/ 或 quit session
    - target 非空：按 appPackage 关闭指定 app
    """
    return engine_appium.close(target)


def get_page() -> str:
    """
    获取当前 Appium 控制页面句柄信息：
    - 返回当前 Activity（栈顶）
    """
    return engine_appium.get_page()


def get_view_hierarchy() -> list[str]:
    """
    获取当前 Appium 会话下可切换页面集合（targetIds）。
    """
    return engine_appium.get_view_hierarchy()


def switch_view(target: str, ext_params: Any = None) -> bool:
    """
    Android 端切换 App（激活/启动应用）。

    - target：appPackage（或你们约定用于 start_app/activate_app 的应用标识）
    - ext_params 可选：
        - activity / app_args / args：作为 activity 传给 start_app
    """
    if ext_params is None:
        ext_params = {}
    app_args = ""
    if isinstance(ext_params, dict):
        app_args = (
            ext_params.get("app_args")
            or ext_params.get("args")
            or ext_params.get("activity")
            or ""
        )
    else:
        app_args = str(ext_params)
    return engine_appium.start_app(target, app_args)


def switchView(target: str, ext_params: Any = None) -> bool:
    return switch_view(target, ext_params)


def open_url(url: str) -> bool:
    return engine_appium.open_url(url)


def goto(url: str, timeout: int = 30000) -> None:
    return engine_appium.goto(url=url, timeout=timeout)


def click(x, y, times: int = 1, click_event: (ClickEvent, str) = ClickEvent.CLICK.value) -> bool:
    click_type = click_event
    if isinstance(click_event, ClickEvent):
        click_type = click_event.value
    return engine_appium.click_location(x=x, y=y, times=times, click_event=click_type)


def click_batch(coords, pause_ms: int = 0) -> bool:
    """批量点击多个坐标（W3C Actions 一次 HTTP 提交 N 次点击）

    用于多点点击场景（如出牌），避免 N 次 HTTP round-trip。
    牌数较少（<=2）时建议用 click 串行，批量有固定开销。

    Args:
        coords: 坐标列表 [(x, y), ...]
        pause_ms: 每次 down/up 后停留毫秒（给选中动画时间），0=不停留

    Returns:
        True 成功，False 失败
    """
    return engine_appium.tap_locations_batch(coords, pause_ms=pause_ms)


def click_by_selector(
    selector: BySelector,
    times: int = 1,
    timeout: float = FIND_TIMEOUT,
    click_event: (ClickEvent, str) = ClickEvent.CLICK,
) -> bool:
    click_type = click_event
    if isinstance(click_event, ClickEvent):
        click_type = click_event.value
    return engine_appium.click(selector, times, timeout, click_type)


def touch(x, y, times: int = 1) -> bool:
    return engine_appium.touch_location(x, y, times)


def touch_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT) -> bool:
    return engine_appium.touch(selector, times, timeout)


def text(selector: BySelector, text: str, timeout: float = FIND_TIMEOUT) -> bool:
    return engine_appium.text(selector, text, timeout)


def get_text(selector: BySelector, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_text(selector, timeout)


def get_property(selector: BySelector, property_str: str, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_property(selector, property_str, timeout)


def exists(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return engine_appium.exists(selector, timeout)


def wait(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    return engine_appium.wait(selector, timeout)


def get_parents(selector: BySelector, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_parents(selector, timeout)


def get_child(selector: BySelector, index: int, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_child(selector, index, timeout)


def get_children_count(selector: BySelector, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_children_count(selector, timeout)


def get_selector_count(selector: BySelector, timeout: float = FIND_TIMEOUT):
    return engine_appium.get_selector_count(selector, timeout)


def swipe(*args) -> bool:
    """
    与 web API 一致：
    - swipe((sx, sy, ex, ey), steps)
    - swipe(sx, sy, ex, ey, steps)
    """
    return engine_appium.swipe(*args)


def drag(*args) -> bool:
    """
    与 web API 一致：
    - drag((sx, sy, ex, ey), steps)
    - drag(sx, sy, ex, ey, steps)
    """
    return engine_appium.drag(*args)


def swipe_by_points(point_array, steps):
    return engine_appium.swipe_array(arrayPoints=point_array, steps=int(steps))


def drag_by_points(point_array, steps):
    return engine_appium.drag_array(arrayPoints=point_array, steps=int(steps))


def home() -> bool:
    return engine_appium.home()


def back() -> bool:
    return engine_appium.back()


def recent() -> bool:
    return engine_appium.recent()


def start_app(package_name: str, app_args: str) -> None:
    return engine_appium.start_app(package_name, app_args)


def snapshot(path: str = "", use_adb: bool = False):
    """
    截取当前屏幕的快照并保存到指定路径。

    :param path: 快照保存路径。如果为空，则使用默认路径。
    :param use_adb: True 时优先使用 adb 直连截图（更快），失败回退 Appium；
                    False 时走 Appium Server 截图（默认，向后兼容）
    :return: 快照结果（True/False）。
    """
    if not path:
        path = "appium_snapshot.png"
    return engine_appium.snapshot(path, use_adb=use_adb)


def adb_screenshot(path: str, timeout: float = 10.0) -> bool:
    """通过 adb 截图（不经过 Appium Server），比 snapshot 更快。

    Args:
        path: 截图保存路径
        timeout: adb 命令超时秒数

    Returns:
        True 截图成功，False 失败
    """
    return engine_appium.adb_screenshot(path, timeout)


def get_udid() -> str:
    """获取当前 Appium 会话的设备 adb serial (udid)。"""
    return engine_appium.get_udid()


def dump(path: str = "") -> str:
    return engine_appium.dump(path)


def dump_tree():
    return engine_appium.dump_tree()


def execute_shell_command(shell: str) -> bool:
    return engine_appium.execute_shell_command(shell)


def get_display_width() -> int:
    return engine_appium.get_display_width()


def get_display_height() -> int:
    return engine_appium.get_display_height()


def find_selector_by_ocr(by_text: str, use_adb: bool = True, screenshot_path: str = "") -> str:
    """通过 OCR 查找元素选择器

    :param by_text: 要查找的文本内容。
    :param use_adb: True 时优先使用 adb 直连截图（更快），默认 True。
    :param screenshot_path: 截图保存路径。为空时使用临时文件（OCR 后自动删除）；
                            非空时截图保存到此路径且不删除，供调用方复用（如识别接口），
                            避免重复截图。
    :return: OCR 匹配结果列表。
    """
    return engine_appium.find_selector_by_ocr(by_text, use_adb=use_adb, screenshot_path=screenshot_path)


def send_keyboard(key_text: str):
    return engine_appium.send_keyboard(key_text)


def save_element_screenshot(selector: BySelector, save_path: str, timeout: float = FIND_TIMEOUT) -> bool:
    return engine_appium.save_element_screenshot(selector, save_path, timeout)

