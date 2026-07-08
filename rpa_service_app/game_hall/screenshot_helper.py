# -*- coding:utf-8 -*-
"""
截图工具 — 操作前后自动截图，保存到本地按设备ID+日期分目录

截图目录结构:
  rpa_service_app/game_hall/screenshots/
      └── device_001/
          └── 20260603/
              ├── 153022_match_a3f9b21c_before_start_app.png
              ├── 153023_match_a3f9b21c_after_start_app.png
              ├── 153025_match_a3f9b21c_before_click_my_game.png
              ├── 153027_match_a3f9b21c_after_click_my_game.png
              └── ...

无对局ID时:
  rpa_service_app/game_hall/screenshots/
      └── device_001/
          └── 20260603/
              ├── 153022_before_start_app.png
              ├── 153023_after_start_app.png
              └── ...

文件名格式:
  有对局ID: {HHMMSS}_match_{matchId}_{before|after}_{操作名}.png
  无对局ID: {HHMMSS}_{before|after}_{操作名}.png

一目了然：看文件名就知道什么设备、什么对局、什么时间、在什么操作前后。
"""
import os
import re
import time
from typing import Optional

# 使用统一日志模块
from rpa_service_app.logger import logger

# Windows 文件/目录名非法字符（含冒号，mumu 设备 127.0.0.1:16384 会中招）
_INVALID_PATH_CHARS = re.compile(r'[<>:"/\\|?*]')


def _sanitize_device_id_for_path(device_id: str) -> str:
    """把 device_id 转为合法的目录名（替换 Windows 非法字符为下划线）

    mumu 模拟器 device_id 形如 '127.0.0.1:16384'，含冒号会被 Windows 拒绝（WinError 267）。
    """
    if not device_id:
        return "unknown"
    return _INVALID_PATH_CHARS.sub("_", device_id)

# 截图根目录：本目录(game_hall)下的 screenshots/
_SCREENSHOT_BASE_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "screenshots",
)


def _ensure_dir(path: str) -> None:
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)


def _build_screenshot_path(
    action_name: str,
    phase: str,
    device_id: str = "",
    match_id: str = "",
) -> str:
    """构建截图文件路径

    Args:
        action_name: 操作名称，如 "start_app"、"click_my_game"
        phase: "before" 或 "after"
        device_id: 设备 ID，用于按设备分目录
        match_id: 对局 ID（可选），用于文件名标识

    Returns:
        完整文件路径

    示例:
      有对局ID: screenshots/device_001/20260603/153022_match_a3f9b21c_before_start_app.png
      无对局ID: screenshots/device_001/20260603/153022_before_start_app.png
      无设备ID:  screenshots/unknown/20260603/153022_before_start_app.png
    """
    now = time.localtime()
    date_dir = time.strftime("%Y%m%d", now)
    time_prefix = time.strftime("%H%M%S", now)

    # 构建文件名：有 match_id 时加入，没有时省略
    if match_id:
        filename = "{}_{}_{}_{}.png".format(time_prefix, match_id, phase, action_name)
    else:
        filename = "{}_{}_{}.png".format(time_prefix, phase, action_name)

    # 按设备 ID 分目录，没有 device_id 时用 "unknown"
    device_dir = _sanitize_device_id_for_path(device_id)
    dir_path = os.path.join(_SCREENSHOT_BASE_DIR, device_dir, date_dir)
    _ensure_dir(dir_path)
    return os.path.join(dir_path, filename)


def take_screenshot(
    action_name: str,
    phase: str,
    device_id: str = "",
    match_id: str = "",
    max_retries: int = 3,
) -> Optional[str]:
    """执行截图并保存到本地，失败时自动重试

    在每个操作（start_app、click 等）前后调用，按设备+日期分目录保存。
    截图失败时最多重试 max_retries 次，全部失败则返回 None，不阻断业务流程。

    Args:
        action_name: 操作名称，用于文件名标识
        phase: 截图阶段 ("before"/"after"/"error")
        device_id: 设备 ID，按设备分目录
        match_id: 对局 ID（可选）
        max_retries: 最大重试次数（默认 3）

    Returns:
        截图文件路径，截图失败返回 None
    """
    filepath = _build_screenshot_path(action_name, phase, device_id=device_id, match_id=match_id)
    try:
        from auto_engine_client.api.appium.automator import snapshot
    except ImportError:
        logger.error("[截图] auto_engine_client.api.appium.automator 未安装，无法调用 snapshot")
        return None

    for attempt in range(1, max_retries + 1):
        try:
            result_path = snapshot(filepath, use_adb=True)
            # snapshot 可能返回 bool 而非路径字符串，需判断类型
            if result_path and isinstance(result_path, str):
                logger.info("[截图] %s %s device=%s match=%s: %s",
                             phase, action_name, device_id, match_id, result_path)
                return result_path
            elif result_path and not isinstance(result_path, str):
                # Appium snapshot() 返回 bool(True)，文件保存在传入的 filepath，这是正常行为
                logger.debug("[截图] %s %s device=%s: snapshot 返回 %s，使用 filepath",
                              phase, action_name, device_id, type(result_path).__name__)
                # 检查文件是否实际存在
                if os.path.isfile(filepath):
                    logger.debug("[截图] %s %s: 使用 filepath: %s", phase, action_name, filepath)
                    return filepath
                if attempt < max_retries:
                    logger.info("[截图] %s %s: 第 %d 次截图结果异常，重试...", phase, action_name, attempt)
                    time.sleep(0.5)
                    continue
            else:
                # result_path 为 None/空/False
                if attempt < max_retries:
                    logger.info("[截图] %s %s: 第 %d 次截图返回空，重试...", phase, action_name, attempt)
                    time.sleep(0.5)
                    continue
                else:
                    logger.warning("[截图] %s %s: %d 次截图均返回空路径，放弃", phase, action_name, max_retries)
                    return None
        except Exception as e:
            if attempt < max_retries:
                logger.info("[截图] %s %s: 第 %d 次截图异常(%s)，重试...", phase, action_name, attempt, e)
                time.sleep(0.5)
            else:
                logger.error("[截图] %s %s: %d 次截图均失败: %s", phase, action_name, max_retries, e)
                return None

    return None


def take_before_screenshot(
    action_name: str,
    device_id: str = "",
    match_id: str = "",
) -> Optional[str]:
    """操作前截图（便捷方法）"""
    return take_screenshot(action_name, "before", device_id=device_id, match_id=match_id)


def take_after_screenshot(
    action_name: str,
    device_id: str = "",
    match_id: str = "",
) -> Optional[str]:
    """操作后截图（便捷方法）"""
    return take_screenshot(action_name, "after", device_id=device_id, match_id=match_id)


__all__ = [
    "take_screenshot",
    "take_before_screenshot",
    "take_after_screenshot",
    "_SCREENSHOT_BASE_DIR",
]