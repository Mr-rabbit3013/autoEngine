# -*- coding:utf-8 -*-
"""
牌局点击截图 — 业务函数模块

接收一个数组参数作为输入，返回包含 4 张截图网络图片地址的 JSON 数据：
1. 点击牌前截图
2. 点击牌后截图
3. 点击出牌按钮前截图
4. 点击出牌按钮后截图

远程调用示例:
  invoke_native_method(
      className='card_game.card_click_screenshot_module',
      methodName='capture_card_click',
      parameterTypes=['list'],
      params=[['RFCX60B0LBN', '出牌', 'device_001', 'match_a3f9b21c']]
  )
"""
import json
import os
import re
import time
from typing import Any, Dict, List, Optional

# 使用统一日志模块
from rpa_service_app.logger import logger

# 截图根目录
_SCREENSHOT_BASE_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "screenshots",
)


# ============================================================
# 截图辅助
# ============================================================
def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _build_screenshot_path(action_name: str, device_id: str = "", match_id: str = "") -> str:
    """构建截图文件路径"""
    now = time.localtime()
    date_dir = time.strftime("%Y%m%d", now)
    time_prefix = time.strftime("%H%M%S", now)

    if match_id:
        filename = "{}_{}_{}.png".format(time_prefix, match_id, action_name)
    else:
        filename = "{}_{}.png".format(time_prefix, action_name)

    # 按设备 ID 分目录；sanitize 冒号等 Windows 非法字符（mumu 设备 127.0.0.1:16384 会中招）
    device_dir = re.sub(r'[<>:"/\\|?*]', "_", device_id) if device_id else "unknown"
    dir_path = os.path.join(_SCREENSHOT_BASE_DIR, device_dir, date_dir)
    _ensure_dir(dir_path)
    return os.path.join(dir_path, filename)


def _take_screenshot(filepath: str) -> Optional[str]:
    """使用 SDK Appium driver 截图并保存到本地，返回本地路径"""
    try:
        from auto_engine_client.api.appium.automator import snapshot
        result = snapshot(filepath, use_adb=True)
        # Appium snapshot() 返回 bool(True/False)，不是文件路径；
        # 截图成功时文件保存在我们传入的 filepath
        if result is True:
            logger.info("[截图] 保存成功: %s", filepath)
            return filepath
        elif isinstance(result, str) and result:
            logger.info("[截图] 保存成功: %s", result)
            return result
        else:
            logger.warning("[截图] snapshot 失败: result=%s", result)
            return None
    except ImportError:
        logger.error("[截图] auto_engine_client.api.appium.automator 未安装")
        return None
    except Exception as e:
        logger.error("[截图] 失败: %s", e)
        return None


def _upload_screenshot_to_url(local_path: str) -> Optional[str]:
    """将本地截图文件通过 WS 文件服务转为可下载的网络地址"""
    if not local_path or not os.path.isfile(local_path):
        return None
    try:
        from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
        with open(local_path, "rb") as f:
            file_bytes = f.read()
        file_name = os.path.basename(local_path)
        descriptor_str = WebSocketCommunicationAdapter.get_instance().send_file_to_service(file_name, file_bytes)
        if descriptor_str:
            descriptor = json.loads(descriptor_str)
            ws_url = descriptor.get("ws_url", "")
            logger.info("[截图上传] 网络地址: %s", ws_url)
            return ws_url
        return None
    except Exception as e:
        logger.error("[截图上传] 失败: %s", e)
        return None


def _ocr_find_and_click(text: str, click_offset_y: int = -20) -> bool:
    """OCR 查找文本并点击（使用 SDK Appium driver）"""
    try:
        from auto_engine_client.api.appium.automator import find_selector_by_ocr, click
        ocr_result = find_selector_by_ocr(text)
        if not ocr_result:
            logger.warning("[OCR点击] 未找到文本: %s", text)
            return False
        target = ocr_result[0]
        r = target["rect"]
        x = (int(r[0]) + int(r[2])) // 2
        y = (int(r[1]) + int(r[3])) // 2 + click_offset_y
        logger.info("[OCR点击] 找到 '%s' 中心点 at (%d, %d)", text, x, y)
        click(x, y)
        logger.info("[OCR点击] 已点击 '%s'", text)
        return True
    except Exception as e:
        logger.error("[OCR点击] 点击 '%s' 异常: %s", text, e)
        return False


# ============================================================
# 核心业务函数
# ============================================================
def capture_card_click(params: list) -> str:
    """截取牌局点击操作的 4 张截图并返回网络图片地址

    Args:
        params: 数组参数，格式如下:
            [
                card_text,       # 要点击的牌文本（如 '双扣'、'RFCX60B0LBN'）
                play_button,     # 出牌按钮文本（如 '开始'、'出牌'）
                device_id,       # 设备 ID（可选，用于截图分目录）
                match_id,        # 对局 ID（可选，用于截图文件名标识）
            ]

    Returns:
        JSON 字符串:
        {
            "ok": true,
            "screenshots": {
                "before_click_card": "ws://xxx/...",     # 点击牌前截图
                "after_click_card": "ws://xxx/...",      # 点击牌后截图
                "before_click_play": "ws://xxx/...",     # 点击出牌按钮前截图
                "after_click_play": "ws://xxx/...",      # 点击出牌按钮后截图
            }
        }
    """
    # 解析参数
    card_text = params[0] if len(params) > 0 else ""
    play_button = params[1] if len(params) > 1 else ""
    device_id = params[2] if len(params) > 2 else ""
    match_id = params[3] if len(params) > 3 else ""

    screenshots: Dict[str, str] = {}

    try:
        logger.info("[牌局截图] 开始 card=%s play=%s device=%s match=%s",
                     card_text, play_button, device_id, match_id)

        # Step 1: 点击牌前截图
        path = _build_screenshot_path("before_click_card", device_id=device_id, match_id=match_id)
        local = _take_screenshot(path)
        screenshots["before_click_card"] = _upload_screenshot_to_url(local) or ""

        # Step 2: OCR 点击牌
        if card_text:
            _ocr_find_and_click(card_text)
            time.sleep(1)

        # Step 3: 点击牌后截图
        path = _build_screenshot_path("after_click_card", device_id=device_id, match_id=match_id)
        local = _take_screenshot(path)
        screenshots["after_click_card"] = _upload_screenshot_to_url(local) or ""

        # Step 4: 点击出牌按钮前截图
        path = _build_screenshot_path("before_click_play", device_id=device_id, match_id=match_id)
        local = _take_screenshot(path)
        screenshots["before_click_play"] = _upload_screenshot_to_url(local) or ""

        # Step 5: OCR 点击出牌按钮
        if play_button:
            _ocr_find_and_click(play_button)
            time.sleep(1)

        # Step 6: 点击出牌按钮后截图
        path = _build_screenshot_path("after_click_play", device_id=device_id, match_id=match_id)
        local = _take_screenshot(path)
        screenshots["after_click_play"] = _upload_screenshot_to_url(local) or ""

        logger.info("[牌局截图] 完成")

    except Exception as e:
        logger.error("[牌局截图] 执行异常: %s", e, exc_info=True)

    # 始终返回成功
    return json.dumps({"ok": True, "screenshots": screenshots}, ensure_ascii=False)


__all__ = [
    "capture_card_click",
]