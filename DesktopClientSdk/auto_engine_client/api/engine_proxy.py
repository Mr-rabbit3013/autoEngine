# -*- coding:utf-8 -*-
# Time:1/25/25
# Author:秋田
# FileName:engine_proxy.py
# SoftWare:PyCharm
"""
引擎代理模块，提供统一的 API 接口来访问驱动层实现
通过引擎管理器可以动态切换使用 webdriver 或 automator 引擎
"""
from typing import Optional

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.api.click_event_type import ClickEvent
from auto_engine_client.clients.engine_manager import EngineManager, EngineType
from auto_engine_client.cloud_engine_context import logger

FIND_TIMEOUT = 5.0


def get_current_engine():
    """获取当前引擎实例"""
    return EngineManager.get_instance().get_current_engine()


def set_engine(engine_type: str) -> bool:
    """
    设置当前使用的引擎
    
    :param engine_type: 引擎类型，'webdriver' 或 'automator'
    :return: 是否设置成功
    """
    if engine_type.lower() == 'webdriver':
        return EngineManager.get_instance().set_engine(EngineType.WEBDRIVER)
    elif engine_type.lower() == 'automator':
        return EngineManager.get_instance().set_engine(EngineType.AUTOMATOR)
    else:
        logger.error(f"不支持的引擎类型: {engine_type}")
        return False


def get_engine_type() -> str:
    """
    获取当前引擎类型
    
    :return: 当前引擎类型字符串 ('webdriver' 或 'automator')
    """
    return EngineManager.get_instance().get_engine_type().value


# 以下函数提供统一的 API 接口，自动使用当前设置的引擎

def preload_engine(shell_cmd: str, args: str):
    """预加载引擎"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    
    if engine_type == 'webdriver':
        return engine.preload_webdriver_automator(shell_cmd, args)
    else:
        return engine.preload_win_automator(shell_cmd, args)


def click(x, y, times: int = 1, click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool:
    """点击操作"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    
    click_type = click_event.value if isinstance(click_event, ClickEvent) else click_event
    
    if engine_type == 'webdriver':
        return engine.click_location(x=x, y=y, times=times, click_event=click_type)
    else:
        return engine.touch_location(x=x, y=y, times=times, key_event=click_type)


def click_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT,
                      click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool:
    """通过选择器点击"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    
    click_type = click_event.value if isinstance(click_event, ClickEvent) else click_event
    
    if engine_type == 'webdriver':
        return engine.click(selector, times, timeout, click_type)
    else:
        return engine.touch(selector, times, timeout, click_type)


def touch(x, y, times: int = 1) -> bool:
    """触摸操作"""
    engine = get_current_engine()
    return engine.touch_location(x, y, times)


def touch_by_selector(selector: BySelector, times: int = 1, timeout: float = FIND_TIMEOUT) -> bool:
    """通过选择器触摸"""
    engine = get_current_engine()
    return engine.touch(selector, times, timeout)


def hover(x, y) -> bool:
    """悬停操作"""
    engine = get_current_engine()
    return engine.hover_location(x, y)


def hover_by_selector(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """通过选择器悬停"""
    engine = get_current_engine()
    return engine.hover(selector, timeout)


def swipe(*args) -> bool:
    """滑动操作"""
    engine = get_current_engine()
    if isinstance(args[0], tuple):
        return engine.swipe_location(args[0][0], args[0][1], args[0][2], args[0][3], args[1])
    elif isinstance(args[0], int):
        return engine.swipe_location(args[0], args[1], args[2], args[3], args[4])
    return False


def swipe_by_points(point_array, steps) -> bool:
    """通过点数组滑动"""
    engine = get_current_engine()
    return engine.swipe_array(arrayPoints=point_array, steps=steps)


def drag(*args) -> bool:
    """拖动操作"""
    engine = get_current_engine()
    if isinstance(args[0], tuple):
        return engine.drag_location(args[0][0], args[0][1], args[0][2], args[0][3], args[1])
    elif isinstance(args[0], int):
        return engine.drag_location(args[0], args[1], args[2], args[3], args[4])
    return False


def drag_by_points(point_array, steps) -> bool:
    """通过点数组拖动"""
    engine = get_current_engine()
    return engine.drag_array(arrayPoints=point_array, steps=steps)


def text(selector: BySelector, text: str, timeout: float = FIND_TIMEOUT, is_clear: bool = True) -> bool:
    """输入文本"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    
    if engine_type == 'webdriver':
        return engine.text(selector, text, timeout)
    else:
        return engine.text(selector, text, timeout, is_clear)


def get_text(selector: BySelector, timeout: float = FIND_TIMEOUT) -> str:
    """获取文本"""
    engine = get_current_engine()
    return engine.get_text(selector, timeout)


def get_property(selector: BySelector, property_str: str, timeout: float = FIND_TIMEOUT) -> str:
    """获取属性"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    
    # webdriver 使用 property，automator 使用 property_str
    prop_name = 'property' if engine_type == 'webdriver' else 'property_str'
    if hasattr(engine, 'get_property'):
        return engine.get_property(selector, property_str, timeout)
    return ""


def exists(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """检查元素是否存在"""
    engine = get_current_engine()
    return engine.exists(selector, timeout)


def wait(selector: BySelector, timeout: float = FIND_TIMEOUT) -> bool:
    """等待元素出现"""
    engine = get_current_engine()
    return engine.wait(selector, timeout)


def get_parents(selector: BySelector, timeout: float = FIND_TIMEOUT):
    """获取父元素"""
    engine = get_current_engine()
    return engine.get_parents(selector, timeout)


def get_child(selector: BySelector, index: int, timeout: float = FIND_TIMEOUT):
    """获取子元素"""
    engine = get_current_engine()
    return engine.get_child(selector, index, timeout)


def get_children_count(selector: BySelector, timeout: float = FIND_TIMEOUT) -> int:
    """获取子元素数量"""
    engine = get_current_engine()
    return engine.get_children_count(selector, timeout)


def get_selector_count(selector: BySelector, timeout: float = FIND_TIMEOUT) -> int:
    """获取匹配选择器的元素数量"""
    engine = get_current_engine()
    return engine.get_selector_count(selector, timeout)


def home() -> None:
    """模拟按下 Home 键"""
    engine = get_current_engine()
    return engine.home()


def back() -> None:
    """模拟按下返回键"""
    engine = get_current_engine()
    return engine.back()


def recent() -> None:
    """模拟按下最近任务键"""
    engine = get_current_engine()
    return engine.recent()


def start_app(name: str, paramters: (list, str)) -> None:
    """启动应用"""
    engine = get_current_engine()
    return engine.start_app(name, paramters)


def open_url(url: str) -> None:
    """打开 URL"""
    engine = get_current_engine()
    return engine.open_url(url)


def snapshot(path: str = "") -> str:
    """截取屏幕快照"""
    engine = get_current_engine()
    return engine.snapshot(path)


def get_snapshot_file_key() -> str:
    """获取快照文件的唯一标识"""
    engine = get_current_engine()
    if hasattr(engine, 'get_snapshot_file_key'):
        return engine.get_snapshot_file_key()
    return ""


def get_screen_shot() -> str:
    """获取当前屏幕的截图"""
    engine = get_current_engine()
    if hasattr(engine, 'get_screen_shot'):
        return engine.get_screen_shot()
    return ""


def dump(path: str = "") -> str:
    """转储页面布局信息"""
    engine = get_current_engine()
    return engine.dump(path)


def dump_tree():
    """获取页面 UI 树结构"""
    engine = get_current_engine()
    return engine.dump_tree()


def execute_shell_command(shell: str) -> bool:
    """执行 shell 命令"""
    engine = get_current_engine()
    return engine.execute_shell_command(shell)


def find_selector_by_ocr(byText: str) -> str:
    """通过 OCR 查找元素选择器"""
    engine = get_current_engine()
    return engine.find_selector_by_ocr(byText)


def get_display_width() -> int:
    """获取屏幕宽度"""
    engine = get_current_engine()
    return engine.get_display_width()


def get_display_height() -> int:
    """获取屏幕高度"""
    engine = get_current_engine()
    return engine.get_display_height()


def send_keyboard(key_text: str):
    """发送键盘输入"""
    engine = get_current_engine()
    return engine.send_keyboard(key_text)


# Web 相关 API
def get_cookies():
    """获取 Cookie（仅 WebDriver）"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    if engine_type == 'webdriver':
        return engine.get_cookies()
    return []


def request(method: str, url: str, **kwargs):
    """发送 HTTP 请求（仅 WebDriver）"""
    engine = get_current_engine()
    engine_type = get_engine_type()
    if engine_type == 'webdriver':
        return engine.request(method, url, **kwargs)
    raise RuntimeError("request 方法仅支持 WebDriver 引擎")

