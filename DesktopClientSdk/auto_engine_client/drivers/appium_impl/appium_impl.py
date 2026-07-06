 # -*- coding:utf-8 -*-
 # Time:2026/3/12
 # Author:自动生成
 # FileName:appium_impl.py
 # SoftWare:PyCharm
"""
Appium 版 WebDriver 设备实现。

设计目标：
- 对外暴露的接口形态尽量与 `EngineWebdriverClient` 一致，便于上层以同一类型进行注入与调用；
- 内部使用 Appium WebDriver（appium-python-client），适合移动端 Web / App 场景；
- 仅实现当前最常用的一批方法，其它方法按需扩展。

注意：
- 本实现依赖 `appium-python-client`，若未安装将在初始化时报错：
    pip install Appium-Python-Client
"""

import json
import math
import os
import re
import shlex
import threading
import time
from urllib.parse import urlparse, urlunparse
import tempfile
from typing import Literal, Any, Dict, Optional, Pattern

from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.appium_impl.env_config import (
    load_android_sdk_env_from_project_config,
)
from auto_engine_client.drivers.ocr_driver_impl import process_long_image_with_rapidocr
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput
from selenium.webdriver.common.by import By

try:
    from appium.webdriver.common.appiumby import AppiumBy  # type: ignore
except Exception:  # pragma: no cover
    AppiumBy = None  # type: ignore[assignment]

try:
    from appium import webdriver as appium_webdriver  # type: ignore
except ImportError:  # pragma: no cover - 运行时缺依赖时提示
    appium_webdriver = None

try:
    # Appium Python Client 2.x 推荐的 options 用法
    from appium.options.android import UiAutomator2Options  # type: ignore
except Exception:  # pragma: no cover - 依赖缺失或版本不匹配
    UiAutomator2Options = None  # type: ignore[assignment]


class EngineAppiumClient(object):
    """
    Appium 设备客户端。

    - 接口风格参考 `EngineWebdriverClient`（click/text/exists/...）；
    - 但内部直接同步调用底层 driver，而非通过任务队列。
    """

    def __init__(self) -> None:
        if appium_webdriver is None:
            raise ImportError(
                "EngineAppiumClient 需要安装 appium-python-client，"
                "请先执行: pip install Appium-Python-Client"
            )
        self.driver: Optional[appium_webdriver.Remote] = None  # type: ignore[valid-type]
        self._lock = threading.RLock()
        self._last_caps: Dict[str, Any] = {}
        self._last_remote_url: str = ""

    # ---------- 生命周期 ----------
    def init_webdriver(self) -> bool:
        """
        与 EngineWebdriverClient 保持统一入口：
        - 从环境变量中读取 Appium Server 地址和 desired_caps；
        - 方便在不直接调用 init_appium 的情况下，通过统一接口初始化。

        环境变量：
        - AUTOENGINE_APPIUM_SERVER_URL    默认: http://127.0.0.1:4723/wd/hub
        - AUTOENGINE_APPIUM_CAPS_JSON     JSON 字符串形式的 desired capabilities
        """
        remote_url = os.environ.get("AUTOENGINE_APPIUM_SERVER_URL", "http://127.0.0.1:4723/wd/hub")
        caps_raw = os.environ.get("AUTOENGINE_APPIUM_CAPS_JSON", "{}")
        try:
            desired_caps = json.loads(caps_raw) if caps_raw else {}
        except Exception as e:
            logger.error("[Appium] 解析 AUTOENGINE_APPIUM_CAPS_JSON 失败: %s", e)
            desired_caps = {}
        return self.init_appium(remote_url=remote_url, desired_caps=desired_caps)

    def init_appium(self, remote_url: str, desired_caps: Dict[str, Any]) -> bool:
        """
        初始化 Appium driver。

        :param remote_url: Appium Server 地址，如 http://127.0.0.1:4723/wd/hub
        :param desired_caps: Appium desired capabilities 字典
        """
        with self._lock:
            sdk_root = load_android_sdk_env_from_project_config()
            if sdk_root:
                logger.info("[Appium] 初始化前已加载 Android SDK 配置: %s", sdk_root)
            logger.info("[Appium] 初始化 driver, remote_url=%s", remote_url)
            self._last_caps = desired_caps or {}
            self._last_remote_url = remote_url
            # 兼容"刚启动 Appium Server 尚未 ready"的场景：做短时间重试，避免主流程卡死
            last_err: Optional[Exception] = None
            deadline = time.time() + float(os.environ.get("AUTOENGINE_APPIUM_INIT_RETRY_SECONDS", "15"))
            while time.time() < deadline:
                try:
                    # 某些 Appium Server 使用 base-path="/"，另一些使用 "/wd/hub"。
                    # 当 base-path 不匹配时，创建 session 会直接 404（UnknownCommandError）。
                    # 这里做自动兜底：优先使用传入 remote_url，失败后在 "/" 与 "/wd/hub" 间切换再试。
                    candidate_urls = self._build_candidate_remote_urls(remote_url)

                    # Appium Python Client 2.x：不支持 desired_capabilities=，应使用 options=
                    options = None
                    if UiAutomator2Options is not None:
                        options = UiAutomator2Options().load_capabilities(desired_caps)

                    last_candidate_err: Optional[Exception] = None
                    for candidate in candidate_urls:
                        try:
                            if options is not None:
                                self.driver = appium_webdriver.Remote(  # type: ignore[arg-type]
                                    command_executor=candidate,
                                    options=options,
                                )
                            else:
                                # 兼容旧版 client（仍支持 desired_capabilities=）
                                self.driver = appium_webdriver.Remote(  # type: ignore[arg-type]
                                    command_executor=candidate,
                                    desired_capabilities=desired_caps,
                                )
                            if candidate != remote_url:
                                logger.warning(
                                    "[Appium] remote_url=%s 创建会话失败，已自动切换到: %s",
                                    remote_url,
                                    candidate,
                                )
                            return True
                        except Exception as e:
                            last_candidate_err = e
                            # 仅在明显的 base-path 404/UnknownCommandError 时才继续尝试下一个 candidate
                            msg = str(e)
                            if "UnknownCommandError" in msg or "requested resource could not be found" in msg:
                                continue
                            # 其他错误（capabilities/设备/driver 等）直接抛出，避免掩盖真实问题
                            raise

                    # candidate 都失败，抛出最后一次错误给外层重试
                    raise last_candidate_err if last_candidate_err else RuntimeError("Appium 初始化失败（未知错误）")
                    return True
                except Exception as e:
                    last_err = e
                    time.sleep(1.0)
            logger.error("[Appium] 初始化 driver 超时，remote_url=%s, err=%s", remote_url, last_err)
            raise last_err if last_err else RuntimeError("Appium 初始化失败（未知错误）")

    def close(self, target: str = "") -> bool:
        """
        关闭 Appium 场景下的应用：
        - target 为空：优先关闭当前会话对应的 app（从 caps 的 appPackage 推断）；若无法推断则 quit session
        - target 非空：按 target 作为 appPackage 调用 terminate_app
        """
        with self._lock:
            if not self.driver:
                return False

            pkg = (target or "").strip()
            if not pkg:
                pkg = (self._last_caps.get("appPackage") or "").strip()

            # 优先 terminate_app（Android）
            if pkg:
                try:
                    self.driver.terminate_app(pkg)  # type: ignore[attr-defined]
                    return True
                except Exception:
                    pass

            # 兜底：关闭会话
            try:
                self.driver.quit()
            finally:
                self.driver = None
            return True

    def get_page(self) -> str:
        """
        获取当前控制页面句柄信息（Appium）：
        - Android 返回当前 Activity（栈顶）
        """
        with self._lock:
            if not self.driver:
                return ""
            try:
                act = getattr(self.driver, "current_activity", None)
                if isinstance(act, str):
                    return act.strip()
                # 兼容部分实现：可能是方法
                if callable(act):
                    return str(act()).strip()
            except Exception:
                pass
            return ""

    def get_view_hierarchy(self) -> list:
        """
        获取当前 Appium 会话下可切换页面集合（targetIds）。

        Android 当前实现约定：
        - 优先返回 session capability 中的 `appPackage`
        - 若拿不到 appPackage，则退回当前 Activity（get_page()）
        """
        with self._lock:
            if not self.driver:
                return []
            try:
                caps = getattr(self.driver, "capabilities", None) or {}
                if isinstance(caps, dict):
                    pkg = (caps.get("appPackage") or caps.get("app") or "").strip()
                    if pkg:
                        return [pkg]
                # fallback
                act = self.get_page().strip()
                return [act] if act else []
            except Exception:
                try:
                    act = self.get_page().strip()
                    return [act] if act else []
                except Exception:
                    return []

    @staticmethod
    def _build_candidate_remote_urls(remote_url: str) -> list:
        """
        根据 remote_url 生成候选 command_executor：
        - 保留原始 remote_url 优先
        - 自动补全/切换 base-path：/ 与 /wd/hub
        """
        url = (remote_url or "").strip()
        if not url:
            return []

        parsed = urlparse(url)
        path = (parsed.path or "").rstrip("/")

        candidates = [url]

        # 若没有 path 或 path 很短，给出 / 与 /wd/hub 两个候选
        if path in ("", "/"):
            wd_hub = urlunparse(parsed._replace(path="/wd/hub"))
            root = urlunparse(parsed._replace(path=""))
            for u in (root, wd_hub):
                if u and u not in candidates:
                    candidates.append(u)
            return candidates

        # 若显式是 /wd/hub，则补一个 root 作为兜底
        if path == "/wd/hub":
            root = urlunparse(parsed._replace(path=""))
            if root not in candidates:
                candidates.append(root)
            return candidates

        # 其他自定义 base path：同时补 /wd/hub 和 root
        wd_hub = urlunparse(parsed._replace(path="/wd/hub"))
        root = urlunparse(parsed._replace(path=""))
        for u in (wd_hub, root):
            if u and u not in candidates:
                candidates.append(u)
        return candidates

    def preload_webdriver_automator(self, shell_cmd, args) -> bool:
        """
        为与 EngineWebdriverClient 保持接口一致而保留的占位方法。
        Appium 模式下通常不需要额外预加载逻辑，这里直接返回 True。
        """
        logger.info("[Appium] preload_webdriver_automator 占位实现，直接返回 True")
        return True

    def stop_webdriver(self) -> bool:
        """与 EngineWebdriverClient 保持接口名一致，用于释放资源。"""
        with self._lock:
            if self.driver is not None:
                logger.info("[Appium] 停止 driver")
                try:
                    self.driver.quit()
                finally:
                    self.driver = None
        return True

    # ---------- 基础导航 ----------
    def goto(self, url: str, timeout: int = 30000) -> None:
        """
        打开指定 URL。
        对于移动 Web，可通过浏览器上下文打开；对于原生 App，可忽略此调用。
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化，请先调用 init_appium")
            logger.info("[Appium] 打开 URL: %s", url)
            try:
                self.driver.get(url)
            except Exception as e:
                logger.error("[Appium] 打开 URL 失败: %s", e)
                raise

    # ---------- 点击 / 触控 ----------
    def click(self, selector, times: int, timeout: float, click_event) -> bool:
        """
        与 EngineWebdriverClient 接口保持一致：
        - selector: 可以是坐标元组 (x, y) 或 BySelector。
        - click_event: 当前实现不区分单击/双击，仅做单击。

        遇到会话失效/Instrumentation 崩溃时，自动重建会话并重试一次。
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")

            for attempt in range(2):
                try:
                    for _ in range(times):
                        if isinstance(selector, tuple) and len(selector) >= 2:
                            x, y = selector[0], selector[1]
                            self.driver.tap([(x, y)])
                        elif isinstance(selector, BySelector):
                            elem = self._find_element_by_selector(selector, timeout)
                            if elem is None:
                                return False
                            elem.click()
                        else:
                            return False
                    return True
                except Exception as e:
                    if attempt == 0 and self._is_session_dead_error(e):
                        logger.warning("[Appium] click 检测到会话失效/Instrumentation 崩溃，尝试重连后重试: %s", e)
                        if self._reconnect():
                            continue
                    raise

    def click_location(self, x: int, y: int, times: int, click_event) -> bool:
        """点击指定坐标，遇到会话失效/Instrumentation 崩溃时自动重连重试。"""
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            for attempt in range(2):
                try:
                    for _ in range(times):
                        self.driver.tap([(x, y)])
                    return True
                except Exception as e:
                    if attempt == 0 and self._is_session_dead_error(e):
                        logger.warning("[Appium] click_location 检测到会话失效/Instrumentation 崩溃，尝试重连后重试: %s", e)
                        if self._reconnect():
                            continue
                    raise

    def touch(self, selector, times: int, timeout: float) -> bool:
        """触控语义与 click 基本一致，这里直接复用 click 实现。"""
        return self.click(selector, times, timeout, click_event=None)

    def touch_location(self, x: int, y: int, times: int) -> bool:
        return self.click_location(x, y, times, click_event=None)

    def tap_locations_batch(self, coords, pause_ms: int = 0) -> bool:
        """W3C Actions 批量点击多个坐标（一次 HTTP 提交 N 次点击）

        用于出牌等多点点击场景：把 N 次 driver.tap 合并成 1 次 HTTP 请求，
        避免 N×HTTP round-trip 的线性耗时（20 张牌约 3.8s → 1s 量级）。

        实现要点：
          - duration=0 压掉 move_to_location 默认 250ms，否则 N 张牌 N×250ms
          - 每次 pointer_up 后必须 pause>0：Appium UiAutomator2 server 校验
            "两个 pointerDown 之间不能 0ms 间隔"，pause_ms=0 时强制用 1ms 兜底
          - pause_ms 控制 down/up 后停留，给牌面"弹起选中"动画时间；
            实测若漏选，从 0 逐步调大（10ms 起）找最小可用值

        Args:
            coords: 坐标列表 [(x, y), ...]
            pause_ms: 每次 down/up 后停留毫秒，0=最小兜底间隔(1ms)

        Returns:
            True 成功，False 失败
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            if not coords:
                return False
            try:
                touch_input = PointerInput(interaction.POINTER_TOUCH, "touch")
                actions = ActionChains(self.driver)
                # duration=0：selenium 4.36 的 move_to_location 高层 API 不接受 duration，
                # 底层 PointerInput.create_pointer_move 默认 250ms，必须经 ActionBuilder 置 0
                actions.w3c_actions = ActionBuilder(self.driver, mouse=touch_input, duration=0)
                pa = actions.w3c_actions.pointer_action
                # pause_ms<=0 时用 1ms 兜底，满足 server "两次 pointerDown 间隔>0" 校验
                pause_s = (pause_ms / 1000.0) if (pause_ms and pause_ms > 0) else 0.001
                for x, y in coords:
                    pa.move_to_location(int(x), int(y))
                    pa.pointer_down()
                    pa.pause(pause_s)
                    pa.pointer_up()
                    pa.pause(pause_s)
                actions.perform()
                return True
            except Exception as e:
                logger.error("[Appium] 批量点击失败: %s", e)
                return False

    # ---------- 文本输入 ----------
    def text(self, selector, text: str, timeout: float) -> bool:
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")

            if isinstance(selector, tuple) and len(selector) >= 2:
                x, y = selector[0], selector[1]
                self.driver.tap([(x, y)])
                self.driver.execute_script("mobile: type", {"text": text})
                return True
            elif isinstance(selector, BySelector):
                elem = self._find_element_by_selector(selector, timeout)
                if elem is None:
                    return False
                elem.click()
                elem.clear()
                elem.send_keys(text)
                return True
        return False

    # ---------- 属性 / 文本 ----------
    def get_text(self, selector, timeout: float):
        with self._lock:
            elem = self._find_element_by_selector(selector, timeout)
            if elem is None:
                return False
            return elem.text

    def get_property(self, selector, property: str, timeout: float):
        with self._lock:
            elem = self._find_element_by_selector(selector, timeout)
            if elem is None:
                return False
            # Appium WebElement 使用 get_attribute 获取属性
            return elem.get_attribute(property)

    def exists(self, selector, timeout: float) -> bool:
        with self._lock:
            elem = self._find_element_by_selector(selector, timeout)
            return elem is not None

    # ---------- 手势 ----------
    def swipe_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int) -> bool:
        """
        统一按"步长"语义执行：
        - steps 表示路径被离散成多少步，而不是 Appium 原生 swipe 的 duration(ms)。
        """
        if steps <= 0:
            return False
        sampled_points = []
        for i in range(steps + 1):
            ratio = i / steps
            x = start_x + (end_x - start_x) * ratio
            y = start_y + (end_y - start_y) * ratio
            sampled_points.append((x, y))
        return self._perform_path_gesture(sampled_points)

    def swipe(self, *args) -> bool:
        """
        与 webdriver 侧接口对齐：
        - swipe((sx, sy, ex, ey), steps)
        - swipe(sx, sy, ex, ey, steps)
        """
        if not args:
            return False
        if isinstance(args[0], tuple):
            if len(args[0]) < 4 or len(args) < 2:
                return False
            return self.swipe_location(
                int(args[0][0]),
                int(args[0][1]),
                int(args[0][2]),
                int(args[0][3]),
                int(args[1]),
            )
        if isinstance(args[0], int):
            if len(args) < 5:
                return False
            return self.swipe_location(
                int(args[0]),
                int(args[1]),
                int(args[2]),
                int(args[3]),
                int(args[4]),
            )
        return False

    def drag_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int) -> bool:
        # drag 与 swipe 共用"按步长离散路径"的语义
        return self.swipe_location(start_x, start_y, end_x, end_y, steps)

    def drag(self, *args) -> bool:
        """
        与 webdriver 侧接口对齐：
        - drag((sx, sy, ex, ey), steps)
        - drag(sx, sy, ex, ey, steps)
        """
        if not args:
            return False
        if isinstance(args[0], tuple):
            if len(args[0]) < 4 or len(args) < 2:
                return False
            return self.drag_location(
                int(args[0][0]),
                int(args[0][1]),
                int(args[0][2]),
                int(args[0][3]),
                int(args[1]),
            )
        if isinstance(args[0], int):
            if len(args) < 5:
                return False
            return self.drag_location(
                int(args[0]),
                int(args[1]),
                int(args[2]),
                int(args[3]),
                int(args[4]),
            )
        return False

    def swipe_array(self, arrayPoints, steps: int) -> bool:
        """
        与 EngineWebdriverClient 接口对齐：按点阵执行一系列滑动。
        语义对齐 Web 端 drag_array/swipe_array：
        - 将整条路径按总步数 steps 均分；
        - 逐步沿路径推进，而不是"每段都跑一遍 steps"。
        """
        if not isinstance(arrayPoints, (list, tuple)) or len(arrayPoints) < 2 or steps <= 0:
            return False
        try:
            points = [(float(p[0]), float(p[1])) for p in arrayPoints]
        except Exception:
            return False

        # 1) 计算每段长度与总长度
        segment_lengths = []
        total_length = 0.0
        for i in range(1, len(points)):
            x1, y1 = points[i - 1]
            x2, y2 = points[i]
            seg_len = math.hypot(x2 - x1, y2 - y1)
            segment_lengths.append(seg_len)
            total_length += seg_len
        if total_length <= 0:
            return False

        # 2) 计算每一步对应的路径点（共 steps+1 个点，含起点）
        sampled_points = [points[0]]
        for step in range(1, steps + 1):
            target_dist = (total_length * step) / steps
            remain = target_dist
            seg_idx = 0
            while seg_idx < len(segment_lengths) and remain > segment_lengths[seg_idx]:
                remain -= segment_lengths[seg_idx]
                seg_idx += 1

            if seg_idx >= len(segment_lengths):
                sampled_points.append(points[-1])
                continue

            x1, y1 = points[seg_idx]
            x2, y2 = points[seg_idx + 1]
            seg_len = segment_lengths[seg_idx]
            ratio = 0.0 if seg_len == 0 else (remain / seg_len)
            cx = x1 + (x2 - x1) * ratio
            cy = y1 + (y2 - y1) * ratio
            sampled_points.append((cx, cy))

        # 3) 一次完整触控链：pointer_down -> 连续 move -> pointer_up
        return self._perform_path_gesture(sampled_points)

    def drag_array(self, arrayPoints, steps: int) -> bool:
        """
        参考 Web 端语义：沿整条路径按总步数推进。
        Appium 下 drag 与 swipe 行为接近，复用 swipe_array 的路径采样逻辑。
        """
        return self.swipe_array(arrayPoints, steps)

    def _perform_path_gesture(self, sampled_points, move_duration_ms: int = 8) -> bool:
        """
        使用 W3C pointer action 执行连续路径手势（单次按下/抬起）。
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            if not sampled_points or len(sampled_points) < 2:
                return False
            try:
                touch_input = PointerInput(interaction.POINTER_TOUCH, "touch")
                actions = ActionChains(self.driver)
                actions.w3c_actions = ActionBuilder(
                    self.driver,
                    mouse=touch_input,
                    duration=max(1, int(move_duration_ms)),
                )

                start_x, start_y = sampled_points[0]
                actions.w3c_actions.pointer_action.move_to_location(int(start_x), int(start_y))
                actions.w3c_actions.pointer_action.pointer_down()

                for x, y in sampled_points[1:]:
                    actions.w3c_actions.pointer_action.move_to_location(int(x), int(y))

                actions.w3c_actions.pointer_action.release()
                actions.perform()
                return True
            except Exception as e:
                logger.error("[Appium] 路径手势执行失败: %s", e)
                return False

    # ---------- 等待 / 计数 ----------
    def wait(self, selector, timeout: float) -> bool:
        """
        与 EngineWebdriverClient.wait 行为保持一致：在超时时间内轮询 exists。
        """
        end = time.time() + timeout
        while time.time() < end:
            if self.exists(selector, timeout=1.0):
                return True
            time.sleep(0.2)
        return False

    def get_selector_count(self, selector: BySelector, timeout: float) -> int:
        elements = self._find_objects_by_selector(selector, timeout)
        return len(elements or [])

    def get_parents(self, selector: BySelector, timeout: float):
        target = self._find_element_by_selector(selector, timeout)
        if target is None:
            return []
        parents = []
        current = target
        for _ in range(30):
            try:
                p = current.find_element(By.XPATH, "..")
            except Exception:
                break
            if p is None:
                break
            parents.append(p)
            current = p
        return parents

    def get_child(self, selector: BySelector, index: int, timeout: float):
        target = self._find_element_by_selector(selector, timeout)
        if target is None:
            return None
        try:
            children = target.find_elements(By.XPATH, "./*")
        except Exception:
            return None
        if 0 <= index < len(children):
            return children[index]
        return None

    def get_children_count(self, selector: BySelector, timeout: float):
        target = self._find_element_by_selector(selector, timeout)
        if target is None:
            return 0
        try:
            return len(target.find_elements(By.XPATH, "./*"))
        except Exception:
            return 0

    # ---------- 浏览器 / 设备控制 ----------
    def open_url(self, url: str) -> bool:
        """
        为了兼容 EngineWebdriverClient.open_url，内部直接调用 goto。
        """
        self.goto(url)
        return True

    @staticmethod
    def _is_session_dead_error(err: Exception) -> bool:
        """判断异常是否为"会话已终止/不存在"类错误。

        Appium Server 在会话因 newCommandTimeout 超时、被 quit、或 server/设备重启
        后回收时，下发任何命令都会返回 NoSuchDriverError / InvalidSessionIdException。
        此时 Python 端的 self.driver 对象仍非空，需要重建会话。

        同时检测 UiAutomator2 instrumentation 进程崩溃（UnknownError），
        这种情况下会话同样不可用，需要重建。
        """
        msg = str(err).lower()
        markers = (
            "nosuchdrivererror",
            "a session is either terminated or not started",
            "invalid session id",
            "invalidsessionidexception",
            "session id is null",
            # UiAutomator2 instrumentation 进程崩溃
            "instrumentation process is not running",
            "cannot be proxied to uiautomator2 server",
            # Appium server 到设备端 socket 断开（设备端 server 崩溃/adb 中断/无响应）
            "socket hang up",
            "could not proxy command to the remote server",
        )
        return any(m in msg for m in markers)

    def _reconnect(self) -> bool:
        """会话失效后，用上次的 caps/remote_url 重建 Appium 会话。

        依赖 init_appium 中保存的 self._last_remote_url / self._last_caps。
        重连前先丢弃旧的死会话对象，避免对其再次调用导致二次抛错。
        """
        if not self._last_remote_url:
            logger.error("[Appium] 无法重连：缺少上次的 remote_url（init_appium 未成功执行过）")
            return False

        logger.warning("[Appium] 会话失效，尝试用上次配置重建会话: %s", self._last_remote_url)
        old = self.driver
        self.driver = None
        if old is not None:
            try:
                old.quit()
            except Exception:
                # 旧会话已死，quit 抛错属预期，忽略
                pass
        try:
            ok = self.init_appium(self._last_remote_url, self._last_caps)
            if ok:
                logger.info("[Appium] 会话重建成功")
            return ok
        except Exception as e:
            logger.error("[Appium] 会话重建失败: %s", e)
            return False

    def start_app(self, package_name: str, app_args: str = "") -> bool:
        """
        启动/激活指定 Android App。
        - app_args 可传 activity（例如 com.xxx.MainActivity）

        遇到会话失效（NoSuchDriverError/InvalidSessionId）时，自动重建会话并重试一次。
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            for attempt in range(2):
                try:
                    activity = (app_args or "").strip()
                    if activity:
                        try:
                            self.driver.start_activity(package_name, activity)  # type: ignore[attr-defined]
                            return True
                        except Exception as inner:
                            # 会话失效需走外层重连分支；其余错误（如 activity 不匹配）
                            # 回退到 activate_app
                            if self._is_session_dead_error(inner):
                                raise
                    self.driver.activate_app(package_name)  # type: ignore[attr-defined]
                    return True
                except Exception as e:
                    if attempt == 0 and self._is_session_dead_error(e):
                        logger.warning("[Appium] start_app 检测到会话失效，尝试重连后重试: %s", e)
                        if self._reconnect():
                            continue
                    logger.error("[Appium] start_app 失败: %s", e)
                    return False
        return False

    def back(self) -> bool:
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            try:
                # Android KEYCODE_BACK = 4
                if hasattr(self.driver, "press_keycode"):
                    self.driver.press_keycode(4)  # type: ignore[attr-defined]
                else:
                    self.driver.back()
                return True
            except Exception as e:
                logger.warning("[Appium] back(press_keycode) 失败，尝试 shell 兜底: %s", e)
                try:
                    self.driver.execute_script(
                        "mobile: shell",
                        {"command": "input", "args": ["keyevent", "4"]},
                    )
                    return True
                except Exception as e2:
                    logger.error("[Appium] back 失败: %s", e2)
                    return False

    def home(self) -> bool:
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            try:
                # Android KEYCODE_HOME = 3
                if hasattr(self.driver, "press_keycode"):
                    self.driver.press_keycode(3)  # type: ignore[attr-defined]
                else:
                    self.driver.execute_script(
                        "mobile: shell",
                        {"command": "input", "args": ["keyevent", "3"]},
                    )
                return True
            except Exception as e:
                logger.error("[Appium] home 失败: %s", e)
                return False

    def recent(self) -> bool:
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            try:
                # Android KEYCODE_APP_SWITCH = 187
                if hasattr(self.driver, "press_keycode"):
                    self.driver.press_keycode(187)  # type: ignore[attr-defined]
                else:
                    self.driver.execute_script(
                        "mobile: shell",
                        {"command": "input", "args": ["keyevent", "187"]},
                    )
                return True
            except Exception as e:
                logger.error("[Appium] recent 失败: %s", e)
                return False

    def _try_rebuild_session_on_crash(self, err: Exception) -> bool:
        """UiAutomator2 进程崩溃时，尝试用上次的连接参数重建 Appium session。

        Returns:
            True 重建成功，False 重建失败或非崩溃类错误
        """
        err_msg = str(err)
        if "instrumentation process is not running" not in err_msg and "probably crashed" not in err_msg:
            return False

        logger.warning("[Appium] 检测到 UiAutomator2 进程崩溃，尝试重建 session...")
        try:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
            if self._last_remote_url and self._last_caps:
                self.init_appium(self._last_remote_url, self._last_caps)
                logger.info("[Appium] session 重建成功")
                return True
            else:
                logger.error("[Appium] 无法重建 session: 缺少上次连接参数")
                return False
        except Exception as rebuild_err:
            logger.error("[Appium] session 重建失败: %s", rebuild_err)
            return False

    def snapshot(self, path: str, use_adb: bool = False) -> bool:
        """截取屏幕快照

        Args:
            path: 保存路径
            use_adb: True 时优先使用 adb 直连截图（更快），
                     失败时自动回退到 Appium 截图；
                     False 时走 Appium Server 截图（默认，向后兼容）
        """
        if use_adb:
            if self.adb_screenshot(path):
                return True
            logger.debug("[Appium] snapshot: adb_screenshot 失败，回退到 Appium 截图")
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            try:
                self.driver.get_screenshot_as_file(path)
                return True
            except Exception as e:
                if self._try_rebuild_session_on_crash(e):
                    try:
                        self.driver.get_screenshot_as_file(path)
                        return True
                    except Exception as retry_err:
                        logger.error("[Appium] snapshot 重试仍失败: %s", retry_err)
                logger.error("[Appium] snapshot 失败: %s", e)
                return False

    def adb_screenshot(self, path: str, timeout: float = 10.0) -> bool:
        """通过 adb exec-out screencap 直接截图，不经过 Appium Server。

        比 Appium snapshot 快 2-3 倍（~0.4-0.8s vs ~1-1.5s），
        因为避免了 HTTP round-trip 和 Base64 编解码。

        Args:
            path: 截图保存路径
            timeout: adb 命令超时秒数

        Returns:
            True 截图成功且文件非空，False 失败
        """
        import subprocess as sp
        udid = (self._last_caps.get("udid") or "").strip()
        if not udid:
            logger.warning("[Appium] adb_screenshot: udid 为空，无法执行 adb 截图")
            return False
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            proc = sp.run(
                ["adb", "-s", udid, "exec-out", "screencap", "-p"],
                stdout=sp.PIPE,
                stderr=sp.DEVNULL,
                timeout=timeout,
            )
            if proc.stdout and len(proc.stdout) > 0:
                with open(path, "wb") as f:
                    f.write(proc.stdout)
                return os.path.isfile(path) and os.path.getsize(path) > 0
            logger.warning("[Appium] adb_screenshot: adb 输出为空 (udid=%s)", udid)
        except sp.TimeoutExpired:
            logger.warning("[Appium] adb_screenshot: adb 命令超时 (%ss, udid=%s)", timeout, udid)
        except FileNotFoundError:
            logger.warning("[Appium] adb_screenshot: adb 命令不存在 (udid=%s)", udid)
        except Exception as e:
            logger.warning("[Appium] adb_screenshot 失败 (udid=%s): %s", udid, e)
        return False

    def get_udid(self) -> str:
        """返回当前 Appium 会话的设备 adb serial (udid)。"""
        return (self._last_caps.get("udid") or "").strip()

    def dump(self, path: str = "") -> str:
        """
        导出当前页面结构，返回与 webdriver / automator dump 一致的 DOM 树 JSON 格式。

        - 结构示例参考 temp.json：
          [
            {
              "@tag": "div",
              "@bounds": "[l,t][r,b]",
              "@text": "...",
              "children": [...]
            },
            ...
          ]

        :param path: 可选，写入文件路径；为空则自动生成临时 json 文件。
        :return: 最终写入的 json 文件路径。
        """
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            try:
                xml = self.driver.page_source or ""
            except Exception as e:
                logger.error("[Appium] dump(page_source) 失败: %s", e)
                xml = ""

            # 将 Appium page_source (XML) 转换为与 webdriver/automator dump 一致的 DOM 树结构
            dom_tree = []
            if xml:
                try:
                    import xml.etree.ElementTree as ET

                    root = ET.fromstring(xml)

                    def build_node(elem):
                        # Android UIAutomator XML 节点通常使用 node 标签，核心信息在属性中
                        cls = elem.get("class") or elem.tag
                        text = (elem.get("text") or (elem.text or "")).strip()
                        desc = elem.get("content-desc") or ""
                        res_id = elem.get("resource-id") or ""
                        bounds = elem.get("bounds") or ""

                        node: Dict[str, Any] = {}

                        # 与 web dump 对齐：用 @class 表达节点类型，而不是 @tag
                        if cls:
                            node["@class"] = cls
                        if bounds:
                            node["@bounds"] = bounds
                        if res_id:
                            node["@resource-id"] = res_id
                        if desc:
                            node["@desc"] = desc
                        if text:
                            node["@text"] = text

                        # 补充状态字段：即便为 false 也保留，便于后续分析"不可见/不可点"节点
                        state_attr_map = {
                            "clickable": "@clickable",
                            "enabled": "@enabled",
                            "displayed": "@displayed",
                            "visible-to-user": "@visible-to-user",
                            "focusable": "@focusable",
                            "focused": "@focused",
                            "selected": "@selected",
                            "checkable": "@checkable",
                            "checked": "@checked",
                            "scrollable": "@scrollable",
                            "long-clickable": "@long-clickable",
                            "password": "@password",
                        }
                        for raw_key, out_key in state_attr_map.items():
                            raw_val = elem.get(raw_key)
                            if raw_val is not None and raw_val != "":
                                node[out_key] = raw_val

                        children = []
                        for child in list(elem):
                            child_node = build_node(child)
                            if child_node:
                                children.append(child_node)
                        if children:
                            node["children"] = children

                        # 过滤掉完全空的节点
                        if not node:
                            return None
                        return node

                    # Android page_source 通常根为 <hierarchy>，其子节点为实际根节点
                    roots = list(root)
                    if not roots:
                        maybe = build_node(root)
                        if maybe:
                            dom_tree.append(maybe)
                    else:
                        for child in roots:
                            n = build_node(child)
                            if n:
                                dom_tree.append(n)
                except Exception as e:
                    logger.error("[Appium] dump 解析 XML 失败: %s", e)
                    dom_tree = []

            dom_json = json.dumps(dom_tree, ensure_ascii=False)

            # 若未指定 path，则生成临时 json 文件（与 webdriver_impl.dump 行为保持接近）
            if not path:
                with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as temp_file:
                    temp_file.write(dom_json)
                    temp_path = temp_file.name
                logger.info("Appium DOM 树已保存到临时文件: %s", temp_path)
                return temp_path

            # 若用户给出目录，自动在目录下生成文件
            try:
                if os.path.isdir(path) or path.endswith(os.sep):
                    fd, auto_path = tempfile.mkstemp(suffix=".json", prefix="appium_dump_", dir=path if os.path.isdir(path) else None)
                    os.close(fd)
                    path = auto_path
            except Exception:
                pass

            try:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(dom_json)
                return path
            except Exception as e:
                logger.error("[Appium] dump 写 JSON 文件失败: %s", e)
                return ""

    def dump_tree(self):
        dump_path = self.dump()
        if not dump_path:
            return []
        try:
            with open(dump_path, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            return []

    def execute_shell_command(self, shell: str) -> bool:
        if not self.driver:
            raise RuntimeError("Appium driver 尚未初始化")
        try:
            shell = (shell or "").strip()
            if not shell:
                return False
            parts = shell.split()
            command = parts[0]
            args = parts[1:] if len(parts) > 1 else []
            self.driver.execute_script("mobile: shell", {"command": command, "args": args})
            return True
        except Exception as e:
            msg = str(e)
            # Appium 3 默认禁用 adb_shell，自动回退到本机 adb shell，避免脚本失败。
            if "adb_shell" in msg or "Potentially insecure feature" in msg:
                try:
                    shell = (shell or "").strip()
                    argv = shlex.split(shell)
                    if not argv:
                        return False
                    adb_cmd = ["adb"]
                    udid = (self._last_caps.get("udid") or "").strip()
                    device_name = (self._last_caps.get("deviceName") or "").strip()
                    serial = udid or device_name
                    # deviceName 可能是通用名（如 Android Emulator），这类值不作为 -s 传入
                    if serial and " " not in serial and serial.lower() not in {"androidemulator", "android_emulator"}:
                        adb_cmd.extend(["-s", serial])
                    adb_cmd.extend(["shell", *argv])
                    result = subprocess.run(
                        adb_cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        timeout=20,
                    )
                    if result.returncode == 0:
                        return True
                    logger.error("[Appium] execute_shell_command adb fallback failed: %s", result.stdout)
                    return False
                except Exception as e2:
                    logger.error("[Appium] execute_shell_command adb fallback error: %s", e2)
                    return False
            logger.error("[Appium] execute_shell_command 失败: %s", e)
            return False

    def send_keyboard(self, key_text: str):
        if not self.driver:
            raise RuntimeError("Appium driver 尚未初始化")
        try:
            self.driver.execute_script("mobile: type", {"text": key_text})
            return True
        except Exception:
            try:
                self.driver.switch_to.active_element.send_keys(key_text)
                return True
            except Exception as e:
                logger.error("[Appium] send_keyboard 失败: %s", e)
                return False

    def save_element_screenshot(self, selector: BySelector, save_path: str, timeout: float) -> bool:
        target = self._find_element_by_selector(selector, timeout)
        if target is None:
            return False
        try:
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            if target.screenshot(save_path):
                return True
        except Exception:
            pass
        try:
            import cv2

            fd, full_path = tempfile.mkstemp(suffix=".png", prefix="appium_full_")
            os.close(fd)
            if not self.driver.get_screenshot_as_file(full_path):
                return False
            bounds = target.get_attribute("bounds") or ""
            m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
            if not m:
                os.unlink(full_path)
                return False
            l, t, r, b = map(int, m.groups())
            img = cv2.imread(full_path)
            if img is None:
                os.unlink(full_path)
                return False
            h, w = img.shape[:2]
            l, r = max(0, min(l, w)), max(0, min(r, w))
            t, b = max(0, min(t, h)), max(0, min(b, h))
            if r <= l or b <= t:
                os.unlink(full_path)
                return False
            ok = bool(cv2.imwrite(save_path, img[t:b, l:r]))
            os.unlink(full_path)
            return ok
        except Exception as e:
            logger.error("[Appium] save_element_screenshot 失败: %s", e)
            return False

    # ---------- 屏幕信息 ----------
    def get_display_width(self) -> int:
        """获取屏幕宽度，遇到会话失效/Instrumentation 崩溃时自动重连重试。"""
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            for attempt in range(2):
                try:
                    size = self.driver.get_window_size()
                    return int(size.get("width", 0))
                except Exception as e:
                    if attempt == 0 and self._is_session_dead_error(e):
                        logger.warning("[Appium] get_display_width 检测到会话失效/Instrumentation 崩溃，尝试重连后重试: %s", e)
                        if self._reconnect():
                            continue
                    raise

    def get_display_height(self) -> int:
        """获取屏幕高度，遇到会话失效/Instrumentation 崩溃时自动重连重试。"""
        with self._lock:
            if not self.driver:
                raise RuntimeError("Appium driver 尚未初始化")
            for attempt in range(2):
                try:
                    size = self.driver.get_window_size()
                    return int(size.get("height", 0))
                except Exception as e:
                    if attempt == 0 and self._is_session_dead_error(e):
                        logger.warning("[Appium] get_display_height 检测到会话失效/Instrumentation 崩溃，尝试重连后重试: %s", e)
                        if self._reconnect():
                            continue
                    raise

    def find_selector_by_ocr(self, text, use_adb: bool = True, screenshot_path: str = ""):
        """
        通过截图 + PC OCR 查找文本，返回与 webdriver OCR 一致的数据格式：
        [{"text": "...", "rect": {"left":x1,"top":y1,"right":x2,"bottom":y2}}, ...]

        Args:
            text: 要查找的文本
            use_adb: True 时优先使用 adb 直连截图（更快），失败回退 Appium；
                     默认 True，因为 OCR 场景对截图速度敏感且不需要 Appium 特殊处理
            screenshot_path: 截图保存路径。为空时使用临时文件（OCR 后自动删除）；
                             非空时截图保存到此路径且 OCR 后不删除，供调用方复用（如识别接口）。
                             设置此参数可避免重复截图，一次截图同时用于 OCR 和后续识别。
        """
        temp_file_path = None
        ocr_image_path = None  # 实际用于 OCR 的图片路径
        try:
            if text is None:
                text = ""
            if not isinstance(text, str):
                text = str(text)

            try:
                from auto_engine_client.execute.execute_script_mode import OcrSelectorModel
            except Exception as e:
                logger.error("[Appium] 导入 OcrSelectorModel 失败: %s", e)
                return None

            try:
                pattern = re.compile(f".*{re.escape(text)}.*")
            except Exception as e:
                logger.error("[Appium] OCR 正则编译失败: %s", e)
                return None

            # 确定截图保存路径：调用方指定 → 直接用；否则 → 临时文件（OCR 后删除）
            if screenshot_path:
                ocr_image_path = screenshot_path
                # 确保目录存在
                parent = os.path.dirname(screenshot_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
            else:
                try:
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
                        temp_file_path = temp_file.name
                except Exception as e:
                    logger.error("[Appium] 创建 OCR 临时截图文件失败: %s", e)
                    return None
                ocr_image_path = temp_file_path

            # 截图
            if not self.snapshot(ocr_image_path, use_adb=use_adb):
                logger.warning("[Appium] OCR 前截图失败")
                return None

            if not os.path.exists(ocr_image_path):
                logger.warning("[Appium] OCR 前截图文件不存在: %s", ocr_image_path)
                return None

            file_size = os.path.getsize(ocr_image_path)
            if file_size > 100 * 1024 * 1024:
                logger.warning("[Appium] OCR 图片过大，跳过处理: %s bytes", file_size)
                return None

            # 采用与 webdriver 近似的动态参数
            if file_size > 10 * 1024 * 1024:
                chunk_height, max_workers = 512, 1
            elif file_size > 5 * 1024 * 1024:
                chunk_height, max_workers = 512, 2
            elif file_size > 2 * 1024 * 1024:
                chunk_height, max_workers = 768, 2
            else:
                chunk_height, max_workers = 1024, 3

            final_results = process_long_image_with_rapidocr(
                ocr_image_path,
                chunk_height=chunk_height,
                overlap=50,
                max_workers=max_workers,
            )
            if not isinstance(final_results, (list, tuple)):
                return None

            ret = []
            for result in final_results:
                if not isinstance(result, dict):
                    continue
                ocr_text = result.get("text", "")
                rect = result.get("rect")
                if not isinstance(rect, (tuple, list)) or len(rect) != 4:
                    continue
                x, y, w, h = rect
                if not all(isinstance(v, (int, float)) for v in [x, y, w, h]):
                    continue
                if pattern.match(str(ocr_text)):
                    ocr_model = OcrSelectorModel(str(ocr_text), (x, y, x + w, y + h))
                    ret.append(ocr_model.__dict__)
            return ret
        except Exception as e:
            logger.error("[Appium] find_selector_by_ocr 失败: %s", e)
            return None
        finally:
            # 只清理临时文件；screenshot_path 指定的文件由调用方管理，不删除
            try:
                if temp_file_path and os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
            except Exception:
                pass

    # ---------- 内部工具 ----------
    def _extract_selector_fields(self, selector: BySelector):
        data = selector.__dict__
        m_index = data.get("mIndex")
        if m_index is None:
            m_index = data.get("index")
        if m_index is None:
            m_index = 0
        return {
            "m_index": m_index,
            "m_xpath": data.get("mXpath") or data.get("xpath"),
            "m_res": data.get("mRes") or data.get("res"),
            "m_text": data.get("mText") or data.get("text"),
            "m_desc": data.get("mDesc") or data.get("desc") or data.get("contentDescription"),
            "m_clazz": data.get("mClazz") or data.get("clazz") or data.get("className"),
            "m_tag": data.get("mTag") or data.get("tag"),
        }

    def _find_elements_by_selector_once(self, fields: Dict[str, Any]):
        if not self.driver:
            return []

        m_xpath = fields["m_xpath"]
        m_res = fields["m_res"]
        m_text = fields["m_text"]
        m_desc = fields["m_desc"]
        m_clazz = fields["m_clazz"]
        m_tag = fields["m_tag"]

        # 1) xpath
        if isinstance(m_xpath, str) and m_xpath.strip():
            return self.driver.find_elements(By.XPATH, m_xpath)

        xparts = []
        # 2) res
        if isinstance(m_res, str) and m_res.strip():
            xparts.append(f"(@resource-id='{m_res}' or contains(@resource-id, '{m_res}'))")
        # 3) text
        if isinstance(m_text, str) and m_text.strip():
            safe_text = m_text.replace("'", "\\'")
            xparts.append(f"(@text='{safe_text}' or contains(@text, '{safe_text}') or contains(normalize-space(.), '{safe_text}'))")
        # 4) desc
        if isinstance(m_desc, str) and m_desc.strip():
            safe_desc = m_desc.replace("'", "\\'")
            xparts.append(f"(@content-desc='{safe_desc}' or contains(@content-desc, '{safe_desc}'))")
        # 5) class
        if isinstance(m_clazz, str) and m_clazz.strip():
            safe_clazz = m_clazz.replace("'", "\\'")
            xparts.append(f"(@class='{safe_clazz}' or contains(@class, '{safe_clazz}'))")
        # 6) tag
        if isinstance(m_tag, str) and m_tag.strip():
            safe_tag = m_tag.replace("'", "\\'")
            xparts.append(f"(name()='{safe_tag}' or contains(name(), '{safe_tag}'))")

        if xparts:
            xpath = "//*[" + " and ".join(xparts) + "]"
            elements = self.driver.find_elements(By.XPATH, xpath)
        else:
            elements = []

        # 7) 正则文本 / desc 过滤
        if isinstance(m_text, Pattern):
            if not elements:
                elements = self.driver.find_elements(By.XPATH, "//*[@text or normalize-space(.)!='']")
            elements = [el for el in elements if m_text.search(el.text or "")]
        if isinstance(m_desc, Pattern):
            if not elements:
                elements = self.driver.find_elements(By.XPATH, "//*[@content-desc]")
            elements = [el for el in elements if m_desc.search(el.get_attribute("contentDescription") or "")]
        if isinstance(m_clazz, Pattern):
            if not elements:
                elements = self.driver.find_elements(By.XPATH, "//*[@class]")
            elements = [el for el in elements if m_clazz.search(el.get_attribute("className") or "")]
        if isinstance(m_tag, Pattern):
            if not elements:
                elements = self.driver.find_elements(By.XPATH, "//*")
            elements = [el for el in elements if m_tag.search(el.tag_name or "")]

        # 8) content-desc 精确匹配优先走 accessibility id（在新客户端上更稳定）
        if not elements and isinstance(m_desc, str) and m_desc.strip():
            try:
                if AppiumBy is not None:
                    elements = self.driver.find_elements(AppiumBy.ACCESSIBILITY_ID, m_desc)  # type: ignore[arg-type]
            except Exception:
                elements = []

        return elements or []

    def _find_objects_by_selector(self, selector: BySelector, timeout: float):
        if not self.driver:
            return []
        fields = self._extract_selector_fields(selector)
        end_time = time.time() + timeout
        last_error = None

        while time.time() < end_time:
            try:
                elements = self._find_elements_by_selector_once(fields)
                if elements:
                    return elements
            except Exception as e:
                last_error = e
            time.sleep(0.2)

        if last_error:
            logger.debug("[Appium] _find_objects_by_selector 超时，最后一次错误: %s", last_error)
        return []

    def _find_element_by_selector(self, selector: BySelector, timeout: float):
        elements = self._find_objects_by_selector(selector, timeout)
        if not elements:
            return None
        fields = self._extract_selector_fields(selector)
        m_index = fields["m_index"]
        if isinstance(m_index, int) and 0 <= m_index < len(elements):
            return elements[m_index]
        return elements[0]

