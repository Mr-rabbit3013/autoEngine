# -*- coding:utf-8 -*-
# Time:1/20/25 PM5:24
# Author:秋田
# FileName:playwright_impl.py
# SoftWare:PyCharm
import json
import math
import os
import os.path
import platform
import difflib
import random
import re
import subprocess
import time
import urllib.request
from typing import Optional, Dict, Any

from playwright.sync_api import Browser, sync_playwright, Locator, Page
from typing_extensions import Pattern, Literal

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.drivers.webdriver_impl.playwrght_request import send_request
from auto_engine_client.error.parameter_error import ParameterError
from auto_engine_client.error.playwright_error import PlayWrightError
from auto_engine_client.error.target_not_found_error import TargetNotFoundError
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.runtime.limited_size_dict import LimitedSizeDict

"""定义鼠标事件类型的枚举类"""
CLICK = "left_click"  # 左键单击
RIGHT_CLICK = "right_click"  # 右键单击
MIDDLE_CLICK = "middle_click"  # 中键单击
DOUBLE_CLICK = "double_click"  # 左键双击


def _is_linux_arm() -> bool:
    """判断是否为 Linux + ARM 架构（如 aarch64/arm64），此类环境默认使用 Firefox。"""
    if platform.system() != "Linux":
        return False
    machine = platform.machine().lower()
    return any(machine.startswith(x) for x in ("aarch64", "armv7", "armv8", "arm64")) or "arm" in machine


def handle_new_page(page):
    logger.info('open new browser page')
    # page 事件触发时，对齐 context/page_index，避免 refresh_page 仍然落在旧页面或旧 context 上。
    try:
        entries = playwright_context._list_pages_with_context()
        for idx, (ctx, p) in enumerate(entries):
            if id(p) == id(page):
                playwright_context.context = ctx
                playwright_context.page_index = idx
                break
    except Exception:
        pass

    playwright_context.refresh_page()
    page.on('close', playwright_context.on_browser_save_cookies)

    def handle_popup(popup):
        print(f"New page opened: {popup.url}")
        playwright_context.on_browser_save_cookies()

    page.on("popup", handle_popup)


class PlayWrightContext(object):
    page: Page = None
    browser: Browser = None
    context = None
    playwright = None
    limited_selector_dict = LimitedSizeDict(maxlen=10000)

    def _list_pages_with_context(self):
        """
        收集当前可见的所有 page（优先来自 CDP browser 的全部 contexts）。
        返回 [(ctx, page), ...]，顺序尽量与浏览器的创建顺序一致。
        """
        entries = []
        seen_page_ids = set()
        try:
            cdp_contexts = list(getattr(self._cdp_browser, "contexts", []) or [])
        except Exception:
            cdp_contexts = []

        contexts = cdp_contexts
        if not contexts and self.context is not None:
            contexts = [self.context]

        for ctx in contexts:
            try:
                pages = list(getattr(ctx, "pages", []) or [])
            except Exception:
                pages = []
            for p in pages:
                pid = id(p)
                if pid in seen_page_ids:
                    continue
                seen_page_ids.add(pid)
                entries.append((ctx, p))
        return entries

    def _get_current_page(self):
        page_entries = self._list_pages_with_context()
        if len(page_entries) == 0:
            return None

        # 若已通过 switch_tab / new_tab 显式设置 page_index，则优先使用该 tab。
        # 否则 _get_current_page 会始终落到「最后一个 tab」，导致 switch_view 后 get_page 仍显示最后打开的 URL。
        if 0 <= self.page_index < len(page_entries):
            try:
                cur_ctx, cur_page = page_entries[self.page_index]
                cur_page.evaluate("() => document.readyState")
                self.context = cur_ctx
                return cur_page
            except Exception:
                pass

        # 控制页策略：默认始终跟随最后一个打开的页面（最新 tab）。
        # 这样外联新开页后，不会继续停留在旧 tab，保证后续操作作用在最新页面上。
        latest_idx = len(page_entries) - 1
        latest_ctx, latest_page = page_entries[latest_idx]
        try:
            latest_page.evaluate("() => document.readyState")
            self.context = latest_ctx
            self.page_index = latest_idx
            return latest_page
        except Exception:
            # 最新页若尚未就绪，再退回到当前索引页（若可用）
            if 0 <= self.page_index < len(page_entries):
                try:
                    current_ctx, current_page = page_entries[self.page_index]
                    current_page.evaluate("() => document.readyState")
                    self.context = current_ctx
                    return current_page
                except Exception:
                    pass

            # 最后兜底：从后往前找一个可执行脚本的页面
            for i in range(len(page_entries) - 1, -1, -1):
                try:
                    ctx_i, page_i = page_entries[i]
                    page_i.evaluate("() => document.readyState")
                    self.context = ctx_i
                    self.page_index = i
                    return page_i
                except Exception:
                    continue

            # 如果全部不可用，仍返回最后一个 page，交由上层重试逻辑处理。
            self.context = latest_ctx
            self.page_index = latest_idx
            return latest_page

    def __init__(self):
        self.is_start = False
        self.page_index = -1
        self._cdp_browser = None
        self._managed_chrome_proc = None
        # 统一使用用户主目录下的持久化配置目录，并确保目录存在
        home_dir = os.path.expanduser("~")
        self.user_dir = os.path.join(home_dir, ".AutoEngineChrome")
        os.makedirs(self.user_dir, exist_ok=True)
        # 明确区分 cookies 文件路径，避免把目录当成文件写入
        self._cookies_file = os.path.join(self.user_dir, "cookies.json")

    def refresh_page(self):
        # page_index 可能因标签页关闭/重建而越界，refresh_page 需要同样走兜底逻辑
        self.page = self._get_current_page()

    # 监听浏览器关闭事件
    def on_browser_save_cookies(self):
        print("浏览器已关闭，正在保存 cookies...")
        try:
            if not self.context:
                return
            cookies = self.context.cookies()
            with open(self._cookies_file, "w") as f:
                json.dump(cookies, f)
            print(f"Cookies 已保存到 {self._cookies_file}")
        except Exception as e:
            print(f"保存 cookies 时出错：{e}")

    def start(self):
        if not self.is_start:
            self.playwright = sync_playwright().start()
            self.is_start = True

        # if os.path.exists(user_data_dir):
        #     with open(user_data_dir, "r") as f:
        #         cookies = json.load(f)
        #         self.context.add_cookies(cookies)

        # self.browser.on("page", handle_new_page)
        # 绑定关闭事件
        # self.browser.on("disconnected", self.on_browser_save_cookies)

    def stop(self):
        # 获取并保存 cookies
        self.on_browser_save_cookies()
        # 幂等关闭：context/browser 可能已为 None 或已提前关闭
        try:
            if self.context:
                self.context.close()
        except Exception:
            pass
        try:
            if self.browser:
                self.browser.close()
        except Exception:
            pass
        try:
            if self._cdp_browser:
                self._cdp_browser.close()
        except Exception:
            pass
        # 仅回收由当前进程拉起的 Chrome，避免误杀用户自己打开的浏览器
        try:
            if self._managed_chrome_proc and self._managed_chrome_proc.poll() is None:
                self._managed_chrome_proc.terminate()
        except Exception:
            pass
        self.context = None
        self.browser = None
        self._cdp_browser = None
        self._managed_chrome_proc = None

    def close(self, target: str = "") -> bool:
        """
        关闭浏览器/标签页：
        - target 为空（或仅空白字符）：关闭整个浏览器（等价 stop）
        - target 为 URL：仅关闭 URL 与 target 完全一致的 tab
        """
        try:
            target = (target or "").strip()
            if not target:
                self.stop()
                return True

            if not self.context:
                return False

            pages = list(getattr(self.context, "pages", []) or [])
            closed_any = False
            for p in pages:
                try:
                    p_url = getattr(p, "url", "") or ""
                    if p_url == target:
                        p.close()
                        closed_any = True
                except Exception:
                    continue
            return closed_any
        except Exception as e:
            logger.error("close failed: %s", e)
            return False

    def get_page(self) -> str:
        """
        获取当前控制页面的信息（WebDriver）：
        - 返回当前 TAB 的 URL（若不可用返回空字符串）
        """
        try:
            if self.context is None or self._get_current_page() is None:
                return ""
            p = self._get_current_page()
            return (getattr(p, "url", "") or "").strip()
        except Exception:
            return ""

    def get_view_hierarchy(self) -> list:
        """
        获取当前 Web 端“页面层级”集合（用于 front-end 选择切换目标）。

        返回值约定：优先返回每个 tab 的 URL；若 URL 为空则回退到 title。
        """
        try:
            page_entries = self._list_pages_with_context()
            if not page_entries:
                return []

            result: list = []
            seen: set[str] = set()
            for _, p in page_entries:
                try:
                    url = (getattr(p, "url", "") or "").strip()
                    if url and url not in seen:
                        result.append(url)
                        seen.add(url)
                        continue
                    # url 为空则尝试 title
                    title = ""
                    try:
                        title = (p.title() or "").strip()
                    except Exception:
                        title = (p.evaluate("() => document.title || ''") or "").strip()
                    if title and title not in seen:
                        result.append(title)
                        seen.add(title)
                except Exception:
                    continue
            return result
        except Exception:
            return []

    def switch_tab(self, target: str) -> bool:
        """
        切换到指定 TAB。

        - target 优先匹配 URL（先精确，其次包含）
        - 若没有可用的 URL 匹配，再用 page.title 做相似度线性匹配（包含/相似度）
        - 若 target 是数字字符串，则按 tab 序号（0-based）切换
        """
        try:
            if self.context is None:
                return False

            target = (target or "").strip()
            if not target:
                return False

            page_entries = self._list_pages_with_context()
            if not page_entries:
                return False

            # 数字字符串：按索引切换
            if target.isdigit():
                idx = int(target)
                if 0 <= idx < len(page_entries):
                    ctx, p = page_entries[idx]
                    self.context = ctx
                    self.page_index = idx
                    self.page = p
                    p.evaluate("() => document.readyState")
                    try:
                        p.bring_to_front()
                    except Exception:
                        pass
                    return True
                return False

            target_norm = target.strip()
            target_lower = target_norm.lower()

            def _score_url(p_url: str) -> float:
                if not p_url:
                    return 0.0
                p_url = p_url.strip()
                p_url_lower = p_url.lower()
                if p_url_lower == target_lower:
                    return 1000.0
                if target_lower and target_lower in p_url_lower:
                    # URL 包含匹配：给一个较高分但低于精确匹配
                    return 700.0
                return 0.0

            # 1) 优先：URL 匹配
            best_url = None  # (score, idx, ctx, page)
            for idx, (ctx, p) in enumerate(page_entries):
                try:
                    p_url = (getattr(p, "url", "") or "").strip()
                    score = _score_url(p_url)
                    if score > 0 and (best_url is None or score > best_url[0]):
                        best_url = (score, idx, ctx, p)
                except Exception:
                    continue

            if best_url is not None:
                _, idx, ctx, p = best_url
                self.context = ctx
                self.page_index = idx
                self.page = p
                p.evaluate("() => document.readyState")
                try:
                    p.bring_to_front()
                except Exception:
                    pass
                return True

            # 2) 次优：title 相似度（线性扫描取最精确）
            def _score_title(p_title: str) -> float:
                if not p_title:
                    return 0.0
                t = str(p_title).strip()
                t_lower = t.lower()
                if t_lower == target_lower:
                    return 600.0
                if target_lower and target_lower in t_lower:
                    return 480.0
                # 相似度：SequenceMatcher 的比率（0~1）
                ratio = difflib.SequenceMatcher(None, target_lower, t_lower).ratio()
                return float(ratio) * 320.0  # 最多 ~320 分

            best_title = None  # (score, idx, ctx, page)
            for idx, (ctx, p) in enumerate(page_entries):
                try:
                    title = ""
                    try:
                        title = p.title()
                    except Exception:
                        # 兜底：用 evaluate 从 DOM 取 title
                        title = (p.evaluate("() => document.title || ''") or '').strip()
                    score = _score_title(title)
                    if score > 0 and (best_title is None or score > best_title[0]):
                        best_title = (score, idx, ctx, p)
                except Exception:
                    continue

            if best_title is None:
                return False

            _, idx, ctx, p = best_title
            self.context = ctx
            self.page_index = idx
            self.page = p
            p.evaluate("() => document.readyState")
            try:
                p.bring_to_front()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def get_viewport_rect(self):
        """
        获取当前可视区域在全局页面中的位置
        :return: 包含可视区域位置的字典 {"left": int, "top": int, "right": int, "bottom": int}
        """
        viewport_rect = self._get_current_page().evaluate('''() => {
            const scrollX = window.scrollX || document.documentElement.scrollLeft;
            const scrollY = window.scrollY || document.documentElement.scrollTop;
            const clientWidth = window.innerWidth;
            const clientHeight = window.innerHeight;

            return {
                left: scrollX,
                top: scrollY,
                right: scrollX + clientWidth,
                bottom: scrollY + clientHeight
            };
        }''')
        return viewport_rect

    def _smooth_scroll_to_y_position(self, target_y: int):
        """
        平滑滑动到页面的某个 Y 坐标位置
        :param target_y: 目标 Y 坐标
        """

        self._get_current_page().evaluate("({x, y}) => window.scrollTo(x, y)", {"x": 0, "y": target_y})
        # self.page.evaluate('''(targetY) => {
        #     window.scrollTo({
        #         top: targetY// 平滑滚动
        #     });
        # }''', target_y)

    def mouse_click(self, x, y, click_event=CLICK):
        try:
            if click_event == CLICK:
                touch_y = y
                while True:
                    view_rect = self.get_viewport_rect()
                    if y > view_rect.get('bottom'):
                        self.swipe_location(0, 0, 0, 300, 30)
                    else:
                        touch_y = int(y - view_rect.get('top'))
                        break
                self._get_current_page().mouse.click(x, touch_y)
            elif click_event == RIGHT_CLICK:
                touch_y = y
                while True:
                    view_rect = self.get_viewport_rect()
                    if y > view_rect.get('bottom'):
                        self.swipe_location(0, 0, 0, 300, 30)
                    else:
                        touch_y = int(y - view_rect.get('top'))
                        break
                self._get_current_page().mouse.click(x, touch_y, button='right')
            elif click_event == MIDDLE_CLICK:
                touch_y = y
                while True:
                    view_rect = self.get_viewport_rect()
                    if y > view_rect.get('bottom'):
                        self.swipe_location(0, 0, 0, 300, 30)
                    else:
                        touch_y = int(y - view_rect.get('top'))
                        break
                self._get_current_page().mouse.click(x, touch_y, button='middle')

        except PlayWrightError as e:
            logger.error(e)

    def request(self, method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                url: str,
                **kwargs) -> Dict[str, Any]:

        return send_request(method=method, url=url, page=self._get_current_page(), **kwargs)

    def mouse_move(self, x, y):
        try:
            self._get_current_page().mouse.move(x, y, steps=10)
        except PlayWrightError as e:
            logger.error(e)

    def keyboard_input(self, text):
        try:
            self._get_current_page().keyboard.type(text)
        except PlayWrightError as e:
            logger.error(e)

    def drag_location(self, start_x, start_y, end_x, end_y, steps):
        try:
            # 计算每一步的增量
            delta_x = (end_x - start_x) / steps
            delta_y = (end_y - start_y) / steps

            # 移动到起始位置并按下鼠标
            self._get_current_page().mouse.move(start_x, start_y)
            self._get_current_page().mouse.down()

            # 逐步移动鼠标
            for i in range(1, steps + 1):
                current_x = start_x + delta_x * i
                current_y = start_y + delta_y * i
                self._get_current_page().mouse.move(current_x, current_y)

            # 松开鼠标
            self._get_current_page().mouse.up()
        except PlayWrightError as e:
            logger.error(e)

    def swipe_local_array(self, point_array, steps):
        """
                根据传入的坐标点列表，逐步拖动鼠标。

                :param point_array: 包含 (x, y) 元组的列表，表示拖动的路径。
                :param steps: 总步数，将整个路径分割为 steps 份。
                """
        if not point_array or len(point_array) < 2:
            raise ValueError("point_array 必须包含至少两个坐标点")
        try:
            # 计算整个路径的总长度
            total_length = 0
            for i in range(1, len(point_array)):
                x1, y1 = point_array[i - 1]
                x2, y2 = point_array[i]
                segment_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                total_length += segment_length
            # 计算每一步的长度
            step_length = total_length / steps
            # 移动到起始位置并按下鼠标
            start_x, start_y = point_array[0]
            self._get_current_page().mouse.move(start_x, start_y)
            # 初始化当前点和索引
            current_x, current_y = start_x, start_y
            current_index = 0
            # 逐步移动鼠标
            for step in range(1, steps + 1):
                # 计算当前步的目标长度
                target_length = step_length
                # 找到当前步所在的路径段
                while current_index < len(point_array) - 1:
                    x1, y1 = point_array[current_index]
                    x2, y2 = point_array[current_index + 1]
                    segment_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                    if target_length <= segment_length:
                        # 在当前路径段内移动
                        ratio = target_length / segment_length
                        current_x = (x2 - x1) * ratio
                        current_y = (y2 - y1) * ratio
                        break
                    else:
                        # 移动到下一个路径段
                        target_length = segment_length
                # 移动鼠标到当前点
                self._get_current_page().mouse.wheel(current_x, current_y)
            # 松开鼠标
        except Exception as e:
            logger.error(f"拖动过程中发生错误: {e}")

    def drag_array(self, point_array, steps):
        """
        根据传入的坐标点列表，逐步拖动鼠标。

        :param point_array: 包含 (x, y) 元组的列表，表示拖动的路径。
        :param steps: 总步数，将整个路径分割为 steps 份。
        """
        if not point_array or len(point_array) < 2:
            raise ValueError("point_array 必须包含至少两个坐标点")
        try:
            # 计算整个路径的总长度
            total_length = 0
            for i in range(1, len(point_array)):
                x1, y1 = point_array[i - 1]
                x2, y2 = point_array[i]
                segment_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                total_length += segment_length
            # 计算每一步的长度
            step_length = total_length / steps
            # 移动到起始位置并按下鼠标
            start_x, start_y = point_array[0]
            self._get_current_page().mouse.move(start_x, start_y)
            self._get_current_page().mouse.down()
            # 初始化当前点和索引
            current_x, current_y = start_x, start_y
            current_index = 0
            # 逐步移动鼠标
            for step in range(1, steps + 1):
                # 计算当前步的目标长度
                target_length = step_length * step
                # 找到当前步所在的路径段
                while current_index < len(point_array) - 1:
                    x1, y1 = point_array[current_index]
                    x2, y2 = point_array[current_index + 1]
                    segment_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                    if target_length <= segment_length:
                        # 在当前路径段内移动
                        ratio = target_length / segment_length
                        current_x = x1 + (x2 - x1) * ratio
                        current_y = y1 + (y2 - y1) * ratio
                        break
                    else:
                        # 移动到下一个路径段
                        target_length -= segment_length
                        current_index += 1
                # 移动鼠标到当前点
                self._get_current_page().mouse.move(current_x, current_y)
            # 松开鼠标
            self._get_current_page().mouse.up()
        except Exception as e:
            logger.error(f"拖动过程中发生错误: {e}")

    def swipe_location(self, start_x, start_y, end_x, end_y, steps):
        try:
            delta_x = (end_x - start_x) / steps
            delta_y = (end_y - start_y) / steps
            for i in range(1, steps + 1):
                self._get_current_page().mouse.wheel(delta_x, delta_y)
            pass
        except PlayWrightError as e:
            logger.error(e)

    def get_element_xpath(self, element):
        """
        获取 Playwright 元素的 XPath。

        :param element: Locator 或 ElementHandle - 目标元素
        :return: str - 元素的 XPath
        """
        if isinstance(element, Locator):
            element = element.element_handle()
        # 使用 evaluate 在浏览器上下文中计算 XPath
        xpath = self._get_current_page().evaluate("""
            (element) => {
                if (!element) return null;

                // 定义一个函数来递归生成 XPath
                const getXPath = (el) => {
                    if (!el || el.nodeType !== Node.ELEMENT_NODE) return '';

                    let path = '';
                    if (el.id) {
                        // 如果元素有 id，直接使用 id
                        path = `//*[@id="${el.id}"]`;
                    } else {
                        // 否则递归生成父元素的路径
                        let tagName = el.tagName.toLowerCase();
                        let siblingIndex = Array.from(el.parentNode.children).indexOf(el) + 1;
                        path = `${getXPath(el.parentNode)}/${tagName}[${siblingIndex}]`;
                    }
                    return path;
                };

                return getXPath(element);
            }
        """, element)

        return xpath

    def dump_with_context(self, frame, parentOffset=None, include_hidden=False):
        """
        构建指定 frame 的 DOM 树，并处理其内部的 iframe。
        :param frame: Playwright 的 Frame 对象
        :param parentOffset: 父级 iframe 的偏移量
        :param include_hidden: 是否包含因父级隐藏而不可见的元素（如搜索建议下拉、弹窗等，在触发前处于 display:none 的容器内）
        :return: DOM 树结构
        """
        # parentOffset 可能来自 iframe bounding box；在某些场景下可能为 None/缺字段，需兜底
        if not isinstance(parentOffset, dict):
            parentOffset = {}
        parentOffset = {
            "x": parentOffset.get("x") or 0,
            "y": parentOffset.get("y") or 0
        }
        options = {"include_hidden": bool(include_hidden)}
        try:
            dom_tree = frame.evaluate("""
            (args) => {
                const parentOffset = args.offset || { x: 0, y: 0 };
                const includeHidden = args.options && args.options.include_hidden;
                // 某些 frame 可能没有可用的 document/body（或执行上下文异常），直接返回 null
                if (!document || !document.body) {
                    return null;
                }
                // 检查元素或其任意祖先是否因 display/visibility 被隐藏（用于 include_hidden 时保留“父级隐藏”的元素）
                function hasHiddenAncestor(el) {
                    let p = el;
                    while (p && p !== document.body) {
                        const s = window.getComputedStyle(p);
                        if (s.display === 'none' || s.visibility === 'hidden') return true;
                        p = p.parentElement;
                    }
                    return false;
                }

                // 定义递归函数，用于构建层级结构
                function buildTree(element, iframeOffset = { x: 0, y: 0 }, isBody = false) {
                    try {
                        // 检查元素是否可见（display/visibility/opacity）
                        const style = window.getComputedStyle(element);
                        const isElementHidden = style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0';
                        // 关键：若父级被过滤，子节点永远不会被遍历。include_hidden 时需继续递归，否则搜索建议下拉等内的按钮会丢失
                        if (isElementHidden && !includeHidden) {
                            return null; // 跳过不可见元素（且未开启 include_hidden）
                        }

                        // 检查是否为非可视标签
                        const nonVisualTags = ['SCRIPT', 'STYLE', 'META', 'LINK', 'HEAD', 'TITLE'];
                        if (nonVisualTags.includes(element.tagName)) {
                            return null; // 跳过非可视标签
                        }

                        // 获取布局信息
                        // 某些 inline / 文本容器在 getBoundingClientRect 下可能返回 0（导致 bounds 变成 [0,0][0,0]）。
                        // 这里用 getClientRects 做兜底：对多个 client rect 取并集，尽量还原真实可见区域。
                        let rect = element.getBoundingClientRect();
                        if ((!rect || rect.width === 0 || rect.height === 0) && element.getClientRects) {
                            const clientRects = element.getClientRects();
                            if (clientRects && clientRects.length > 0) {
                                let minLeft = Infinity, minTop = Infinity, maxRight = -Infinity, maxBottom = -Infinity;
                                Array.from(clientRects).forEach(r => {
                                    minLeft = Math.min(minLeft, r.left);
                                    minTop = Math.min(minTop, r.top);
                                    maxRight = Math.max(maxRight, r.right);
                                    maxBottom = Math.max(maxBottom, r.bottom);
                                });
                                rect = {
                                    left: minLeft,
                                    top: minTop,
                                    right: maxRight,
                                    bottom: maxBottom,
                                    width: maxRight - minLeft,
                                    height: maxBottom - minTop
                                };
                            }
                        }
                        // getClientRects 在部分纯 inline/文本容器上可能拿不到有效 rect（出现 [0,0][0,0]）
                        // 再用 Range 选中节点内容做一次兜底边界计算。
                        if ((!rect || rect.width === 0 || rect.height === 0) && document && document.createRange) {
                            try {
                                const range = document.createRange();
                                range.selectNodeContents(element);
                                const r2 = range.getBoundingClientRect();
                                if (r2 && r2.width > 0 && r2.height > 0) {
                                    rect = r2;
                                }
                            } catch (e) {}
                        }
                        let isVisible = rect && rect.width > 0 && rect.height > 0; // 判断是否有实际大小
                        // include_hidden 时：元素自身隐藏或父级隐藏导致 rect 为 0，仍保留（如 .search-suggest 内的按钮）
                        if (!isVisible && includeHidden && (isElementHidden || hasHiddenAncestor(element))) {
                            isVisible = true; // 视为“可包含”，bounds 用占位 [0,0][0,0]
                        }
                        // 重要：对于 display:contents / 纯布局容器（自身 rect 可能为 0，但是子元素有实际大小），
                        // 不应该直接 return null，否则类似 search-wrap / search-button 这类区域整体会被跳过。
                        if (!isVisible && !includeHidden) {
                            // 当前容器本身没有可视区域，但可能有可视子元素。
                            // 原逻辑直接返回 {children} 会把“中间层”折叠掉，导致上层解析缺字段/缺层级。
                            // 这里保留最小元信息（@tag/@class/@bounds）+ children，避免漏掉中间节点。
                            const children = [];
                            Array.from(element.children).forEach(child => {
                                const childNode = buildTree(child, iframeOffset, false);
                                if (childNode) {
                                    children.push(childNode);
                                }
                            });
                            if (children.length === 0) {
                                return null; // 真正无内容时再跳过
                            }

                            const collapsedNode = { "children": children };
                            const tag = element.tagName ? element.tagName.toLowerCase() : "";
                            if (tag) collapsedNode["@tag"] = tag;

                            // className 在 SVG 等元素上可能不是 string，避免序列化异常
                            let className = '';
                            try {
                                if (typeof element.className === 'string') {
                                    className = element.className;
                                } else if (element.className && typeof element.className.baseVal === 'string') {
                                    className = element.className.baseVal;
                                }
                            } catch (e) {
                                className = '';
                            }
                            if (className) collapsedNode["@class"] = className;

                            if (element.id) collapsedNode["@resource-id"] = element.id;
                            collapsedNode["@bounds"] = calculateBounds(rect, iframeOffset);
                            return collapsedNode;
                        }

                        // 提取元素信息
                        const node = {};

                        // 预先提取一份完整文本（包含子元素），用于兜底写入 @text，避免丢失诸如“搜索”按钮这类重要文案
                        let fullText = "";
                        try {
                            fullText = (element.innerText || element.textContent || "").trim();
                        } catch (e) {
                            fullText = "";
                        }

                        // 只有当属性有值时才添加到节点中
                        const tag = element.tagName.toLowerCase();
                        if (tag) node["@tag"] = tag;

                        // className 在 SVG 等元素上可能不是 string，避免序列化异常
                        let className = '';
                        try {
                            if (typeof element.className === 'string') {
                                className = element.className;
                            } else if (element.className && typeof element.className.baseVal === 'string') {
                                className = element.className.baseVal;
                            }
                        } catch (e) {
                            className = '';
                        }
                        if (className) node["@class"] = className;

                        const id = element.id;
                        if (id) node["@resource-id"] = id;

                        // 提取描述信息
                        const desc = getDescription(element);
                        if (desc) node["@desc"] = desc;

                        // 提取链接信息
                        const link = getLink(element);
                        if (link) node["@link"] = link;

                        // 计算相对于主文档的坐标
                        const adjustedBounds = calculateBounds(rect, iframeOffset);
                        if (adjustedBounds) node["@bounds"] = adjustedBounds;

                        // 子节点数组
                        const children = [];

                        // 收集所有子节点的文本和描述（用于后续过滤）
                        let allChildTexts = new Set(); // 使用 Set 避免重复
                        let allChildDescs = new Set(); // 收集子节点的 desc

                        // 遍历子节点并递归构建树
                        Array.from(element.children).forEach(child => {
                            const childNode = buildTree(child, iframeOffset, false); // 递归调用，子节点默认不是 <body>
                            if (childNode) {
                                children.push(childNode);
                                // 收集子节点的文本和描述
                                collectChildTextsAndDescs(childNode, allChildTexts, allChildDescs);
                            }
                        });

                        // 如果当前节点不是 <body>，提取文本内容
                        let text = null;
                        if (!isBody) {
                            // 只提取直接文本节点，不包含子元素的文本
                            text = getDirectTextContent(element);
                            if (text) {
                                // 从文本中移除所有子节点的文本和描述
                                let cleanedText = removeChildTexts(text, allChildTexts, allChildDescs);
                                if (cleanedText && cleanedText.trim()) {
                                    node["@text"] = cleanedText.trim();
                                }
                            }
                            // 兜底策略：如果经过清洗后依旧没有文本，则回退使用 innerText/textContent。
                            // 但对 div/section 等“纯容器节点”不要做这个回退：否则父节点的 @text 会包含所有子节点拼接内容，
                            // 导致 dump 里出现大量重复文字（你给的示例就是这种情况）。
                            if ((!node["@text"] || !node["@text"].trim()) && element && fullText) {
                                const containerTags = ['div', 'section', 'article', 'nav', 'main', 'header', 'footer', 'form', 'ul', 'ol', 'li'];
                                const isContainerWithChildren = children.length > 0 && containerTags.includes(tag);
                                if (!isContainerWithChildren) {
                                    node["@text"] = fullText;
                                }
                            }
                        }

                        // 容器节点不覆盖 @text：
                        // - 如果父节点本身有直接文本（如“联系商家：xxx”），则会保留该 @text（来自 getDirectTextContent + 清洗）。
                        // - 如果父节点只是“子节点文本合体”（直接文本为空），则不再回退写入全量 innerText，避免重复文字爆炸。

                        // 如果有子节点，则添加到节点中
                        if (children.length > 0) {
                            node["children"] = children;
                        }

                        // 如果当前节点没有任何有效信息且没有子节点，则跳过
                        if (Object.keys(node).length === 0 && children.length === 0) {
                            return null;
                        }

                        return node;
                    } catch (error) {
                        console.warn(`Error processing element: ${element.tagName}`, error);
                        return null; // 捕获异常并跳过该元素
                    }
                }

                // 提取文本内容的辅助函数（已废弃，保留用于向后兼容）
                function getTextContent(element) {
                    if (element.tagName === 'INPUT') {
                        // 对于 <input> 标签，提取 value 属性作为文本内容
                        return element.value || null;
                    } else {
                        // 对于其他标签，提取 textContent 并去除空白
                        return element.textContent.trim() || null;
                    }
                }

                // 只提取直接文本节点，不包含子元素的文本内容
                function getDirectTextContent(element) {
                    if (element.tagName === 'INPUT') {
                        // 对于 <input> 标签，提取 value 属性作为文本内容
                        return element.value || null;
                    } else {
                        // 只提取直接的文本节点，不包含子元素的文本
                        let directText = '';
                        for (let node of element.childNodes) {
                            if (node.nodeType === Node.TEXT_NODE) {
                                directText += node.textContent || '';
                            }
                        }
                        return directText.trim() || null;
                    }
                }

                // 递归收集所有子节点的文本和描述
                function collectChildTextsAndDescs(childNode, textSet, descSet) {
                    // 收集当前节点的文本
                    if (childNode["@text"] && childNode["@text"].trim()) {
                        textSet.add(childNode["@text"].trim());
                    }
                    // 收集当前节点的描述
                    if (childNode["@desc"] && childNode["@desc"].trim()) {
                        descSet.add(childNode["@desc"].trim());
                    }
                    // 递归处理子节点的子节点
                    if (childNode["children"]) {
                        childNode["children"].forEach(grandChild => {
                            collectChildTextsAndDescs(grandChild, textSet, descSet);
                        });
                    }
                }

                // 从文本中移除子节点的文本和描述
                function removeChildTexts(text, textSet, descSet) {
                    if (!text || !text.trim()) {
                        return text;
                    }
                    let cleanedText = text.trim();
                    
                    // 合并所有子文本和描述，并按长度从长到短排序，避免部分匹配问题
                    const allTexts = Array.from(textSet).concat(Array.from(descSet))
                        .filter(t => t && typeof t === 'string' && t.trim().length > 0)
                        .map(t => t.trim())
                        .sort((a, b) => b.length - a.length);
                    
                    // 移除所有子节点的文本和描述（从长到短，避免短文本部分匹配长文本）
                    for (let childText of allTexts) {
                        if (!childText || childText.length === 0 || !cleanedText.includes(childText)) {
                            continue;
                        }
                        
                        try {
                            // 使用简单的字符串替换，避免正则表达式错误
                            // 按优先级尝试不同的匹配模式
                            const patterns = [
                                ' ' + childText + ' ',  // 前后都有空格
                                ' ' + childText,        // 前面有空格
                                childText + ' ',        // 后面有空格
                            ];
                            
                            let replaced = false;
                            for (let pattern of patterns) {
                                if (cleanedText.includes(pattern)) {
                                    cleanedText = cleanedText.replace(pattern, ' ');
                                    replaced = true;
                                    break; // 匹配到一个就替换，避免重复
                                }
                            }
                            
                            // 如果没有通过模式匹配，直接替换（可能没有空格分隔，或者文本本身就是整个内容）
                            if (!replaced && cleanedText.includes(childText)) {
                                // 如果是整个文本，直接返回空
                                if (cleanedText === childText) {
                                    cleanedText = '';
                                } else {
                                    // 否则替换所有出现的子文本
                                    cleanedText = cleanedText.replace(childText, '');
                                }
                            }
                        } catch (error) {
                            // 如果出错，跳过这个文本，继续处理下一个
                            console.warn('Error removing child text:', childText, error);
                            continue;
                        }
                    }
                    
                    // 清理多余的空白字符
                    cleanedText = cleanedText.replace(/\s+/g, ' ').trim();
                    
                    return cleanedText;
                }

                // 提取描述信息的辅助函数
                function getDescription(element) {
                    const ariaLabel = element.getAttribute('aria-label'); // 获取 aria-label
                    const title = element.getAttribute('title');          // 获取 title
                    const placeholder = element.getAttribute('placeholder'); // 获取 placeholder

                    // 如果三者都为空，返回 null
                    if (!ariaLabel && !title && !placeholder) {
                        return null;
                    }

                    // 按优先级拼接描述信息：placeholder > aria-label > title
                    return placeholder || ariaLabel || title;
                }

                // 提取链接信息的辅助函数
                function getLink(element) {
                    // 辅助函数：判断链接是否有效（过滤掉无效链接）
                    function isValidLink(link) {
                        if (!link || typeof link !== 'string') {
                            return false;
                        }
                        const trimmedLink = link.trim();
                        // 过滤掉空字符串、#、javascript:void(0)、javascript:; 等无效链接
                        if (!trimmedLink || 
                            trimmedLink === '#' || 
                            trimmedLink === 'javascript:void(0)' || 
                            trimmedLink === 'javascript:;' ||
                            trimmedLink === 'javascript:void(0);' ||
                            trimmedLink.startsWith('javascript:void')) {
                            return false;
                        }
                        return true;
                    }

                    // 辅助函数：处理URL（转换为绝对路径）
                    function processUrl(urlStr) {
                        if (!isValidLink(urlStr)) {
                            return null;
                        }
                        try {
                            // 如果已经是完整URL，直接返回
                            if (urlStr.match(/^https?:\/\//i)) {
                                return urlStr;
                            }
                            // 相对路径转换为绝对路径
                            const baseUrl = window.location.href;
                            const url = new URL(urlStr, baseUrl);
                            return url.href;
                        } catch (e) {
                            // 如果URL解析失败，但原始链接有效且看起来像URL，返回原始链接
                            if (isValidLink(urlStr) && (urlStr.startsWith('/') || urlStr.includes('.'))) {
                                return urlStr;
                            }
                            return null;
                        }
                    }

                    // 1. 优先检查 <a> 标签的 href
                    if (element.tagName === 'A' || element.tagName === 'a') {
                        // 先尝试使用 element.href（浏览器解析后的完整URL，最可靠）
                        if (element.href) {
                            const trimmedHref = element.href.trim();
                            // 对于 <a> 标签，即使指向当前页面也算有效（因为这是明确的链接）
                            if (trimmedHref && trimmedHref !== 'javascript:void(0)' && trimmedHref !== 'javascript:;') {
                                // 过滤掉 javascript: 开头的无效链接，但保留其他所有链接（包括指向当前页面的）
                                if (!trimmedHref.startsWith('javascript:')) {
                                    return trimmedHref;
                                }
                            }
                        }
                        // 如果 element.href 无效，尝试 getAttribute('href') 获取原始属性值
                        const hrefAttr = element.getAttribute('href');
                        if (hrefAttr && isValidLink(hrefAttr)) {
                            const processed = processUrl(hrefAttr);
                            if (processed) return processed;
                        }
                    } else {
                        // 2. 对于非 <a> 标签，检查 href 属性
                        const href = element.getAttribute('href');
                        if (href && isValidLink(href)) {
                            const processed = processUrl(href);
                            if (processed) return processed;
                        }
                    }

                    // 3. 检查 data-href 属性（某些框架使用）
                    const dataHref = element.getAttribute('data-href');
                    if (dataHref && isValidLink(dataHref)) {
                        const processed = processUrl(dataHref);
                        if (processed) return processed;
                    }

                    // 4. 检查 data-url 或 data-link 属性
                    const dataUrl = element.getAttribute('data-url') || element.getAttribute('data-link');
                    if (dataUrl && isValidLink(dataUrl)) {
                        const processed = processUrl(dataUrl);
                        if (processed) return processed;
                    }

                    // 5. 检查 onclick 属性中的链接
                    const onclick = element.getAttribute('onclick');
                    if (onclick) {
                        // 尝试匹配 location.href 或 window.location
                        const locationMatch = onclick.match(/(?:location|window\.location)\.href\s*=\s*['"]([^'"]+)['"]/i);
                        if (locationMatch) {
                            const urlStr = locationMatch[1];
                            if (isValidLink(urlStr)) {
                                const processed = processUrl(urlStr);
                                if (processed) return processed;
                            }
                        }
                        // 尝试从 onclick 中提取完整的URL
                        const urlMatch = onclick.match(/['"](https?:\/\/[^'"]+|[^'"]+\.(html|htm|php|jsp|aspx))['"]/i);
                        if (urlMatch) {
                            const urlStr = urlMatch[1];
                            if (isValidLink(urlStr)) {
                                const processed = processUrl(urlStr);
                                if (processed) return processed;
                            }
                        }
                    }

                    // 如果没有找到有效的链接，返回 null（不填写）
                    return null;
                }

                // 辅助函数：计算相对于主文档的坐标
                function calculateBounds(rect, iframeOffset) {
                    const left = Math.round(rect.left + iframeOffset.x);
                    const top = Math.round(rect.top + iframeOffset.y);
                    const right = Math.round(rect.right + iframeOffset.x);
                    const bottom = Math.round(rect.bottom + iframeOffset.y);
                    return `[${left},${top}][${right},${bottom}]`;
                }

                // 从 body 开始构建 DOM 树
                const root = document.body;
                return buildTree(root, parentOffset, true);
            }
        """, {"offset": parentOffset, "options": options})
            return dom_tree
        except Exception as e:
            # 某些 iframe（例如导航中/被销毁/特殊页面）在 evaluate 时会抛异常，需保证 dump 不被整体打断
            try:
                print(f"Error dumping frame: {getattr(frame, 'url', '')}, Error: {e}")
            except Exception:
                pass
            return None

    def dump(self, include_hidden=True):
        """
        遍历页面中的所有 iframe，并构建统一的 DOM 树。
        :param include_hidden: 是否包含因父级隐藏而不可见的元素（如搜索建议下拉内的按钮，在触发前处于 display:none 的容器内）
        :return: 包含所有 iframe DOM 树的字典
        """
        # 深度遍历当前页面上的所有 frame（包括嵌套 iframe）
        page = self._get_current_page()
        dom_tree = {}

        seen = set()

        def collect_frames(f):
            if f in seen:
                return
            seen.add(f)
            yield f
            for child in getattr(f, "child_frames", []) or []:
                for cf in collect_frames(child):
                    yield cf

        frames = list(collect_frames(page.main_frame))
        dom_tree = {}

        for frame in frames:
            try:
                # 获取 iframe 的偏移量（相对于主文档）
                # 注意：bounding_box() 可能返回 None（不可见/执行上下文异常/特殊 frame），必须兜底
                iframe_offset = {"x": 0, "y": 0}
                bounds_rect = None

                # 优先从父文档中的 <iframe> 元素获取位置（更稳定，且与跨域无关）
                try:
                    if getattr(frame, "parent_frame", None) and frame.parent_frame:
                        frame_el = frame.frame_element()
                        if frame_el:
                            bounds_rect = frame_el.bounding_box()
                except Exception:
                    bounds_rect = None

                # 兜底：尝试在 frame 内通过 :root 获取（某些场景 frame_element 不可用）
                if not bounds_rect:
                    try:
                        bounds_rect = frame.locator(":root").bounding_box()
                    except Exception:
                        bounds_rect = None

                if isinstance(bounds_rect, dict):
                    iframe_offset = {
                        "x": bounds_rect.get("x") or 0,
                        "y": bounds_rect.get("y") or 0
                    }

                # 构建当前 iframe 的 DOM 树
                dom_temp_tree = self.dump_with_context(frame, iframe_offset, include_hidden=include_hidden)

                # 将结果存储到字典中
                if dom_temp_tree:
                    dom_tree.update({frame.url: dom_temp_tree})
            except Exception as e:
                print(f"Error processing iframe (likely cross-origin): {frame.url}, Error: {e}")

        return dom_tree

    def get_display_width(self) -> int:
        screen_size = self._get_current_page().evaluate('''() => {
                return document.documentElement.scrollWidth;
            }''')
        return screen_size

    def get_display_height(self) -> int:
        screen_size = self._get_current_page().evaluate('''() => {
                return document.documentElement.scrollHeight;
            }''')
        return screen_size

    def get_scroll_offsets(self):
        return self._get_current_page().evaluate('''() => {
                               return {
                                   scrollX: window.scrollX || document.documentElement.scrollLeft,
                                   scrollY: window.scrollY || document.documentElement.scrollTop
                               };
                           }''')

    def send_keyboard(self, key: str):
        return self._get_current_page().keyboard.press(key)

    def _get_default_user_agent(self) -> str:
        """
        生成更接近真实 Chrome 的 UA，避免部分站点因为 UA/语言环境异常而拦截或跳转失败。
        允许通过环境变量 AUTOAI_USER_AGENT 覆盖。
        """
        ua_from_env = os.environ.get("AUTOAI_USER_AGENT")
        if isinstance(ua_from_env, str) and ua_from_env.strip():
            return ua_from_env.strip()

        # 仅做 best-effort：优先从本机 Chrome 版本推断
        chrome_version = None
        try:
            # macOS 默认路径
            chrome_bin = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if os.path.exists(chrome_bin):
                out = subprocess.check_output([chrome_bin, "--version"], text=True).strip()
                # e.g. "Google Chrome 121.0.6167.85"
                m = re.search(r"(\d+\.\d+\.\d+\.\d+)", out)
                if m:
                    chrome_version = m.group(1)
        except Exception:
            chrome_version = None

        if not chrome_version:
            # 兜底给一个稳定格式，避免出现 HeadlessChrome / Playwright 默认差异
            chrome_version = "120.0.0.0"

        system = platform.system().lower()
        if system == "darwin":
            return (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{chrome_version} Safari/537.36"
            )
        if system == "windows":
            return (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{chrome_version} Safari/537.36"
            )
        return (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{chrome_version} Safari/537.36"
        )

    def _ensure_persistent_profile_dir(self) -> str:
        """
        Playwright 的 user_data_dir 必须是目录。历史代码误传 cookies.json 会导致启动异常。
        """
        user_data_dir = getattr(self, "user_dir", None) or os.path.expanduser("~/.AutoEngineChrome")
        user_data_dir = os.path.expanduser(user_data_dir)

        # 如果不小心传成文件路径（例如 cookies.json），则回退到其父目录
        if user_data_dir.endswith(".json"):
            user_data_dir = os.path.dirname(user_data_dir)

        if os.path.exists(user_data_dir) and os.path.isfile(user_data_dir):
            user_data_dir = os.path.dirname(user_data_dir)

        os.makedirs(user_data_dir, exist_ok=True)
        return user_data_dir

    def _get_chrome_binary(self) -> str:
        """
        获取本机 Chrome 可执行文件路径。
        优先使用环境变量 AUTOENGINE_CHROME_PATH，其次按系统常见安装路径 & PATH 猜测。
        """
        chrome_from_env = os.environ.get("AUTOENGINE_CHROME_PATH")
        if chrome_from_env and os.path.exists(chrome_from_env):
            return chrome_from_env

        system = platform.system().lower()
        candidates = []
        if system == "darwin":
            candidates = [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
            ]
        elif system == "windows":
            candidates = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            ]
        else:
            # Linux: 尝试常见命令名
            candidates = [
                "/usr/bin/google-chrome",
                "/usr/bin/google-chrome-stable",
                "/usr/bin/chromium-browser",
                "/usr/bin/chromium",
            ]

        for path in candidates:
            if os.path.exists(path):
                return path

        # 兜底：依赖系统 PATH
        return "google-chrome"

    def _ensure_cdp_context(self, initial_url: Optional[str] = None) -> None:
        """
        确保通过 CDP 连接到已经启动的 Chrome 调试端口；
        若未启动，则先以类似网页驱动的方式启动，再 connect_over_cdp。
        """
        # 已有上下文时，先做一次健康检查；避免句柄残留但连接不可用导致后续 goto 失败
        if self.context is not None and self._get_current_page() is not None:
            try:
                self._get_current_page().evaluate("() => document.readyState")
                return
            except Exception:
                # 失效上下文，清理后重连
                self.context = None
                self.page = None

        cdp_url = os.environ.get("AUTOENGINE_CDP_URL", "http://127.0.0.1:9222")
        ua = self._get_default_user_agent()
        user_data_dir = self._ensure_persistent_profile_dir()

        def _is_cdp_endpoint_ready() -> bool:
            try:
                with urllib.request.urlopen(f"{cdp_url.rstrip('/')}/json/version", timeout=1.5) as r:
                    return r.status == 200
            except Exception:
                return False

        def _connect_once() -> bool:
            try:
                browser = self.playwright.chromium.connect_over_cdp(cdp_url)
                self._cdp_browser = browser
                # 通常只会有一个 context，若没有则创建一个
                if browser.contexts:
                    self.context = browser.contexts[0]
                else:
                    self.context = browser.new_context()
                if len(self.context.pages) == 0:
                    self.context.new_page()
                # 对齐页索引，避免后续读取当前页时出现短暂失配
                pages = list(getattr(self.context, "pages", []) or [])
                if len(pages) > 0:
                    self.page_index = len(pages) - 1
                    # 轻量健康检查：使用 _get_current_page() 再兜底一次，避免 pages 快照与 live pages 不一致
                    current_page = self._get_current_page()
                    if current_page is not None:
                        current_page.evaluate("() => document.readyState")
                self.context.on("page", handle_new_page)
                return True
            except Exception as e:
                logger.warning("connect_over_cdp failed once: %s", e)
                return False

        # 1. 优先尝试直接连接已启动且可用的 Chrome
        if _is_cdp_endpoint_ready() and _connect_once():
            return

        # 2. 启动一个带 remote-debugging-port 的 Chrome，再重试连接
        parsed = None
        try:
            from urllib.parse import urlparse

            parsed = urlparse(cdp_url)
        except Exception:
            parsed = None
        port = 9222
        if parsed and parsed.port:
            port = parsed.port

        chrome_bin = self._get_chrome_binary()
        launch_args = [
            chrome_bin,
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data_dir}",
            "--disable-infobars",
            "--disable-blink-features=AutomationControlled",
            "--disable-notifications",
            "--disable-popup-blocking",
            "--disable-features=OptimizationHints",  # 关键：新版屏蔽 infobar
            "--disable-popup-blocking",
            "--suppress-message-center-popups",  # 关键：屏蔽命令行标记提示
            "--ignore-certificate-errors",
            "--password-store=basic",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--lang=zh-CN,zh",
            "--suppress-message-center-popups",
            f"--user-agent={ua}",
        ]
        # 冷启动时如果没有可用句柄，直接让 Chrome 带上目标 URL 首次打开，
        # 避免启动后默认页/弹窗页抢占导致后续 page 选择错误。
        if isinstance(initial_url, str) and initial_url.strip():
            launch_args.append(initial_url.strip())

        # 若之前由本进程拉起过 Chrome 但已僵死/异常，先回收后重启
        try:
            if self._managed_chrome_proc and self._managed_chrome_proc.poll() is None:
                self._managed_chrome_proc.terminate()
                time.sleep(0.3)
        except Exception:
            pass

        try:
            self._managed_chrome_proc = subprocess.Popen(
                launch_args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            logger.error("[Playwright] 启动 Chrome 失败: %s", e)
            raise

        # 等待 Chrome 打开调试端口
        for _ in range(60):  # 最长约 12 秒
            time.sleep(0.2)
            if _is_cdp_endpoint_ready() and _connect_once():
                return

        raise RuntimeError(
            f"无法通过 CDP({cdp_url}) 连接到 Chrome，请检查是否已成功启动带调试端口的浏览器"
        )

    def goto(self, url: str, timeout: int = 30000):  # 默认超时时间为30秒
        def _ensure_active_page(max_wait_s: float = 4.0):
            """
            确保当前 context 内至少有一个可用 Page。
            CDP 场景下偶发 pages 为空时，主动补一个新页并短暂等待挂载完成。
            """
            deadline = time.time() + max_wait_s
            while time.time() < deadline:
                if self.context is None:
                    return None

                page = self._get_current_page()
                if page is not None:
                    return page

                # pages 为空时主动补页，避免仅靠被动等待导致 goto 失败
                try:
                    pages = list(getattr(self.context, "pages", []) or [])
                    if len(pages) == 0:
                        self.context.new_page()
                        time.sleep(0.15)
                    else:
                        # _get_current_page 内会自动纠正 page_index，给一次短暂重试机会
                        time.sleep(0.1)
                except Exception as e:
                    logger.warning("ensure_active_page failed to create page: %s", e)
                    time.sleep(0.2)

            return self._get_current_page()

        def _wait_cdp_page_ready(max_wait_s: float = 5.0):
            """
            等待 CDP 挂载完成：不仅有 page，还要能执行基础 evaluate。
            避免 Chrome 端口刚起来时立即 goto 导致偶发失败。
            """
            last_exc = None
            deadline = time.time() + max_wait_s
            while time.time() < deadline:
                page = _ensure_active_page(max_wait_s=0.5)
                if page is None:
                    time.sleep(0.2)
                    continue
                try:
                    # wait_for_function 自带超时，避免 evaluate 在异常状态下卡住
                    page.wait_for_function("() => document.readyState !== null", timeout=500)
                    # 再做一次轻量 evaluate，确保当前 page 与浏览器仍处于可执行状态
                    page.evaluate("() => navigator.userAgent")
                    return page
                except Exception as e:
                    last_exc = e
                    time.sleep(0.2)
            raise RuntimeError(f"CDP page not ready after {max_wait_s}s: {last_exc}")

        def _navigate_once():
            page = _wait_cdp_page_ready()
            if page is None:
                raise RuntimeError("当前无可用页面，无法执行 goto")
            before_url = (getattr(page, "url", "") or "").strip()
            try:
                return page.goto(
                    url=url,
                    wait_until="commit",
                    timeout=timeout  # 设置超时时间
                )
            except TimeoutError:
                after_url = (getattr(page, "url", "") or "").strip()
                # 若超时但 URL 没变化，通常意味着 CDP/页面未真正进入可导航状态
                if after_url == before_url:
                    raise
                # 若 URL 有变化，也可能只是“提交了导航但没真正完成”，此时仍可能导致后续卡死。
                # 只有当 document.readyState 进入 complete，才允许认为本次 goto 有效。
                try:
                    page.wait_for_function("() => document.readyState === 'complete'", timeout=1500)
                except Exception:
                    raise
                logger.warning("Timeout reached while loading %s, but page appears loaded. Current url: %s", url,
                               after_url)
                return page
            finally:
                # 确保页面已经加载完毕
                try:
                    page.wait_for_load_state("load", timeout=5000)  # 额外等待5秒确保加载
                except Exception:
                    # 如果等待失败，忽略错误
                    pass

        # 先确保 CDP 上下文；若首次跳转失败，强制重建连接并重试一次
        try:
            if self.context is None or self._get_current_page() is None:
                # 使用 CDP 模式连接外部已启动的 Chrome，
                # 若未启动则以与网页驱动类似的参数启动再连接。
                self._ensure_cdp_context(initial_url=url)
            return _navigate_once()
        except Exception as e:
            logger.warning("goto first attempt failed, will reconnect CDP and retry once: %s", e)
            self.context = None
            self.page = None
            self._cdp_browser = None
            # 第一次失败后，若是本进程启动的 Chrome 句柄卡住，直接回收它，避免重复连到僵死实例。
            try:
                if self._managed_chrome_proc and self._managed_chrome_proc.poll() is None:
                    self._managed_chrome_proc.terminate()
                    time.sleep(0.3)
            except Exception:
                pass
            self._managed_chrome_proc = None
            self._ensure_cdp_context(initial_url=url)
            _ensure_active_page(max_wait_s=1.5)
            return _navigate_once()

    def new_tab(self, url: str, timeout: int = 30000) -> bool:
        """
        新建浏览器标签页并在该 tab 中打开 url。

        与 goto/open_url 不同：open_url 在当前「活动」tab 内导航；new_tab 会调用
        context.new_page() 再 goto，从而形成多 tab，供 get_view_hierarchy / switch_view 使用。
        """
        try:
            if self.context is None or self._get_current_page() is None:
                self._ensure_cdp_context(initial_url=url)
            if self.context is None:
                return False
            page = self.context.new_page()
            before_url = (getattr(page, "url", "") or "").strip()
            try:
                page.goto(url=url, wait_until="commit", timeout=timeout)
            except TimeoutError:
                after_url = (getattr(page, "url", "") or "").strip()
                if after_url == before_url:
                    raise
                try:
                    page.wait_for_function("() => document.readyState === 'complete'", timeout=1500)
                except Exception:
                    pass
            try:
                page.wait_for_load_state("load", timeout=5000)
            except Exception:
                pass
            try:
                page.bring_to_front()
            except Exception:
                pass
            entries = self._list_pages_with_context()
            for idx, (ctx, p) in enumerate(entries):
                if p is page or id(p) == id(page):
                    self.context = ctx
                    self.page_index = idx
                    self.page = page
                    return True
            pages = list(getattr(self.context, "pages", []) or [])
            if pages:
                self.page = pages[-1]
                self.page_index = len(pages) - 1
            return True
        except Exception as e:
            logger.error("[Playwright] new_tab failed: %s", e, exc_info=True)
            return False

    def screenshot(self, path: str, full_page=False):
        return self._get_current_page().screenshot(path=path, full_page=full_page)

    def is_focus_on_input(self, page):
        """

        检查当前页面的焦点是否在 input 标签的控件上。
        :param page: Playwright 的 Page 对象
        :return: 如果焦点在 input 标签上返回 True，否则返回 False
        """
        # 使用 JavaScript 获取当前焦点元素
        active_element = page.evaluate("() => document.activeElement")

        # 判断焦点元素是否是 input 标签
        return active_element and active_element.get("tagName") == "INPUT"

    def page_type(self, your_text: str):
        """
        输入文本或热键
        
        如果传入的是热键（格式如 Control+a, Shift+Enter, Meta+c 等），则使用 press 方法
        如果是普通文本，则使用 type 方法逐个键入
        
        :param your_text: 要输入的文本或热键字符串
        :return: None
        """
        if not your_text:
            return

        # 判断是否为热键格式
        # 热键通常包含 '+' 符号，并且符合 Playwright 的热键格式
        # 常见的热键格式：Control+a, Shift+Enter, Meta+c, Alt+Tab, Control+Shift+a 等
        if '+' in your_text:
            # 检查是否可能是热键
            # 移除空格后，检查是否包含常见的修饰键
            text_no_spaces = your_text.replace(' ', '')
            modifiers = ['Control', 'Ctrl', 'Shift', 'Alt', 'Meta', 'Command', 'Tab']

            # 如果字符串以修饰键开头，或者包含修饰键+键的组合，则认为是热键
            is_hotkey = any(text_no_spaces.startswith(mod + '+') for mod in modifiers)

            if is_hotkey:
                # 标准化热键格式：将 Ctrl 转换为 Control，Command 转换为 Meta
                normalized_key = text_no_spaces.replace('Ctrl+', 'Control+').replace('Command+', 'Meta+')
                return self._get_current_page().keyboard.press(normalized_key)

        # 普通文本输入
        return self._get_current_page().keyboard.type(your_text)  # 模拟逐个键入

    def upload_files(self, locator, file_paths, timeout=10000):
        """
        上传文件到指定的文件输入控件
        
        支持单文件和多文件上传，自动兼容处理。
        
        :param locator: Playwright Locator 对象，定位文件输入控件
        :param file_paths: 文件路径列表或单个文件路径字符串
        :param timeout: 超时时间，默认 10000 毫秒
        :return: 是否成功
        """
        try:
            from pathlib import Path
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

            # 确保控件可见
            try:
                locator.wait_for(state='visible', timeout=timeout)
                logger.info("文件上传控件已找到")
            except PlaywrightTimeoutError:
                logger.error("文件上传控件不可见，尝试其他方式...")
                # 尝试直接使用选择器
                if hasattr(locator, 'evaluate'):
                    # 如果 locator 有 evaluate 方法，说明是有效的 locator
                    pass
                else:
                    logger.error("无法定位文件上传控件")
                    return False

            # 确保控件在视图中
            locator.scroll_into_view_if_needed()

            # 处理文件路径：兼容单文件和多文件
            if isinstance(file_paths, str):
                # 单个文件路径
                file_list = [file_paths]
            elif isinstance(file_paths, (list, tuple)):
                # 多个文件路径
                file_list = list(file_paths)
            else:
                logger.error(f"不支持的文件路径类型: {type(file_paths)}")
                return False

            # 验证所有文件是否存在
            valid_files = []
            for file_path in file_list:
                path_obj = Path(file_path)
                if not path_obj.exists():
                    logger.warning(f"文件不存在，跳过: {file_path}")
                    continue
                valid_files.append(str(path_obj.absolute()))

            if not valid_files:
                logger.error("没有有效的文件可以上传")
                return False

            # 转换为 Playwright 需要的格式（单文件用字符串，多文件用列表）
            if len(valid_files) == 1:
                files_to_upload = valid_files[0]
            else:
                files_to_upload = valid_files

            # 尝试使用 set_input_files 方法上传
            try:
                logger.info(f"正在上传文件: {files_to_upload}")
                locator.set_input_files(files_to_upload)
                logger.info("文件上传成功（使用 set_input_files）")

                # 等待上传完成的视觉反馈
                self._wait_for_upload_complete()
                return True

            except Exception as e:
                logger.warning(f"set_input_files 方式失败: {e}，尝试使用 filechooser 方式...")
                # 尝试使用 filechooser 方式
                try:
                    with self._get_current_page().expect_file_chooser(timeout=timeout) as fc_info:
                        locator.click()
                    file_chooser = fc_info.value
                    file_chooser.set_files(files_to_upload)
                    logger.info("文件上传成功（使用 filechooser）")
                    self._wait_for_upload_complete()
                    return True
                except Exception as e2:
                    logger.error(f"所有上传方式都失败: {e2}")
                    import traceback
                    traceback.print_exc()
                    return False

        except Exception as e:
            logger.error(f"文件上传异常: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _wait_for_upload_complete(self, timeout=15000):
        """
        等待上传完成
        
        :param timeout: 超时时间，默认 15000 毫秒
        """
        try:
            page = self._get_current_page()

            # 等待上传进度指示器消失
            try:
                upload_progress = page.locator('.upload-progress, .progress-bar, [class*="progress"]')
                if upload_progress.count() > 0 and upload_progress.first.is_visible():
                    logger.info("等待上传进度完成...")
                    upload_progress.first.wait_for(state='hidden', timeout=timeout)
            except:
                pass

            # 等待上传成功提示
            try:
                success_msg = page.locator('.upload-success, .success-message, [class*="success"]')
                if success_msg.count() > 0 and success_msg.first.is_visible():
                    logger.info(f"上传成功提示: {success_msg.first.text_content()}")
            except:
                pass

            # 额外等待确保上传完成
            page.wait_for_timeout(2000)
            logger.info("上传过程完成")

        except Exception as e:
            logger.warning(f"等待上传完成时出错: {e}")

    def preload_webdriver(self, shell_cmd, args):
        if isinstance(args, dict):
            return self.goto(args.get('url'))
        elif isinstance(args, str):
            return self.goto(args)
        else:
            return

    def selector_click(self, selector, click_event=CLICK):
        if not isinstance(selector, Locator):
            return False
        if click_event == CLICK:
            selector.click(force=True)
        elif click_event == RIGHT_CLICK:
            selector.click(force=True, button='right')
        elif click_event == MIDDLE_CLICK:
            selector.click(force=True, button='middle')
        elif click_event == DOUBLE_CLICK:
            selector.dblclick(force=True)
        else:
            return False
        return True

    def get_cookies(self):
        cookies = self.context.cookies()
        return cookies


playwright_context = PlayWrightContext()


def _find_object_by_selector(by_selector):
    if not isinstance(by_selector, BySelector):
        return None

    try:
        index = by_selector.mIndex
        if index is None:
            index = 0

        logger.info('findObjectByTemplate start')

        # 示例：定义筛选函数
        def filter_elements_by_tag_regex(objects, tag_pattern):
            if not isinstance(tag_pattern, re.Pattern):
                raise ValueError("tag_pattern 必须是一个 re.Pattern 对象")
            filtered_elements = [
                element for element in objects
                if tag_pattern.match(element.evaluate("el => el.tagName.toLowerCase()"))
            ]
            return filtered_elements

        # 示例：定义筛选函数
        def filter_elements_by_text_regex(objects, text_pattern):
            if not isinstance(text_pattern, re.Pattern):
                raise ValueError("text_pattern 必须是一个 re.Pattern 对象")
            filtered_elements = [
                element for element in objects
                if text_pattern.search(element.evaluate("el => el.textContent.trim()"))
            ]
            return filtered_elements

        def _xpath_literal(value: str) -> str:
            """
            生成可安全嵌入 XPath 的字符串字面量，兼容单双引号混用场景。
            """
            if "'" not in value:
                return f"'{value}'"
            if '"' not in value:
                return f'"{value}"'
            parts = value.split("'")
            return "concat(" + ", \"'\", ".join([f"'{p}'" for p in parts]) + ")"

        def collect_all_frames(page: Page):
            """
            参考 dump 的遍历方式：从 main_frame 深度遍历所有子 frame，并做去重。
            再兜底合并 page.frames，避免极端场景 child_frames 尚未完整挂载导致遗漏。
            """
            frames = []
            seen = set()

            def walk(frame):
                if frame is None:
                    return
                frame_id = id(frame)
                if frame_id in seen:
                    return
                seen.add(frame_id)
                frames.append(frame)
                try:
                    children = list(getattr(frame, "child_frames", []) or [])
                except Exception:
                    children = []
                for child in children:
                    walk(child)

            try:
                walk(page.main_frame)
            except Exception as e:
                logger.warning(f"collect_all_frames main_frame traverse failed: {e}")

            try:
                for frame in getattr(page, "frames", []) or []:
                    walk(frame)
            except Exception as e:
                logger.warning(f"collect_all_frames fallback page.frames failed: {e}")

            return frames

        # 定义一个递归函数来处理主文档和 iframe
        def find_objects_in_context(context):
            objects = []
            try:
                objects = []
                locator = None
                # 根据不同的选择器类型查找对象
                if isinstance(by_selector.mTag, str) and by_selector.mTag != '':
                    if locator is None:
                        locator = context.locator(f'{by_selector.mTag}')
                    else:
                        locator.locator(f'{by_selector.mTag}')
                if isinstance(by_selector.mClazz, str) and by_selector.mClazz != '':
                    if locator is None:
                        locator = context.locator(f'.{by_selector.mClazz}')
                    else:
                        locator.locator(f'.{by_selector.mClazz}')
                if isinstance(by_selector.mText, str) and by_selector.mText != '':
                    target_text = str(by_selector.mText)
                    # 整块文本与字面量相等（normalize-space），且不要祖先“包含同一整段文本”的误命中：
                    # 仅保留最内层满足条件的节点（无同样条件的 element 后代）。
                    # 兼容“视觉上分裂文本/引号展示”：
                    # 1) normalize-space(.) 精确等于目标
                    # 2) 若输入含双引号，再对 DOM 去引号后与去引号后的目标做精确相等兜底
                    normalized_text = " ".join(target_text.split())
                    lit = _xpath_literal(normalized_text)
                    exact_pred = f"normalize-space(.)={lit}"
                    xpath_candidates = [
                        f"//*[{exact_pred} and not(descendant::*[{exact_pred}])]",
                    ]
                    text_without_quote = normalized_text.replace('"', "").strip()
                    if text_without_quote and text_without_quote != normalized_text:
                        lit_no_quote = _xpath_literal(text_without_quote)
                        no_quote_pred = (
                            f"translate(normalize-space(.), '\"', '')={lit_no_quote}"
                        )
                        xpath_candidates.append(
                            f"//*[{no_quote_pred} and not(descendant::*[{no_quote_pred}])]"
                        )
                    text_xpath = " | ".join(xpath_candidates)
                    if locator is None:
                        locator = context.locator(f"xpath={text_xpath}")
                    else:
                        locator = locator.locator(f"xpath={text_xpath}")
                if isinstance(by_selector.mXpath, str) and by_selector.mXpath != '':
                    xpath = clean_xpath_whitespace(by_selector.mXpath)
                    if locator is None:
                        locator = context.locator(xpath)
                    else:
                        locator.locator(xpath)
                if isinstance(by_selector.mRes, str) and by_selector.mRes != '':
                    if locator is None:
                        locator = context.locator(f'#{by_selector.mRes}')
                    else:
                        locator.locator(f'#{by_selector.mRes}')
                if isinstance(by_selector.mDesc, str) and by_selector.mDesc != '':
                    if locator is None:
                        locator = context.locator(f'//*[@placeholder="{by_selector.mDesc}"]')
                    else:
                        locator.locator(f'//*[@placeholder="{by_selector.mDesc}"]')
                if isinstance(by_selector.mDesc, Pattern):
                    if locator is None:
                        locator = context.locator(f'input[placeholder*="{by_selector.mDesc.pattern}"]')
                    else:
                        locator.locator(f'input[placeholder*="{by_selector.mDesc.pattern}"]')
                if locator is None:
                    objects = []
                else:
                    objects.extend(locator.locator("visible=true").all())
                if isinstance(by_selector.mTag, Pattern):
                    # 将正则表达式传递给页面上下文
                    objects = context.query_selector_all(by_selector.mTag)
                    objects = filter_elements_by_tag_regex(objects, by_selector.mTag)
                if isinstance(by_selector.mText, Pattern):
                    objects.extend(context.get_by_text(by_selector.mText).all())
                    objects = filter_elements_by_text_regex(objects, by_selector.mText)
            except Exception as e:
                logger.error(f"Error while finding objects: {e}")
            return objects

        # 从当前页面的所有 frame 全局查找（包含主文档 + 嵌套 iframe）
        page = playwright_context._get_current_page()
        if page is None:
            return None

        all_objects = []
        for frame in collect_all_frames(page):
            try:
                all_objects.extend(find_objects_in_context(frame))
            except Exception as e:
                logger.warning(f"Failed to find objects in frame: {getattr(frame, 'url', '')}, error: {e}")

        # 根据索引返回结果
        if index > 0:
            if index < len(all_objects):
                result = all_objects[index]
            else:
                result = None
        else:
            result = all_objects

        # 如果结果是单个 Locator 对象，确保其可见
        if isinstance(result, Locator):
            result.wait_for(state='visible', timeout=1000)
            return result
        return result

    except BaseException as e:
        logger.error(f"Unexpected error in _find_object_by_selector: {e}")
        raise e
    finally:
        logger.info('findObjectByTemplate end')


def clean_xpath_whitespace(xpath_value):
    """
    清理 Playwright XPath 参数中末尾的空字符。

    参数:
        xpath_dict (dict): 包含 XPath 参数的字典，例如 {'xpath': "//button[@class='btn-search tb-bg ']"}

    返回:
        dict: 清理后的字典。
    """
    # 使用正则表达式去掉属性值末尾的空格
    cleaned_xpath = re.sub(r"(\[[^\]]*?=\s*['\"])([^'\"]*?)\s+(['\"][^\]]*?\])", r"\1\2\3", xpath_value)
    return cleaned_xpath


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
        return by_selector.mUiObject


if __name__ == '__main__':
    try:
        from auto_engine_client.api.by import By as By

        playwright_context.start()
        playwright_context.goto("https://www.taobao.com/")

        selector = By.xpath('//*[@id="q"]')

        objs = find_selector(selector, 10)

        playwright_context.get_element_xpath(objs[0])
        objs[0].fill('输入字段：')
        logger.info('find objects')

        objs[0].click()
        playwright_context.keyboard_input("跪下偿征服：键盘输入")

        time.sleep(2)

        playwright_context.swipe_location(300, 100, 300, 1500, 200)

        selector = By.res('q')
        objs = find_selector(selector, 10)
        objs[0].fill('iphone19')
        logger.info('find objects by id')
        time.sleep(2)

        random_number = random.randint(1, 2)

        # 判断随机数
        if random_number == 1:
            selector = By.text_contains('登录')
            objs = find_selector(selector, 10)
            objs[0].click()
            logger.info('find objects by text_contains')
        else:
            print("执行 B")  # 否则执行 B
            selector = By.text('立即登录')
            objs = find_selector(selector, 10)
            objs[0].click()
            logger.info('find objects by text')

        selector = By.desc('账号名/邮箱/手机号')
        objs = find_selector(selector, 10)
        objs[0].fill('123552342')

        time.sleep(2)

        playwright_context.goto(
            'https://shop72944408.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.b9647dd6nS45qI')

        time.sleep(2)
        # selector = WebDriverBy.desc_contains('账号名')
        # objs = find_selector(selector, 10)
        # objs[-1].click()
        # logger.info('find objects by content text')

        ''
        selector = By.clazz('cardContainer--CwazTl0O')
        objs = find_selector(selector, 10)
        for obj in objs:
            logger.info(obj.text_content())

        selector = By.clazz('cardContainer--CwazTl0O').index(3)
        objs = find_selector(selector, 10)
        logger.info("第三个是：" + objs.text_content())

        playwright_context.goto('https://excalidraw.com/')
        objs = find_selector(By.xpath("//input[@aria-label='自由书写']"), 10)
        objs[0].click(force=True)
        time.sleep(2)

        point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
        steps = 20  # 总步数
        playwright_context.drag_array(point_array, steps)

        time.sleep(100000)
    finally:
        # 确保 Playwright 实例被正确关闭
        playwright_context.stop()
