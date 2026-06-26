# -*- coding:utf-8 -*-
# Time:4/3/25 AM10:56
# Author:秋田
# FileName:automator_client_impl.py
# SoftWare:PyCharm
import json
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
from collections import OrderedDict
from re import Pattern
from typing import List, Dict, Any, Optional

from auto_engine_client.api.by import By
from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.api.click_event_type import ClickEvent
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.automation_impl.drivers_context_impl import UiAutoDumpService, automator_context_service
from auto_engine_client.drivers.ocr_driver_impl import process_long_image_with_rapidocr
from auto_engine_client.error.parameter_error import ParameterError
from auto_engine_client.error.target_not_found_error import TargetNotFoundError


def _find_object_by_selector(by_selector) -> List:
    """
    根据多个条件筛选并返回最终的对象列表，剔除重复的返回值。
    :param by_selector: BySelector 对象，包含多个筛选条件
    :return: 符合所有条件的对象列表（无重复）
    """
    if not isinstance(by_selector, BySelector):
        logger.error("Invalid input: by_selector must be an instance of BySelector.")
        return []

    try:
        index = by_selector.mIndex if by_selector.mIndex is not None else 0

        logger.info('findObjectByTemplate start')

        # 定义一个递归函数来处理主文档和 iframe
        def find_objects_in_context(context) -> List:
            objects = []
            try:
                # 处理正则表达式匹配
                if isinstance(by_selector.mText, Pattern):
                    logger.info(f'find_elements_by_text_pattern: {by_selector.mText.pattern}')
                    objects.extend(automator_context_service.find_elements_by_text(by_selector.mText.pattern))
                if isinstance(by_selector.mDesc, Pattern):
                    logger.info(f'find_elements_by_desc_pattern: {by_selector.mDesc.pattern}')
                    objects.extend(automator_context_service.find_elements_by_desc(by_selector.mDesc.pattern))
                if isinstance(by_selector.mTag, Pattern):
                    logger.info(f'find_elements_by_tag_pattern: {by_selector.mTag.pattern}')
                    objects.extend(automator_context_service.find_elements_by_tag(by_selector.mTag.pattern))
                if isinstance(by_selector.mDesc, Pattern):
                    logger.info(f'find_elements_by_desc_pattern: {by_selector.mDesc.pattern}')
                    objects.extend(automator_context_service.find_elements_by_desc(by_selector.mDesc.pattern))
                # 根据不同的选择器类型查找对象
                if isinstance(by_selector.mClazz, str) and by_selector.mClazz:
                    logger.info(f'find_elements_by_class_name: {by_selector.mClazz}')
                    objects.extend(automator_context_service.find_elements_by_class_name(by_selector.mClazz))
                if isinstance(by_selector.mText, str) and by_selector.mText:
                    logger.info(f'find_elements_by_text: {by_selector.mText}')
                    objects.extend(automator_context_service.find_elements_by_text(by_selector.mText))
                if isinstance(by_selector.mXpath, str) and by_selector.mXpath:
                    logger.info(f'find_elements_by_xpath: {by_selector.mXpath}')
                    objects.extend(automator_context_service.find_elements_by_xpath(by_selector.mXpath))
                if isinstance(by_selector.mRes, str) and by_selector.mRes:
                    logger.info(f'find_elements_by_id: {by_selector.mRes}')
                    objects.extend(automator_context_service.find_elements_by_id(by_selector.mRes))
                if isinstance(by_selector.mDesc, str) and by_selector.mDesc:
                    logger.info(f'find_elements_by_desc: {by_selector.mDesc}')
                    objects.extend(automator_context_service.find_elements_by_desc(by_selector.mDesc))
                if isinstance(by_selector.mTag, str) and by_selector.mTag:
                    logger.info(f'find_elements_by_tag: {by_selector.mTag}')
                    objects.extend(automator_context_service.find_elements_by_tag(by_selector.mTag))
            except Exception as e:
                logger.error(f"Error while finding objects: {e}", exc_info=True)
            return objects

        # 从当前页面开始查找
        all_objects = find_objects_in_context(automator_context_service.get_focused_control())

        # 使用集合去重（基于对象的唯一标识符）
        unique_objects = OrderedDict()  # 保持插入顺序的同时去重
        for obj in all_objects:
            obj_id = id(obj)  # 使用对象的内存地址作为唯一标识符
            unique_objects[obj_id] = obj

        # 将去重后的对象转换为列表
        all_objects = list(unique_objects.values())

        # 多条件筛选逻辑
        def matches_all_conditions(obj) -> bool:
            """
            验证对象是否满足所有条件。
            :param obj: 控件对象
            :return: 是否满足所有条件
            """
            try:
                if by_selector.mClazz and obj['@class'] != by_selector.mClazz:
                    return False
                if by_selector.mText:
                    if isinstance(by_selector.mText, str) and obj['@text'] != by_selector.mText:
                        return False
                    if isinstance(by_selector.mText, Pattern) and not by_selector.mText.match(obj['@text']):
                        return False
                if by_selector.mRes and obj['@resource-id'] != by_selector.mRes:
                    return False
                if by_selector.mDesc:
                    if isinstance(by_selector.mDesc, str) and obj['@content-desc'] != by_selector.mDesc:
                        return False
                    if isinstance(by_selector.mDesc, Pattern) and not by_selector.mDesc.match(obj['@content-desc']):
                        return False
                if by_selector.mTag:
                    if isinstance(by_selector.mTag, str) and obj['@tag'] != by_selector.mTag:
                        return False
                    if isinstance(by_selector.mTag, Pattern) and not by_selector.mTag.match(obj['@tag']):
                        return False
                return True
            except Exception as e:
                logger.error(f"Error while validating object conditions: {e}")
                return False

        if len(all_objects) > 0:
            pass
        # 筛选符合条件的对象
        filtered_objects = [obj for obj in all_objects if matches_all_conditions(obj)]

        # 根据索引返回结果
        if index > 0:
            result = filtered_objects[index] if index < len(filtered_objects) else None
        else:
            result = filtered_objects

        logger.info(f"Found {len(filtered_objects)} unique objects matching all conditions.")
        return result

    except BaseException as e:
        logger.error(f"Unexpected error in _find_object_by_selector: {e}")
        raise e
    finally:
        logger.info('findObjectByTemplate end')


def _loop_find_target(by_selector, timeout, interval=0.01):
    if by_selector is None:
        return None
    if not isinstance(by_selector, BySelector):
        raise ParameterError(by_selector)
    start_time = int(time.time())
    count = 0
    while True:
        try:
            loop_time = int(time.time())
            print(count)
            count = count + 1
            target = _find_object_by_selector(by_selector)
            if target is not None:
                if isinstance(target, list):
                    if len(target) > 0:
                        return target
                else:
                    return target
            else:
                logger.info('empty')
            logger.info('coast time between :' + str(int(time.time()) - loop_time) + " ms")
        except BaseException as e:
            logger.info(str(e))
        logger.info("next loop")
        try:
            if int(time.time()) - timeout > start_time:
                break
        except BaseException as e:
            print(str(e))
            break
        time.sleep(interval)
    raise TargetNotFoundError("target %s is not found" + str(by_selector.__str__()))


def find_selector(by_selector, timeout):
    if by_selector.mUiObject is None:
        return _loop_find_target(by_selector, timeout)
    else:
        if engine_automator.automator_driver.is_exists(by_selector.mUiObject, timeout):
            return by_selector.mUiObject
        return None


class EngineAutomatorClient(object):

    def __init__(self):
        """
        初始化浏览器上下文管理对象
        """
        self.is_start = False
        self.page_index = -1
        self.current_app = ''
        self.property_map = {
            'visibleBounds': 'self._get_bounds'
        }
        self.automator_driver: UiAutoDumpService = automator_context_service
        self._cookies_dir = os.path.join(os.path.expanduser("~/chromium"), "cookies.json")
        # need to run only once to download and load models into memory
        self.task_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, name="Automator-Thread")
        self.thread.start()

    def _run(self):
        while not self.stop_event.is_set():
            try:
                task, args, kwargs = self.task_queue.get(timeout=1)
                result = task(*args, **kwargs)
                self.result_queue.put(result)
                self.task_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in task: {e}")
                self.result_queue.put(e)

    def init_automator(self):
        self.task_queue.put((self._init_automator, (), {}))
        return self.result_queue.get()

    def _init_automator(self):
        """启动浏览器实例并初始化配置"""
        self.automator_driver.main()

    def preload_win_automator(self, shell_cmd: str, args: str):
        self.task_queue.put((self._preload_win_automator, (shell_cmd, args), {}))
        return self.result_queue.get()

    def _preload_win_automator(self, shell_cmd: str, args: str):
        """启动浏览器实例并初始化配置"""
        return self.automator_driver.preload_win_automator(shell_cmd, args)

    def stop_automator(self):
        self.task_queue.put((self._stop_automator, (), {}))
        return self.result_queue.get()

    def _stop_automator(self):
        """关闭浏览器并保存会话状态"""
        self.automator_driver.stop()

    def close(self, target: str = "") -> bool:
        """
        关闭应用/窗口：
        - target 为空：关闭当前前台窗口
        - target 非空：关闭标题包含 target 的窗口（或 kill 对应进程名）
        """
        self.task_queue.put((self._close, (target,), {}))
        return self.result_queue.get()

    def _close(self, target: str = "") -> bool:
        return bool(self.automator_driver.close(target))

    def get_page(self) -> str:
        """
        获取当前控制页面句柄信息：
        - UIAutomator(Windows) 返回当前前台窗口标题
        """
        self.task_queue.put((self._get_page, (), {}))
        return self.result_queue.get()

    def _get_page(self) -> str:
        try:
            return str(self.automator_driver.get_page() or "")
        except Exception:
            return ""

    def get_view_hierarchy(self) -> list:
        """
        获取当前 Win32 可切换视图集合（targetIds）。
        """
        self.task_queue.put((self._get_view_hierarchy, (), {}))
        return self.result_queue.get()

    def _get_view_hierarchy(self) -> list:
        try:
            return self.automator_driver.get_view_hierarchy() or []
        except Exception:
            return []

    def switch_view(self, target: str, ext_params: Optional[Dict[str, Any]] = None) -> bool:
        """
        Win32：把后台窗口激活到前台（可选指定子窗口）。

        - target：应用窗口标题子串（用于匹配顶层窗口）
        - ext_params:
            - child_title：子窗口标题子串（用于优先聚焦该子窗口）
        """
        if ext_params is None:
            ext_params = {}
        self.task_queue.put((self._switch_view, (target, ext_params), {}))
        return bool(self.result_queue.get())

    def _switch_view(self, target: str, ext_params: Dict[str, Any]) -> bool:
        try:
            return bool(self.automator_driver.switch_view(target=target, ext_params=ext_params))
        except Exception:
            return False

    def touch(self, selector, times, timeout, click_event=ClickEvent.CLICK.value):
        self.task_queue.put((self._touch, (selector, times, timeout, click_event), {}))
        return self.result_queue.get()

    def _touch(self, selector, times, timeout, click_event):
        for _ in range(0, times):
            if isinstance(selector, tuple):
                obj = selector
                self.automator_driver.mouse_click(x=obj[0], y=obj[1])
            elif isinstance(selector, BySelector):
                objects = find_selector(selector, timeout)
                if isinstance(objects, list):
                    obj = objects[0]
                    if click_event == ClickEvent.CLICK.value:
                        return self.automator_driver.touch(obj)
                    if click_event == ClickEvent.RIGHT_CLICK.value:
                        return self.automator_driver.touch_right_click(obj)
                    if click_event == ClickEvent.MIDDLE_CLICK.value:
                        return self.automator_driver.touch_middle_click(obj)
                    if click_event == ClickEvent.DOUBLE_CLICK.value:
                        return self.automator_driver.touch_double_click(obj)
                    return False
                elif isinstance(objects, dict):
                    obj = objects
                    if click_event == ClickEvent.CLICK.value:
                        return self.automator_driver.touch(obj)
                    if click_event == ClickEvent.RIGHT_CLICK.value:
                        return self.automator_driver.touch_right_click(obj)
                    if click_event == ClickEvent.MIDDLE_CLICK.value:
                        return self.automator_driver.touch_middle_click(obj)
                    if click_event == ClickEvent.DOUBLE_CLICK.value:
                        return self.automator_driver.touch_double_click(obj)
                    return False
                else:
                    return False
            else:
                return False
        return True

    def touch_location(self, x, y, times, key_event=ClickEvent.CLICK.value):
        self.task_queue.put((self._touch_location, (x, y, times, key_event), {}))
        return self.result_queue.get()

    def _touch_location(self, x, y, times, key_event=ClickEvent.CLICK.value):
        for _ in range(0, times):
            if key_event == ClickEvent.CLICK.value:
                self.automator_driver.mouse_click(x=x, y=y)
            if key_event == ClickEvent.RIGHT_CLICK.value:
                self.automator_driver.mouse_right_click(x=x, y=y)
            if key_event == ClickEvent.MIDDLE_CLICK.value:
                self.automator_driver.mouse_middle_click(x=x, y=y)
            if key_event == ClickEvent.DOUBLE_CLICK.value:
                self.automator_driver.mouse_double_click(x=x, y=y)
        return True

    def swipe_location(self, start_x, start_y, end_x, end_y, steps):
        self.task_queue.put((self._swipe_location, (start_x, start_y, end_x, end_y, steps), {}))
        return self.result_queue.get()

    def _swipe_location(self, start_x, start_y, end_x, end_y, steps):
        self.automator_driver.swipe_location(start_x, start_y, end_x, end_y, steps)
        return True

    def swipe_array(self, arrayPoints, steps):
        self.task_queue.put((self._swipe_array, (arrayPoints, steps), {}))
        return self.result_queue.get()

    def _swipe_array(self, arrayPoints, steps):
        self.automator_driver.swipe_local_array(arrayPoints, steps)
        return True

    def drag_location(self, start_x, start_y, end_x, end_y, steps):
        self.task_queue.put((self._drag_location, (start_x, start_y, end_x, end_y, steps), {}))
        return self.result_queue.get()

    def _drag_location(self, start_x, start_y, end_x, end_y, steps):
        self.automator_driver.drag_location(start_x, start_y, end_x, end_y, steps)
        return True

    def drag_array(self, arrayPoints, steps):
        self.task_queue.put((self._drag_array, (arrayPoints, steps), {}))
        return self.result_queue.get()

    def _drag_array(self, arrayPoints, steps):
        self.automator_driver.drag_array(arrayPoints, steps)
        return True

    def text(self, selector, text, timeout, is_clear):
        self.task_queue.put((self._text, (selector, text, timeout, is_clear), {}))
        return self.result_queue.get()

    def _text(self, selector, text, timeout, is_clear):
        if isinstance(selector, tuple):
            obj = selector
            self.automator_driver.mouse_click(x=obj[0], y=obj[1])
            self.automator_driver.keyboard_input(text)
        elif isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            return self.automator_driver.text(objects, text, is_clear)
        else:
            return False

    def get_text(self, selector, timeout):
        self.task_queue.put((self._get_text, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_text(self, selector, timeout):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, dict):
                obj = objects
            else:
                return False
            return obj.get("@text")
        else:
            return False

    def get_property(self, selector, property, timeout):
        self.task_queue.put((self._get_property, (selector, property, timeout), {}))
        return self.result_queue.get()

    def _get_bounds(self, selector, timeout):
        if isinstance(selector, dict):
            return self.automator_driver.get_bounds_rect(selector)
        return None

    def _get_property(self, selector, property, timeout):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, dict):
                obj = objects
            else:
                return None
            if property in self.property_map.keys():
                return eval(f'{self.property_map.get(property)}(obj,timeout)')
            else:
                return obj.get(f"@{property}")
        else:
            return None

    def exists(self, selector, timeout):
        self.task_queue.put((self._exists, (selector, timeout), {}))
        return self.result_queue.get()

    def _exists(self, selector, timeout):
        try:
            if isinstance(selector, BySelector):
                objects = find_selector(selector, timeout)
                if isinstance(objects, list):
                    obj = objects[0]
                elif isinstance(objects, dict):
                    obj = objects.get('control', None)
                else:
                    return False
                if obj is not None:
                    return True
                return False
            else:
                return False
        except TargetNotFoundError as e:
            return False

    def wait(self, selector, timeout):
        self.task_queue.put((self._wait, (selector, timeout), {}))
        return self.result_queue.get()

    def _wait(self, selector, timeout):
        # 实现等待逻辑
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, dict):
                obj = objects.get('control', None)
            else:
                raise TargetNotFoundError('no selector')
            if obj is not None:
                return True
            return False
        else:
            raise TargetNotFoundError('no selector')

    def get_parents(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_parents, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_parents(self, selector: BySelector, timeout: float):
        app_name = ''
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                objects = objects[0]
            parent_obj = self.automator_driver.get_parents(app_name, objects)
            if parent_obj is not None and isinstance(parent_obj, dict) and parent_obj.__contains__("control"):
                result_selector = BySelector()
                result_selector.mUiObject = parent_obj
                return result_selector
            return None
        else:
            return None

    def get_child(self, selector: BySelector, index: int, timeout: float):
        self.task_queue.put((self._get_child, (selector, index, timeout), {}))
        return self.result_queue.get()

    def _get_child(self, selector: BySelector, index: int, timeout: float):
        app_name = ''
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                objects = objects[0]
            elif isinstance(objects, dict):
                pass
            else:
                return None
            child_obj = self.automator_driver.get_child(app_name, objects, index)
            if child_obj is not None and isinstance(child_obj, dict) and child_obj.__contains__("control"):
                result_selector = BySelector()
                result_selector.mUiObject = child_obj
                return result_selector
            return None
        elif isinstance(selector, dict) and selector.__contains__("control"):
            return self.automator_driver.get_child(app_name, selector, index)
        else:
            return None

    def get_children_count(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_children_count, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_children_count(self, selector: BySelector, timeout: float):
        app_name = ''
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                objects = objects[0]
            return self.automator_driver.get_children_count(objects)
        else:
            return None

    def get_selector_count(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_selector_count, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_selector_count(self, selector: BySelector, timeout: float):
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                obj = objects
            elif isinstance(objects, dict):
                obj = [objects]
            else:
                return 0
            if obj is not None:
                return len(obj)
            return 0
        else:
            return 0

    def home(self):
        self.task_queue.put((self._home, (), {}))
        return self.result_queue.get()

    def _home(self):
        try:
            self.automator_driver.send_keyboard('{HOME}')
            logger.info("按下主页键")
            return True
        except Exception as e:
            logger.info(f"模拟主页键失败: {e}")
            return False

    def send_keyboard(self, temp_text):
        self.task_queue.put((self._send_keyboard, (temp_text,), {}))
        return self.result_queue.get()

    def _send_keyboard(self, key_text):
        try:
            logger.info("按下主页键")
            self.automator_driver.send_keyboard(key_text)
            return True
        except Exception as e:
            logger.info(f"模拟主页键失败: {e}")
            return False

    def back(self):
        self.task_queue.put((self._back, (), {}))
        return self.result_queue.get()

    def _back(self):
        try:
            self.automator_driver.send_keyboard('{Backspace}')
            logger.info("按下返回键")
            return True
        except Exception as e:
            logger.info(f"模拟返回键失败: {e}")
            return False

    def recent(self):
        self.task_queue.put((self._recent, (), {}))
        return self.result_queue.get()

    def _recent(self):
        try:
            self.automator_driver.send_keyboard('{Shift}{Tab}')
            logger.info("按下最近任务键")
            return True
        except Exception as e:
            logger.info(f"模拟最近任务键失败: {e}")
            return False

    def open_url(self, url):
        self.task_queue.put((self._open_url, (url,), {}))
        return self.result_queue.get()

    def _open_url(self, url):
        try:
            self.automator_driver.goto(url)
            logger.info(f"已打开 URL: {url}")
            return True
        except Exception as e:
            logger.info(f"打开 URL 失败: {e}")
            return False

    def snapshot(self, path):
        self.task_queue.put((self._snapshot, (path,), {}))
        return self.result_queue.get()

    def _snapshot(self, path):
        try:
            self.automator_driver.screenshot(path)
            return path
        except Exception as e:
            logger.info(f"截取快照失败: {e}")
            return False

    def save_element_screenshot(self, selector, save_path, timeout):
        """
        保存控件截图到指定路径
        
        :param selector: BySelector 对象
        :param save_path: 保存路径
        :param timeout: 超时时间
        :return: 是否成功
        """
        self.task_queue.put((self._save_element_screenshot, (selector, save_path, timeout), {}))
        return self.result_queue.get()

    def _save_element_screenshot(self, selector, save_path, timeout):
        """
        保存控件截图到指定路径的实际实现
        使用 Windows UI Automation 获取控件的边界框，然后截取该区域的屏幕截图
        """
        try:
            if not isinstance(selector, BySelector):
                logger.error("selector 必须是 BySelector 类型")
                return False
            
            # 查找元素
            objects = find_selector(selector, timeout)
            if not objects:
                logger.error("未找到元素")
                return False
            
            # 获取第一个元素
            if isinstance(objects, list):
                if len(objects) == 0:
                    logger.error("元素列表为空")
                    return False
                obj = objects[0]
            elif isinstance(objects, dict):
                obj = objects
            else:
                logger.error(f"不支持的元素类型: {type(objects)}")
                return False
            
            # 从对象中获取control
            if not isinstance(obj, dict) or 'control' not in obj:
                logger.error("元素对象中未找到control字段")
                return False
            
            control = obj.get('control')
            if not control:
                logger.error("control对象为空")
                return False
            
            # 使用Bitmap.FromControl截取控件截图
            from auto_engine_client.drivers.automation_impl.uiautomation.uiautomation import Bitmap
            
            # 获取控件的截图
            bitmap = Bitmap.FromControl(control)
            if not bitmap:
                logger.error("无法获取控件截图")
                return False
            
            # 保存图片
            import os
            os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else ".", exist_ok=True)
            bitmap.Save(save_path)
            logger.info(f"成功保存控件截图到: {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存控件截图失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def start_app(self, name, args):
        self.task_queue.put((self._start_app, (name, args), {}))
        return self.result_queue.get()

    def _start_app(self, name, args):
        # 实现启动应用的逻辑
        return self.automator_driver.start_app(name, args)

    def hover_location(self, x, y):
        self.task_queue.put((self._hover_location, (x, y,), {}))
        return self.result_queue.get()

    def _hover_location(self, x, y):
        """
        将鼠标移动到指定位置 (x, y)。
        如果坐标在显示范围内，则移动鼠标并返回 True，否则返回 False。
        """
        display_width = automator_context_service.get_display_width()
        display_height = automator_context_service.get_display_height()

        # 检查坐标是否在显示范围内
        if 0 <= x < display_width and 0 <= y < display_height:
            automator_context_service.mouse_move(x, y)
            return True
        else:
            return False

    def hover(self, selector, timeout=None):
        self.task_queue.put((self._hover, (selector, timeout,), {}))
        return self.result_queue.get()

    def _hover(self, selector, timeout):
        # 实现启动应用的逻辑
        if isinstance(selector, BySelector):
            if selector.mUiObject is None:
                objects = find_selector(selector, timeout)
            else:
                objects = selector.mUiObject
            if isinstance(objects, list):
                obj = objects[0]
                obj = obj.get('control', None)
            elif isinstance(objects, dict):
                obj = objects.get('control', None)
            else:
                return False
            if obj is not None:
                automator_context_service.mouse_move(obj.BoundingRectangle.xcenter(), obj.BoundingRectangle.ycenter())
                return True
            else:
                return False
        else:
            return False

    @staticmethod
    def save_dom_tree(dom_tree, path=None):
        dom_tree_json = json.dumps(dom_tree, ensure_ascii=False, indent=2)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(dom_tree_json)
            print(f"DOM 树已保存到指定路径: {path}")
            return path
        else:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as temp_file:
                temp_file.write(dom_tree_json)
                temp_file_path = temp_file.name
            print(f"DOM 树已保存到临时文件: {temp_file_path}")
            return temp_file_path

    def dump(self, path='temp.json'):
        self.task_queue.put((self._dump, (path,), {}))
        return self.result_queue.get()

    def _dump(self, path):
        dom_tree = self.automator_driver.dump()
        return self.save_dom_tree(dom_tree, path)

    def dump_tree(self):
        self.task_queue.put((self._dump_tree, (), {}))
        return self.result_queue.get()

    def _dump_tree(self):
        dom_tree = self.automator_driver.dump()
        return dom_tree

    def execute_shell_command(self, shell: str) -> bool:
        self.task_queue.put((self._execute_shell_command, (shell,), {}))
        return self.result_queue.get()

    def _execute_shell_command(self, shell: str) -> bool:
        """
               在子进程中执行 shell 命令，并返回执行结果。

               :param shell: 要执行的 shell 命令（字符串形式）
               :return: 包含执行结果的字典，包括：
                        - success: 是否成功执行
                        - stdout: 标准输出内容
                        - stderr: 错误输出内容
                        - returncode: 子进程的退出码
               """
        try:
            # 使用 subprocess.run 执行命令
            result = subprocess.run(
                shell,
                shell=True,  # 允许执行 shell 命令
                text=True,  # 将输出解码为字符串
                capture_output=True,  # 捕获标准输出和错误输出
                timeout=30  # 设置超时时间（可选）
            )

            # 返回执行结果
            return {
                "success": result.returncode == 0,  # 成功的标准是退出码为 0
                "stdout": result.stdout.strip(),  # 标准输出
                "stderr": result.stderr.strip(),  # 错误输出
                "returnCode": result.returncode  # 子进程的退出码
            }

        except subprocess.TimeoutExpired:
            # 如果命令执行超时
            return {
                "success": False,
                "stdout": "",
                "stderr": "Command execution timed out.",
                "returnCode": -1
            }

        except Exception as e:
            # 捕获其他异常
            return {
                "success": False,
                "stdout": "",
                "stderr": f"An error occurred: {str(e)}",
                "returnCode": -1
            }

    def get_display_width(self) -> int:
        self.task_queue.put((self._get_display_width, (), {}))
        return self.result_queue.get()

    def _get_display_width(self) -> int:
        return self.automator_driver.get_display_width()

    def get_display_height(self) -> int:
        self.task_queue.put((self._get_display_height, (), {}))
        return self.result_queue.get()

    def _get_display_height(self) -> int:
        return self.automator_driver._get_display_height()

    def find_selector_by_ocr(self, text):
        self.task_queue.put((self._find_selector_by_ocr, (text,), {}))
        return self.result_queue.get()

    def _find_selector_by_ocr(self, text):
        if not text:
            text = ""
        from auto_engine_client.execute.execute_script_mode import OcrSelectorModel
        try:
            # 编译正则表达式
            pattern = re.compile(f".*{re.escape(text)}.*")
            if pattern is None:
                return None
            # 生成快照路径
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
                temp_file_path = temp_file.name
            snapshot_path = self._snapshot(temp_file_path)
            if not snapshot_path:
                return None
            final_results = process_long_image_with_rapidocr(snapshot_path)
            ret = []
            for result in final_results:
                ocr_text = result.get("text", '')
                rect = result.get("rect")
                if pattern.match(ocr_text):
                    logger.info(f"find ocr match text: {ocr_text}")
                    x, y, w, h = rect
                    ret.append(OcrSelectorModel(ocr_text, (x, y, x + w, y + h)).__dict__)

            return ret
        except Exception as e:
            logger.error(f"An error occurred: {e}")
            return None

    def upload_files(self, selector, file_paths, timeout=5.0):
        """
        上传文件到指定的文件输入控件（RPA 方式）
        
        支持单文件上传，多个文件只选择第一个。
        
        :param selector: BySelector 对象，定位文件输入控件
        :param file_paths: 文件路径列表或单个文件路径字符串
        :param timeout: 超时时间，默认 5.0 秒
        :return: 是否成功
        """
        self.task_queue.put((self._upload_files, (selector, file_paths, timeout), {}))
        return self.result_queue.get()

    def _upload_files(self, selector, file_paths, timeout):
        """
        上传文件到指定的文件输入控件的实际实现（RPA 方式）
        
        流程：
        1. 点击文件上传控件（打开文件对话框）
        2. 等待文件对话框出现
        3. 在文件对话框的地址栏输入文件路径
        4. 按回车确认并选择文件
        """
        try:
            from pathlib import Path
            
            if not isinstance(selector, BySelector):
                logger.error("selector 必须是 BySelector 类型")
                return False
            
            # 处理文件路径：兼容单文件和多文件，但只选择第一个
            if isinstance(file_paths, str):
                # 单个文件路径
                file_path = file_paths
            elif isinstance(file_paths, (list, tuple)):
                # 多个文件路径，只选择第一个
                if len(file_paths) == 0:
                    logger.error("文件路径列表为空")
                    return False
                file_path = file_paths[0]
                if len(file_paths) > 1:
                    logger.warning(f"提供了 {len(file_paths)} 个文件，但只支持单文件上传，将使用第一个文件: {file_path}")
            else:
                logger.error(f"不支持的文件路径类型: {type(file_paths)}")
                return False
            
            # 验证文件是否存在
            path_obj = Path(file_path)
            if not path_obj.exists():
                logger.error(f"文件不存在: {file_path}")
                return False
            
            # 转换为绝对路径
            absolute_file_path = str(path_obj.absolute())
            logger.info(f"准备上传文件: {absolute_file_path}")
            
            # 1. 查找并点击文件上传控件
            objects = find_selector(selector, timeout)
            if not objects:
                logger.error("未找到文件上传控件")
                return False
            
            # 获取第一个元素
            if isinstance(objects, list):
                if len(objects) == 0:
                    logger.error("元素列表为空")
                    return False
                obj = objects[0]
            elif isinstance(objects, dict):
                obj = objects
            else:
                logger.error(f"不支持的元素类型: {type(objects)}")
                return False
            
            # 点击控件打开文件对话框
            logger.info("点击文件上传控件，打开文件对话框...")
            if isinstance(obj, dict) and 'control' in obj:
                control = obj['control']
                if control:
                    control.Click()
                    time.sleep(0.5)  # 等待文件对话框打开
                else:
                    logger.error("控件对象为空")
                    return False
            else:
                logger.error("元素对象中未找到control字段")
                return False
            
            # 2. 等待文件对话框出现（给一些时间让对话框打开）
            time.sleep(1)
            
            # 3. 在文件对话框的地址栏输入文件路径
            # 使用 Ctrl+L 或 Alt+D 聚焦地址栏，然后输入路径
            logger.info("在文件对话框地址栏输入文件路径...")
            from auto_engine_client.drivers.automation_impl.uiautomation.uiautomation import SendKeys
            
            # 方法1：使用 Ctrl+L 聚焦地址栏（适用于大多数文件对话框）
            SendKeys('{Ctrl}L', waitTime=0.5)
            time.sleep(0.3)
            
            # 输入文件路径
            SendKeys(absolute_file_path, waitTime=0.5)
            time.sleep(0.3)
            
            # 按回车确认
            SendKeys('{Enter}', waitTime=1)
            time.sleep(0.5)
            
            # 如果文件对话框还在，尝试点击"打开"按钮
            # 等待一下，看对话框是否自动关闭
            time.sleep(1)
            
            logger.info("文件上传操作完成")
            return True
            
        except Exception as e:
            logger.error(f"上传文件失败: {e}")
            import traceback
            traceback.print_exc()
            return False


engine_automator = EngineAutomatorClient()

if __name__ == '__main__':
    # engine 开启工作
    engine_automator.init_automator()

    engine_automator.start_app('Microsoft Edge', "https://www.taobao.com")

    login_selector = By.text('免费注册')
    engine_automator.touch(login_selector, 1, 10)

    input_selector = By.desc('请输入你的手机号码')
    engine_automator.text(input_selector, '1235121', 10)

    input_selector = By.desc_contains('输入你的手机号码')
    engine_automator.text(input_selector, '1191919912', 10)

    engine_automator.start_app('FileZilla', "")

    host_selector = By.text_contains('主机')
    engine_automator.text(host_selector, '123112331', 10)

    user_name_selector = By.text_contains('用户名')
    engine_automator.text(user_name_selector, 'qiutian', 10)

    file_selector = By.text('文件(F)')
    engine_automator.touch(file_selector, 1, 10)

    manager_selector = By.text_contains('站点管理器')
    engine_automator.touch(manager_selector, 1, 10)

    connect_selector = By.text('连接(C)')
    engine_automator.touch(connect_selector, 1, 10)

    if engine_automator.exists(By.text('确定(O)'), 4):
        engine_automator.touch(By.text('确定(O)'), 1, 4)

    file_list_selector = By.desc_contains('文件名;文件大小').clazz('ListControl')
    scroll_rect = engine_automator.get_property(file_list_selector, 'visibleBounds', 10)
    print(scroll_rect)
    center_x, center_y = (int(scroll_rect['left'] + scroll_rect['right']) / 2), int(
        (scroll_rect['top'] + scroll_rect['bottom']) / 2)
    engine_automator.swipe_location(center_x, center_y, center_x, center_y - 500, steps=200)

    connect_selector = By.text_contains('mypddzzbz')
    engine_automator.touch(connect_selector, 1, 10)

    connect_selector = By.text_contains('202504')
    engine_automator.touch(connect_selector, 1, 10)

    engine_automator.snapshot('temp.jpg')

    engine_automator.open_url('https://excalidraw.com/')
    time.sleep(2)
    engine_automator.touch(By.desc_contains("自由书写"), 1, 10)
    time.sleep(2)
    point_array = [(500, 600), (500, 700), (700, 700)]  # 拖动路径
    steps = 20  # 总步数
    engine_automator.drag_array(point_array, steps)
    time.sleep(2)

    menu = By.tag_contains("dropdown")
    engine_automator.touch(menu, 1, 10)

    print(f"imageControl 数量：{engine_automator.get_selector_count(By.clazz('ImageControl'), 10)}")

    parent_item = engine_automator.get_parents(By.desc_contains('自由书写'), 10)
    children_count = engine_automator.get_children_count(parent_item, 10)
    print(f"parent_item 数量：{children_count}")

    for index in range(0, children_count):
        child_selector = engine_automator.get_child(parent_item, index, 10)
        print(engine_automator.get_text(child_selector, 10))

    print(engine_automator.dump())
