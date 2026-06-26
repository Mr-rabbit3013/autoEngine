# -*- coding:utf-8 -*-
# Time:1/20/25 AM10:10
# Author:秋田
# FileName:webdriver_impl.py
# SoftWare:PyCharm
import json
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
from typing import Dict, Literal, Any, Optional

from playwright.sync_api import Locator

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.ocr_driver_impl import process_long_image_with_rapidocr
from auto_engine_client.drivers.webdriver_impl.playwright_impl import playwright_context, find_selector, PlayWrightContext
from auto_engine_client.utils.text_utills import TextUtils

FIND_TIMEOUT = 5.0


class EngineWebdriverClient(object):

    def __init__(self):
        # 初始化 Playwright 上下文
        self.playwright_context: PlayWrightContext = playwright_context
        self.property_map = {
            'visibleBounds': 'self._get_bounds'
        }
        # need to run only once to download and load models into memory
        self.task_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, name="Playwright-Thread")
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

    def init_webdriver(self):
        self.task_queue.put((self._init_webdriver, (), {}))
        return self.result_queue.get()

    def _init_webdriver(self):
        if not self.playwright_context.is_start:
            self.playwright_context.start()

    def preload_webdriver_automator(self, shell_cmd, args):
        self.task_queue.put((self._preload_webdriver_automator, (shell_cmd, args), {}))
        return self.result_queue.get()

    def request(self, method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                url: str,
                **kwargs) -> Dict[str, Any]:
        self.task_queue.put((self._request, (method, url), {**kwargs}))
        return self.result_queue.get()

    def _request(self, method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                 url: str,
                 **kwargs) -> Dict[str, Any]:
        return self.playwright_context.request(method, url, **kwargs)

    def _preload_webdriver_automator(self, shell_cmd, args):
        """启动浏览器实例并初始化配置"""
        # self.automator_driver.main()
        return self.playwright_context.preload_webdriver(shell_cmd, args)

    def stop_webdriver(self):
        self.task_queue.put((self._stop_webdriver, (), {}))
        return self.result_queue.get()

    def _stop_webdriver(self):
        if self.playwright_context:
            self.playwright_context.stop()

    def close(self, target: str = "") -> bool:
        """
        关闭浏览器能力：
        - target 为空：关闭整个浏览器
        - target 为 URL：关闭匹配该 URL 的 TAB 页面
        """
        self.task_queue.put((self._close, (target,), {}))
        return self.result_queue.get()

    def _close(self, target: str = "") -> bool:
        if not self.playwright_context:
            return False
        return self.playwright_context.close(target)

    def get_page(self) -> str:
        """
        获取当前控制页面句柄信息：
        - WebDriver 返回当前页面 URL
        """
        self.task_queue.put((self._get_page, (), {}))
        return self.result_queue.get()

    def _get_page(self) -> str:
        if not self.playwright_context:
            return ""
        return self.playwright_context.get_page()

    def get_view_hierarchy(self) -> list:
        """
        获取当前 Web 端所有 tab 的目标集合（优先 URL）。
        """
        self.task_queue.put((self._get_view_hierarchy, (), {}))
        return self.result_queue.get()

    def _get_view_hierarchy(self) -> list:
        if not self.playwright_context:
            return []
        return self.playwright_context.get_view_hierarchy()

    def switch_view(self, target: str, ext_params: Optional[Dict[str, Any]] = None) -> bool:
        """
        切换 Web 端 TAB（通过匹配 target 作为 URL 精确/包含匹配）。
        """
        self.task_queue.put((self._switch_view, (target, ext_params), {}))
        return self.result_queue.get()

    def _switch_view(self, target: str, ext_params: Optional[Dict[str, Any]] = None) -> bool:
        # ext_params 目前仅预留：如未来需要按 tabIndex / title 等扩展，可在此接入
        _ = ext_params
        if not self.playwright_context:
            return False
        return self.playwright_context.switch_tab(target)

    def click(self, selector, times, timeout, click_event):
        self.task_queue.put((self._click, (selector, times, timeout, click_event), {}))
        return self.result_queue.get()

    def _click(self, selector, times, timeout, click_event):
        for _ in range(0, times):
            if isinstance(selector, tuple):
                obj = selector
                self.playwright_context.mouse_click(x=obj[0], y=obj[1])
            elif isinstance(selector, BySelector):
                objects = find_selector(selector, timeout)
                selector = None
                if isinstance(objects, list):
                    selector = objects[0]
                elif isinstance(objects, Locator):
                    selector = objects
                else:
                    return False
                self.playwright_context.selector_click(selector, click_event)
            else:
                return False
        return True

    def click_location(self, x, y, times, click_event):
        self.task_queue.put((self._click_location, (x, y, times, click_event), {}))
        return self.result_queue.get()

    def _click_location(self, x, y, times, click_event):
        for _ in range(0, times):
            self.playwright_context.mouse_click(x=x, y=y, click_event=click_event)
        return True

    def touch(self, selector, times, timeout):
        self.task_queue.put((self._touch, (selector, times, timeout), {}))
        return self.result_queue.get()

    def _touch(self, selector, times, timeout):
        for _ in range(0, times):
            if isinstance(selector, tuple):
                obj = selector
                self.playwright_context.mouse_click(x=obj[0], y=obj[1])
            elif isinstance(selector, BySelector):
                objects = find_selector(selector, timeout)
                if isinstance(objects, list):
                    objects[0].click(force=True)
                elif isinstance(objects, Locator):
                    objects.click(force=True)
                else:
                    return False
            else:
                return False
        return True

    def touch_location(self, x, y, times):
        self.task_queue.put((self._touch_location, (x, y, times), {}))
        return self.result_queue.get()

    def _touch_location(self, x, y, times):
        for _ in range(0, times):
            self.playwright_context.mouse_click(x=x, y=y)
        return True

    def swipe_location(self, start_x, start_y, end_x, end_y, steps):
        self.task_queue.put((self._swipe_location, (start_x, start_y, end_x, end_y, steps), {}))
        return self.result_queue.get()

    def _swipe_location(self, start_x, start_y, end_x, end_y, steps):
        self.playwright_context.swipe_location(start_x, start_y, end_x, end_y, steps)
        return True

    def swipe_array(self, arrayPoints, steps):
        self.task_queue.put((self._swipe_array, (arrayPoints, steps), {}))
        return self.result_queue.get()

    def _swipe_array(self, arrayPoints, steps):
        self.playwright_context.swipe_local_array(arrayPoints, steps)
        return True

    def drag_location(self, start_x, start_y, end_x, end_y, steps):
        self.task_queue.put((self._drag_location, (start_x, start_y, end_x, end_y, steps), {}))
        return self.result_queue.get()

    def _drag_location(self, start_x, start_y, end_x, end_y, steps):
        self.playwright_context.drag_location(start_x, start_y, end_x, end_y, steps)
        return True

    def drag_array(self, arrayPoints, steps):
        self.task_queue.put((self._drag_array, (arrayPoints, steps), {}))
        return self.result_queue.get()

    def _drag_array(self, arrayPoints, steps):
        self.playwright_context.drag_array(arrayPoints, steps)
        return True

    def text(self, selector, text, timeout):
        self.task_queue.put((self._text, (selector, text, timeout), {}))
        return self.result_queue.get()

    def _text(self, selector, text, timeout):
        if isinstance(selector, tuple):
            obj = selector
            self.playwright_context.mouse_click(x=obj[0], y=obj[1])
            self.playwright_context.keyboard_input(text)
        elif isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
                obj.click(force=True)
            elif isinstance(objects, Locator):
                obj = objects
                obj.click(force=True)
            else:
                return False
            obj.fill(text)
        else:
            return False
        return True

    def get_text(self, selector, timeout):
        self.task_queue.put((self._get_text, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_text(self, selector, timeout):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return False
            return obj.text_content()
        else:
            return False

    def get_property(self, selector, property, timeout):
        self.task_queue.put((self._get_property, (selector, property, timeout), {}))
        return self.result_queue.get()

    def _get_bounds(self, selector, timeout):
        if isinstance(selector, Locator):
            bounds = selector.bounding_box()
            if isinstance(bounds, dict):
                if not bounds:
                    raise ValueError(f"未找到元素：{selector}")

                    # 获取页面的滚动偏移量
                scroll_offsets = self.playwright_context.get_scroll_offsets()
                # 计算全局坐标
                global_x = bounds['x'] + scroll_offsets['scrollX']
                global_y = bounds['y'] + scroll_offsets['scrollY']
                x = int(global_x)
                y = int(global_y)
                width = int(bounds['width'])
                height = int(bounds['height'])
                return {'left': int(global_x), 'top': int(global_y), 'right': x + width, 'bottom': y + height}
            return None
        return None

    def _get_property(self, selector, property, timeout):
        obj = None
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return False
            if property in self.property_map.keys():
                # 使用 eval 的命名空间参数，避免 PyArmor 加密后变量名混淆
                return eval(
                    f'{self.property_map.get(property)}(obj,timeout)',
                    {'self': self},
                    {'obj': obj, 'timeout': timeout}
                )
            else:
                return obj.get_attribute(property)
        else:
            return False

    def exists(self, selector, timeout):
        self.task_queue.put((self._exists, (selector, timeout), {}))
        return self.result_queue.get()

    def _exists(self, selector, timeout):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return False
            if obj is not None:
                return True
            return False
        else:
            return False

    def wait(self, selector, timeout):
        self.task_queue.put((self._wait, (selector, timeout), {}))
        return self.result_queue.get()

    def _wait(self, selector, timeout):
        # 实现等待逻辑
        pass

    def get_parents(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_parents, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_parents(self, selector: BySelector, timeout: float):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return None
            if obj is not None:
                result_selector = BySelector()
                result_selector.mUiObject = obj.locator('xpath=..')
                result_selector.mXpath = self.playwright_context.get_element_xpath(result_selector.mUiObject)
                return result_selector
            return None
        else:
            return None

    def get_child(self, selector: BySelector, index: int, timeout: float):
        self.task_queue.put((self._get_child, (selector, index, timeout), {}))
        return self.result_queue.get()

    def _get_child(self, selector: BySelector, index: int, timeout: float):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return None
            if obj is not None:
                result_selector = BySelector()
                result_selector.mUiObject = obj.locator(f'xpath=./*[{index}]')
                result_selector.mXpath = self.playwright_context.get_element_xpath(result_selector.mUiObject)
                return result_selector
            return None
        else:
            return None

    def get_children_count(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_children_count, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_children_count(self, selector: BySelector, timeout: float):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return None
            if obj is not None:
                return obj.locator('*').count()
        else:
            return None

    def get_selector_count(self, selector: BySelector, timeout: float):
        self.task_queue.put((self._get_selector_count, (selector, timeout), {}))
        return self.result_queue.get()

    def _get_selector_count(self, selector: BySelector, timeout: float):
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects
            elif isinstance(objects, Locator):
                obj = [objects]
            else:
                return 0
            if obj is not None:
                return len(obj)
        else:
            return None

    def home(self):
        self.task_queue.put((self._home, (), {}))
        return self.result_queue.get()

    def _home(self):
        try:
            self.playwright_context.send_keyboard('Home')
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
            self.playwright_context.page_type(key_text)
            return True
        except Exception as e:
            logger.info(f"模拟主页键失败: {e}")
            return False

    def back(self):
        self.task_queue.put((self._back, (), {}))
        return self.result_queue.get()

    def _back(self):
        try:
            self.playwright_context.send_keyboard('Backspace')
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
            self.playwright_context.send_keyboard('Shift+Tab')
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
            self.playwright_context.goto(url)
            logger.info(f"已打开 URL: {url}")
            return True
        except Exception as e:
            logger.info(f"打开 URL 失败: {e}")
            return False

    def new_tab(self, url: str) -> bool:
        """
        新建标签页并打开 url（与 open_url 在当前 tab 导航不同）。
        """
        self.task_queue.put((self._new_tab, (url,), {}))
        return self.result_queue.get()

    def _new_tab(self, url: str) -> bool:
        try:
            return bool(self.playwright_context.new_tab(url))
        except Exception as e:
            logger.info(f"new_tab 失败: {e}")
            return False

    def snapshot(self, path):
        self.task_queue.put((self._snapshot, (path,), {}))
        return self.result_queue.get()

    def _snapshot(self, path):
        try:
            if TextUtils.isEmpty(path):
                temp_dir = tempfile.gettempdir()  # 获取系统临时文件夹路径
                temp_file = tempfile.NamedTemporaryFile(
                    mode="wb", suffix=".png", delete=False, dir=temp_dir
                )
                path = temp_file.name
                temp_file.close()  # 关闭文件句柄，避免占用

                # 确保路径是字符串类型
            path = str(path)
            # 截图并保存
            self.playwright_context.screenshot(path=path, full_page=True)
            logger.info(f"快照已保存到: {path}")
            return path
        except Exception as e:
            logger.info(f"截取快照失败: {e}")
            return False

    def save_element_screenshot(self, selector, save_path, timeout=FIND_TIMEOUT):
        """
        保存控件截图到指定路径
        
        :param selector: BySelector 对象
        :param save_path: 保存路径
        :param timeout: 超时时间，默认 FIND_TIMEOUT
        :return: 是否成功
        """
        self.task_queue.put((self._save_element_screenshot, (selector, save_path, timeout), {}))
        return self.result_queue.get()

    def _save_element_screenshot(self, selector, save_path, timeout):
        """
        保存控件截图到指定路径的实际实现
        优先尝试下载原图（如果是图片元素），否则使用截图方式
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
            elif isinstance(objects, Locator):
                obj = objects
            else:
                logger.error(f"不支持的元素类型: {type(objects)}")
                return False

            # 调用 playwright_context 的方法保存截图
            return self.playwright_context.save_element_screenshot(obj, str(save_path))

        except Exception as e:
            logger.error(f"保存元素截图失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def upload_files(self, selector, file_paths, timeout=FIND_TIMEOUT):
        """
        上传文件到指定的文件输入控件
        
        支持单文件和多文件上传，自动兼容处理。
        
        :param selector: BySelector 对象，定位文件输入控件
        :param file_paths: 文件路径列表或单个文件路径字符串
        :param timeout: 超时时间，默认 FIND_TIMEOUT
        :return: 是否成功
        """
        self.task_queue.put((self._upload_files, (selector, file_paths, timeout), {}))
        return self.result_queue.get()

    def _upload_files(self, selector, file_paths, timeout):
        """
        上传文件到指定的文件输入控件的实际实现
        """
        try:
            if not isinstance(selector, BySelector):
                logger.error("selector 必须是 BySelector 类型")
                return False

            # 查找元素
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
            elif isinstance(objects, Locator):
                obj = objects
            else:
                logger.error(f"不支持的元素类型: {type(objects)}")
                return False

            # 调用 playwright_context 的方法上传文件
            return self.playwright_context.upload_files(obj, file_paths, timeout=int(timeout * 1000))

        except Exception as e:
            logger.error(f"上传文件失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def start_app(self, packageName, paramters=None):
        self.task_queue.put((self._start_app, (packageName, paramters), {}))
        return self.result_queue.get()

    def _start_app(self, packageName, paramters=None):
        # 实现启动应用的逻辑
        pass

    def hover(self, selector, timeout=None):
        self.task_queue.put((self._hover, (selector, timeout,), {}))
        return self.result_queue.get()

    def _hover(self, selector, timeout):
        # 实现启动应用的逻辑
        if isinstance(selector, BySelector):
            objects = find_selector(selector, timeout)
            if isinstance(objects, list):
                obj = objects[0]
            elif isinstance(objects, Locator):
                obj = objects
            else:
                return False
            obj.hover()
            return True
        else:
            return False

    def hover_location(self, x, y):
        self.task_queue.put((self._hover_location, (x, y,), {}))
        return self.result_queue.get()

    def _hover_location(self, x, y):
        """
        将鼠标移动到指定位置 (x, y)。
        如果坐标在显示范围内，则移动鼠标并返回 True，否则返回 False。
        """
        display_width = self.playwright_context.get_display_width()
        display_height = self.playwright_context.get_display_height()

        # 检查坐标是否在显示范围内
        if 0 <= x < display_width and 0 <= y < display_height:
            self.playwright_context.mouse_move(x, y)
            return True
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
        dom_tree = self.playwright_context.dump()
        return self.save_dom_tree(dom_tree, path)

    def dump_tree(self):
        self.task_queue.put((self._dump_tree, (), {}))
        return self.result_queue.get()

    def _dump_tree(self):
        dom_tree = self.playwright_context.dump()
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
                        - return code: 子进程的退出码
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

    def get_cookies(self):
        self.task_queue.put((self._get_cookies, (), {}))
        return self.result_queue.get()

    def _get_cookies(self):
        cookies = self.playwright_context.get_cookies()
        return cookies

    def get_display_width(self) -> int:
        self.task_queue.put((self._get_display_width, (), {}))
        return self.result_queue.get()

    def _get_display_width(self) -> int:
        screen_size = self.playwright_context.get_display_width()
        return screen_size

    def get_display_height(self) -> int:
        self.task_queue.put((self._get_display_height, (), {}))
        return self.result_queue.get()

    def _get_display_height(self) -> int:
        screen_size = self.playwright_context.get_display_height()
        return screen_size

    def find_selector_by_ocr(self, text):
        self.task_queue.put((self._find_selector_by_ocr, (text,), {}))
        return self.result_queue.get()

    def _find_selector_by_ocr(self, text):
        """
        通过OCR查找选择器，增强鲁棒性版本
        防止进程崩溃的多层保护机制
        """
        temp_file_path = None
        snapshot_path = None

        try:
            # 参数验证和规范化
            if not text:
                text = ""
            if not isinstance(text, str):
                logger.warning(f"Invalid text type: {type(text)}, converting to string")
                text = str(text)

            # 导入模块（延迟导入，避免循环依赖）
            try:
                from auto_engine_client.execute.execute_script_mode import OcrSelectorModel
            except ImportError as e:
                logger.error(f"Failed to import OcrSelectorModel: {e}")
                return None

            # 编译正则表达式（添加异常处理）
            try:
                pattern = re.compile(f".*{re.escape(text)}.*")
            except re.error as e:
                logger.error(f"Failed to compile regex pattern: {e}, text: {text[:50]}")
                return None
            except Exception as e:
                logger.error(f"Unexpected error during regex compilation: {e}")
                return None

            # 生成临时文件路径
            try:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
                    temp_file_path = temp_file.name
            except (OSError, IOError) as e:
                logger.error(f"Failed to create temporary file: {e}")
                return None
            except Exception as e:
                logger.error(f"Unexpected error creating temp file: {e}")
                return None

            # 生成快照（添加异常处理）
            try:
                snapshot_path = self._snapshot(temp_file_path)
                if not snapshot_path or snapshot_path is False:
                    logger.warning("Snapshot generation failed or returned invalid path")
                    return None
            except Exception as e:
                logger.error(f"Exception during snapshot generation: {e}")
                return None

            # 验证快照文件是否存在且可读
            try:
                if not os.path.exists(snapshot_path):
                    logger.error(f"Snapshot file does not exist: {snapshot_path}")
                    return None
                # 检查文件大小，避免处理过大的文件（可能导致内存溢出）
                file_size = os.path.getsize(snapshot_path)
                MAX_IMAGE_SIZE = 100 * 1024 * 1024  # 100MB限制
                if file_size > MAX_IMAGE_SIZE:
                    logger.warning(f"Snapshot file too large: {file_size} bytes, skipping OCR")
                    return None
            except (OSError, IOError) as e:
                logger.error(f"Failed to validate snapshot file: {e}")
                return None
            except Exception as e:
                logger.error(f"Unexpected error validating snapshot: {e}")
                return None

            # OCR处理（最可能崩溃的地方，添加多层保护）
            # 根据文件大小动态调整OCR参数，防止内存溢出
            final_results = None
            try:
                # 动态计算OCR参数，降低内存使用
                # 使用更保守的参数，防止OOM Killer
                # 根据实际测试，3MB文件使用max_workers=10会导致进程被Killed
                if file_size > 10 * 1024 * 1024:  # > 10MB
                    chunk_height = 512
                    max_workers = 1  # 大文件使用单线程，避免内存峰值
                    logger.info(
                        f"Large image detected ({file_size} bytes), using minimal OCR params: chunk_height=512, max_workers=1")
                elif file_size > 5 * 1024 * 1024:  # > 5MB
                    chunk_height = 512
                    max_workers = 2  # 中等文件使用2线程
                    logger.info(
                        f"Medium image detected ({file_size} bytes), using conservative OCR params: chunk_height=512, max_workers=2")
                elif file_size > 2 * 1024 * 1024:  # > 2MB (包括3MB的情况)
                    chunk_height = 768
                    max_workers = 2  # 2-5MB使用2线程，避免OOM
                    logger.info(
                        f"Normal image detected ({file_size} bytes), using safe OCR params: chunk_height=768, max_workers=2")
                else:  # <= 2MB
                    chunk_height = 1024
                    max_workers = 3  # 小文件可以使用3线程
                    logger.info(
                        f"Small image detected ({file_size} bytes), using moderate OCR params: chunk_height=1024, max_workers=3")

                # 使用try-except包裹OCR调用，防止底层C扩展崩溃
                logger.info(f"Starting OCR processing with file size: {file_size} bytes")

                # 使用线程+超时机制包装OCR调用，防止无限阻塞
                def _ocr_with_timeout():
                    return process_long_image_with_rapidocr(
                        snapshot_path,
                        chunk_height=chunk_height,
                        overlap=50,
                        max_workers=max_workers
                    )

                # 计算超时时间（根据文件大小和参数，动态调整）
                # 大文件或低并发需要更长时间
                base_timeout = max(30, file_size // (1024 * 1024) * 10)  # 每MB 10秒，最少30秒
                # 低并发时增加超时时间
                if max_workers <= 2:
                    base_timeout = int(base_timeout * 1.5)  # 低并发时增加50%时间
                timeout_seconds = min(120, base_timeout)  # 最多120秒
                logger.info(
                    f"OCR timeout set to {timeout_seconds} seconds (file_size={file_size}, max_workers={max_workers})")

                # 使用线程执行OCR，添加超时保护
                ocr_result = None
                ocr_exception = None

                def _run_ocr():
                    nonlocal ocr_result, ocr_exception
                    try:
                        ocr_result = _ocr_with_timeout()
                    except Exception as e:
                        ocr_exception = e

                ocr_thread = threading.Thread(target=_run_ocr, daemon=True)
                ocr_thread.start()
                ocr_thread.join(timeout=timeout_seconds)

                if ocr_thread.is_alive():
                    # 超时了，但无法强制终止线程（Python限制）
                    # 重要：不要立即重试，因为原线程还在运行，会导致两个OCR进程同时运行，内存翻倍
                    logger.error(
                        f"OCR processing timeout after {timeout_seconds} seconds, file size: {file_size} bytes")
                    logger.warning("⚠️  原OCR线程仍在运行，无法终止。为避免OOM，跳过重试。")
                    logger.warning("💡 建议：使用更小的 chunk_height 或 max_workers 参数，或增加超时时间")
                    return None
                elif ocr_exception:
                    # OCR执行过程中抛出异常
                    raise ocr_exception
                else:
                    # OCR正常完成
                    final_results = ocr_result
                    logger.info(f"OCR processing completed, found {len(final_results) if final_results else 0} results")

            except MemoryError as e:
                logger.error(f"Memory error during OCR processing: {e}")
                # 尝试使用更保守的参数重试一次
                try:
                    logger.warning("Retrying OCR with minimal resources (chunk_height=256, max_workers=1)")
                    final_results = process_long_image_with_rapidocr(
                        snapshot_path,
                        chunk_height=256,
                        overlap=25,
                        max_workers=1
                    )
                    logger.info(f"Retry successful, found {len(final_results) if final_results else 0} results")
                except Exception as retry_e:
                    logger.error(f"Retry also failed: {retry_e}")
                    return None
            except SystemError as e:
                logger.error(f"System error during OCR processing (possible C extension crash): {e}")
                return None
            except OSError as e:
                logger.error(f"OS error during OCR processing: {e}")
                return None
            except ValueError as e:
                logger.error(f"Value error during OCR processing: {e}")
                return None
            except Exception as e:
                # 捕获所有其他异常，防止进程崩溃
                logger.error(f"Unexpected error during OCR processing: {e}, type: {type(e).__name__}")
                import traceback
                logger.debug(f"OCR error traceback: {traceback.format_exc()}")
                return None

            # 验证OCR结果
            if final_results is None:
                logger.warning("OCR processing returned None")
                return None

            if not isinstance(final_results, (list, tuple)):
                logger.warning(f"OCR processing returned invalid type: {type(final_results)}")
                return None

            # 处理OCR结果（添加数据验证）
            ret = []
            try:
                for idx, result in enumerate(final_results):
                    try:
                        # 验证result格式
                        if not isinstance(result, dict):
                            logger.warning(f"Invalid result format at index {idx}: {type(result)}")
                            continue

                        ocr_text = result.get("text", '')
                        rect = result.get("rect")

                        # 验证rect格式
                        if rect is None:
                            logger.warning(f"Missing rect in result at index {idx}")
                            continue

                        if not isinstance(rect, (tuple, list)) or len(rect) != 4:
                            logger.warning(f"Invalid rect format at index {idx}: {rect}")
                            continue

                        # 解包rect并验证数值
                        try:
                            x, y, w, h = rect
                            # 验证数值类型和有效性
                            if not all(isinstance(v, (int, float)) for v in [x, y, w, h]):
                                logger.warning(f"Invalid rect values at index {idx}: {rect}")
                                continue
                            if w < 0 or h < 0:
                                logger.warning(f"Negative rect dimensions at index {idx}: {rect}")
                                continue
                        except (ValueError, TypeError) as e:
                            logger.warning(f"Failed to unpack rect at index {idx}: {e}, rect: {rect}")
                            continue

                        # 正则匹配
                        try:
                            if pattern.match(ocr_text):
                                logger.info(f"find ocr match text: {ocr_text}")
                                # 创建OcrSelectorModel（添加异常处理）
                                try:
                                    ocr_model = OcrSelectorModel(ocr_text, (x, y, x + w, y + h))
                                    ret.append(ocr_model.__dict__)
                                except Exception as e:
                                    logger.warning(f"Failed to create OcrSelectorModel: {e}")
                                    continue
                        except Exception as e:
                            logger.warning(f"Error during pattern matching: {e}")
                            continue

                    except Exception as e:
                        # 单个结果处理失败不应该影响其他结果
                        logger.warning(f"Error processing result at index {idx}: {e}")
                        continue

                return ret

            except Exception as e:
                logger.error(f"Unexpected error processing OCR results: {e}")
                return None

        except KeyboardInterrupt:
            # 允许用户中断
            logger.warning("OCR processing interrupted by user")
            return None
        except SystemExit:
            # 允许系统退出
            raise
        except BaseException as e:
            # 捕获所有其他异常，包括系统级异常
            logger.error(f"Critical error in _find_selector_by_ocr: {e}, type: {type(e).__name__}")
            import traceback
            logger.error(f"Critical error traceback: {traceback.format_exc()}")
            return None
        finally:
            # 确保临时文件被清理（防止磁盘空间泄漏）
            try:
                if temp_file_path and os.path.exists(temp_file_path):
                    try:
                        os.unlink(temp_file_path)
                    except (OSError, IOError) as e:
                        logger.warning(f"Failed to delete temp file {temp_file_path}: {e}")
            except Exception as e:
                logger.warning(f"Error in cleanup of temp_file_path: {e}")

            try:
                if snapshot_path and snapshot_path != temp_file_path and os.path.exists(snapshot_path):
                    try:
                        os.unlink(snapshot_path)
                    except (OSError, IOError) as e:
                        logger.warning(f"Failed to delete snapshot file {snapshot_path}: {e}")
            except Exception as e:
                logger.warning(f"Error in cleanup of snapshot_path: {e}")


engine_webdriver = EngineWebdriverClient()

# 示例用法
if __name__ == "__main__":
    # engine_webdriver.init_webdriver()
    # time.sleep(2)  # 等待初始化完成
    # engine_webdriver.open_url('https://excalidraw.com/')
    #
    # ocr_result = engine_webdriver.find_selector_by_ocr("")
    # print(ocr_result)

    image_path = "/var/folders/r4/fdmp9kc97pnc_syw4cds9wsr0000gp/T/tmpz6_57108.png"
    #
    print(time.time())
    ocr_result = process_long_image_with_rapidocr(image_path=image_path)
    print(time.time())

    print(ocr_result)
    ret = []
    from auto_engine_client.execute.execute_script_mode import OcrSelectorModel

    pattern = re.compile(f".*{re.escape('')}.*")
    for result in ocr_result:
        ocr_text = result.get("text", '')
        rect = result.get("rect")
        if pattern.match(ocr_text):
            logger.info(f"find ocr match text: {ocr_text}")
            x, y, w, h = rect
            ret.append(OcrSelectorModel(ocr_text, (x, y, x + w, y + h)).__dict__)

    print(time.time())


    def draw_ocr_boxes(image_path, ocr_results):
        from PIL import Image, ImageDraw, ImageFont

        # 打开图像
        image = Image.open(image_path)
        draw = ImageDraw.Draw(image)

        # 设置字体
        font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 20)  # 使用 macOS 系统自带的 Arial 字体
        text_color = (255, 0, 0)  # 红色
        box_color = (255, 0, 0)  # 红色
        box_thickness = 2  # 框的厚度

        # 绘制每个 OCR 结果
        for result in ocr_results:
            ocr_text = result.get("text")
            x, y, w, h = result.get("rect")
            rect = (x, y, x + w, y + h)
            # 绘制矩形框
            draw.rectangle(rect, outline=box_color, width=box_thickness)

            # 计算文字的位置
            # text_width, text_height = draw.textsize(ocr_text, font=font)
            x1, y1, x2, y2 = rect
            text_x = x1
            text_y = y2 + 5  # 在矩形框下方绘制文字

            # 绘制文字
            draw.text((text_x, text_y), ocr_text, fill=text_color, font=font)
        image.save("temp.png")
        return image


    draw_ocr_boxes(image_path, ocr_result)

    # engine_webdriver.touch(By.xpath("//input[@aria-label='自由书写']"), times=1.0, timeout=1.0)
    #
    # point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
    # steps = 20  # 总步数
    # engine_webdriver.drag_array(point_array, steps)
    # engine_webdriver.stop_webdriver()
    #
    # engine_webdriver.init_webdriver()
    # engine_webdriver.open_url('https://excalidraw.com/')
    #
    # engine_webdriver.touch(By.xpath("//input[@aria-label='自由书写']"), times=1.0, timeout=1.0)
    #
    # point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
    # steps = 20  # 总步数
    # engine_webdriver.drag_array(point_array, steps)
    # engine_webdriver.stop_webdriver()
