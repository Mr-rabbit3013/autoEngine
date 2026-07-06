# -*- coding:utf-8 -*-
"""
棋牌游戏大厅入口 — 业务函数模块

启动手机 app (package_name 从 rpa_service_config.json 读取)，
通过 OCR 识别并点击
"我的游戏" → "开始玩"，进入棋牌游戏对局。

每个状态变化操作（start_app、click）前后自动截图保存到本地，
截图按设备ID分目录，文件名包含对局ID（可选）。

远程调用示例:
  invoke_native_method(
      className='game_hall.game_entry_module',
      methodName='enter_game_hall',
      parameterTypes=['str', 'str'],
      params=['device_001', 'match_a3f9b21c']
  )
"""
import json
import os
import time
import logging
import contextvars
from typing import Any, Dict, List, Optional

# 使用统一日志模块
from rpa_service_app.logger import logger


# ============================================================
# 设备 ID 日志注入（contextvars + Filter）
# 在带 device_id 的方法入口调用 _set_device_id(device_id)，
# 该次调用（含子调用）的所有日志自动带 [device=xxx] 前缀。
# ============================================================
_device_id_var = contextvars.ContextVar("game_entry_device_id", default="")


class _DeviceIdLogFilter(logging.Filter):
    """把当前 contextvar 中的 device_id 以 [device=xxx] 前缀注入每条日志消息"""

    def filter(self, record):
        did = _device_id_var.get("")
        if did and not getattr(record, "_device_pfx_done", False):
            record.msg = "[device=%s] %s" % (did, record.msg)
            record._device_pfx_done = True
        return True


# 模块级只挂一次 filter
if not any(isinstance(f, _DeviceIdLogFilter) for f in logger.filters):
    logger.addFilter(_DeviceIdLogFilter())


def _set_device_id(device_id: str) -> None:
    """设置当前上下文的 device_id（供日志注入）"""
    _device_id_var.set(str(device_id or ""))


from rpa_service_app.game_hall.screenshot_helper import (
    take_before_screenshot,
    take_after_screenshot,
    take_screenshot,
    _SCREENSHOT_BASE_DIR,
)

# ============================================================
# 感知事件类型 (resId 枚举)
# ============================================================
EVENT_GAME_TURN_START = "EVENT_GAME_TURN_START"           # 轮到我出牌
EVENT_GAME_RECOGNITION_ERROR = "EVENT_GAME_RECOGNITION_ERROR"  # 识别接口异常
EVENT_GAME_OVER = "EVENT_GAME_OVER"                       # 牌局结束
EVENT_GAME_HOSTED = "EVENT_GAME_HOSTED"                   # 托管状态（检测到"点击取消托管"）
EVENT_GAME_DISCONNECTED = "EVENT_GAME_DISCONNECTED"     # 服务连接断开（检测到"服务连接断开"，自动点"确定"）
EVENT_GAME_ENTER_FAILED = "EVENT_GAME_ENTER_FAILED"     # 进入游戏失败（检测到"进入游戏失败"，自动点"确定"）

# ============================================================
# 动作类型枚举
# ============================================================
ACTION_PLAY = "play"       # 出牌动作
ACTION_PASS = "pass"       # 不出/过牌动作

# ============================================================
# 错误码汇总表
# ============================================================
# | 错误码 | 阶段 | 说明 |
# |--------|------|------|
# | 1001 | 阶段1 | 启动应用失败 |
# | 1002 | 阶段1 | 未找到或点击"我的游��"失败 |
# | 1003 | 阶段1 | 未找到或点击"开始玩"失败 |
# | 1004 | 阶段1 | 未找到或点击"经典场"失败 |
# | 1999 | 阶段1 | 进入游戏执行异常 |
# | 2001 | - | 关闭应用失败 |
# | 2999 | - | 关闭游戏执行异常 |
# | 3001 | - | 未找到或点击"菜单"失败 |
# | 3002 | - | 未找到或点击"托管"失败 |
# | 3999 | - | 开启托管执行异常 |
# | 4999 | 阶段2 | bid_landlord 执行异常 |
# | 5001 | 阶段2 | 找到"继续游戏"但点击失败 |
# | 5002 | 阶段2 | 找到"快速开始"但点击失败 |
# | 5003 | 阶段2 | 找到"准备"但点击失败 |
# | 5004 | 阶段2 | 未找到"继续游戏"/"快速开始"/"准备" |
# | 5999 | 阶段2 | start_next_round 执行异常 |
# | 6999 | 阶段2 | ready_game 执行异常 |
# | 8001 | 阶段4 | action_payload JSON 解析失败 |
# | 8002 | 阶段4 | 未知动作类型（不支持 play/pass） |
# | 8101 | 阶段4 | 未找到"不出"/"不叫"/"不抢"按钮 |
# | 8199 | 阶段4 | _pass_turn 执行异常 |
# | 8201 | 阶段4 | 出牌动作缺少 cards 参数 |
# | 8202 | 阶段4 | 手牌坐标为空（未设置手牌或定位器参数） |
# | 8203 | 阶段4 | Appium driver 未安装，无法执行坐标点击 |
# | 8204 | 阶段4 | 未找到"出牌"按钮 |
# | 8205 | 阶段4 | 出牌失败：点击后"出牌"按钮仍存在（牌型不合理） |
# | 8206 | 阶段4 | 出牌验证失败（识别结果与意图不一致） |
# | 8299 | 阶段4 | _play_cards 执行异常 |

def _success_response(data: Any = None, message: str = "ok") -> str:
    """构造成功响应 JSON"""
    return json.dumps({
        "code": 0,
        "message": message,
        "data": data,
    }, ensure_ascii=False)


def _error_response(code: int, message: str, data: Any = None) -> str:
    """构造失败响应 JSON"""
    return json.dumps({
        "code": code,
        "message": message,
        "data": data,
    }, ensure_ascii=False)


def _load_file_server_url() -> str:
    """从 rpa_service_config.json 读取 screenshot_file_server_url"""
    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return ""
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        url = data.get("screenshot_file_server_url", "").strip()
        return url
    except Exception as e:
        logger.error("[配置] 读取 screenshot_file_server_url 失败: %s", e)
        return ""


def _local_path_to_url(local_path: str) -> Optional[str]:
    """将本地截图绝对路径转换为文件服务器 URL

    local_path: 如 C:\\...\\game_hall\\screenshots\\R28M701VJTJ\\20260610\\xxx.png
    返回:      如 http://192.168.58.27:8000/R28M701VJTJ/20260610/xxx.png
    """
    if not local_path or not isinstance(local_path, str):
        return None
    file_server_url = _load_file_server_url()
    if not file_server_url:
        return None
    try:
        # 统一用 / 分隔方便比较
        normalized_path = local_path.replace("\\", "/")
        normalized_base = _SCREENSHOT_BASE_DIR.replace("\\", "/").rstrip("/")
        if normalized_path.startswith(normalized_base + "/"):
            relative = normalized_path[len(normalized_base) + 1:]
            return file_server_url.rstrip("/") + "/" + relative
        logger.warning("[异常截图] 无法从路径中提取相对路径: %s", local_path)
        return None
    except Exception as e:
        logger.error("[异常截图] 路径转换失败: %s", e)
        return None


def _take_error_screenshot(
    action_name: str,
    device_id: str = "",
    match_id: str = "",
) -> Optional[str]:
    """异常时截图并返回文件服务器 URL

    在每个 return _error_response 前调用，截取当前屏幕状态，
    将本地路径转换为文件服务器 URL 供远程查看。

    Args:
        action_name: 操作名称，用于截图文件名标识
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        文件服务器 URL，截图或转换失败时返回 None
    """
    local_path = take_screenshot(action_name, "error", device_id=device_id, match_id=match_id)
    url = _local_path_to_url(local_path)
    if url:
        logger.info("[异常截图] %s device=%s: %s", action_name, device_id, url)
    else:
        logger.warning("[异常截图] %s device=%s: 截图或路径转换失败", action_name, device_id)
    return url


# 配置文件路径
_RPA_SERVICE_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "rpa_service_config.json",
)


def _load_config_bool(key: str, default: bool = False) -> bool:
    """从 rpa_service_config.json 读取布尔配置项

    Args:
        key: 配置键名
        default: 配置缺失时的默认值

    Returns:
        配置值（布尔），读取失败返回 default
    """
    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return default
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        val = data.get(key, default)
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.strip().lower() in ("true", "1", "yes", "on")
        return default
    except Exception as e:
        logger.error("[配置] 读取 %s 失败: %s", key, e)
        return default


# ============================================================
# 进入游戏按钮坐标记忆（按设备 ID 持久化到 rpa_service_config.json）
# ============================================================
# enter_game_hall 流程需要点击的按钮文本（顺序即点击顺序）
ENTER_GAME_BUTTONS = ["我的游戏", "开始玩", "经典场", "rpa测试"]
# config 文件中存储坐标的字段名，结构:
# "enter_game_coords": {
#     "<device_id>": {
#         "我的游戏": {"x": 100, "y": 200},
#         "开始玩":   {"x": ..., "y": ...},
#         "经典场":   {"x": ..., "y": ...},
#         "rpa测试":  {"x": ..., "y": ...},
#     }
# }
_ENTER_GAME_COORDS_KEY = "enter_game_coords"


def _load_enter_game_coords(device_id: str) -> dict:
    """读取该设备在 enter_game_hall 流程中记忆的按钮坐标

    Returns:
        {button_text: {"x": int, "y": int}}，无记录返回空 dict
    """
    _set_device_id(device_id)
    if not device_id or not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return {}
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        all_coords = data.get(_ENTER_GAME_COORDS_KEY, {})
        if not isinstance(all_coords, dict):
            return {}
        coords = all_coords.get(device_id, {})
        return coords if isinstance(coords, dict) else {}
    except Exception as e:
        logger.warning("[进入游戏] 读取坐标记忆失败: %s", e)
        return {}


def _save_enter_game_coords(device_id: str, coords: dict) -> None:
    """保存该设备在 enter_game_hall 流程中识别到的按钮坐标到 config

    Args:
        device_id: 设备 ID
        coords: {button_text: {"x": int, "y": int}}
    """
    _set_device_id(device_id)
    if not device_id or not coords:
        return
    try:
        data = {}
        if os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
            with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        if not isinstance(data, dict):
            data = {}
        all_coords = data.get(_ENTER_GAME_COORDS_KEY, {})
        if not isinstance(all_coords, dict):
            all_coords = {}
        all_coords[device_id] = coords
        data[_ENTER_GAME_COORDS_KEY] = all_coords
        with open(_RPA_SERVICE_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("[进入游戏] 已保存按钮坐标记忆 device_id=%s coords=%s", device_id, coords)
    except Exception as e:
        logger.warning("[进入游戏] 保存坐标记忆失败: %s", e)


def _has_full_enter_game_coords(memos: dict) -> bool:
    """判断记忆坐标是否覆盖了 enter_game_hall 所需的全部按钮"""
    if not memos:
        return False
    for btn in ENTER_GAME_BUTTONS:
        coord = memos.get(btn)
        if not coord or "x" not in coord or "y" not in coord:
            return False
    return True


# 弹窗关闭按钮模板图片路径
_POPUP_TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "close_btn_1.png"), \
                      os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "close_btn_2.png")


def _close_popup_by_image(template_path: str, threshold: float = 0.7) -> bool:
    """通过 cv2 模板匹配关闭弹窗

    流程:
      1. snapshot() 截图保存到临时文件
      2. cv2.imread 加载截图和模板图片
      3. cv2.matchTemplate 模板匹配
      4. 匹配分数 >= threshold → 计算中心坐标 → click(x, y)
      5. 匹配分数 < threshold → 返回 False

    Args:
        template_path: 模板图片文件路径（如 close_btn_1.png）
        threshold: 匹配阈值（0.7-0.9，默认0.7）

    Returns:
        True 关闭成功，False 未找到匹配或关闭失败
    """
    try:
        import cv2
    except ImportError:
        logger.error("[弹窗关闭] cv2 未安装，无法执行模板匹配")
        return False

    if not os.path.isfile(template_path):
        logger.warning("[弹窗关闭] 模板图片不存在: %s", template_path)
        return False

    try:
        # Step 1: 截图
        from auto_engine_client.api.appium.automator import snapshot
        import tempfile

        tmp_dir = os.path.join(tempfile.gettempdir(), "rpa_popup_screenshots")
        os.makedirs(tmp_dir, exist_ok=True)
        screenshot_path = os.path.join(tmp_dir, "popup_detect_%d.png" % int(time.time()))

        if not snapshot(screenshot_path, use_adb=True):
            logger.warning("[弹窗关闭] 截图失败")
            return False

        # Step 2: 加载图片
        screenshot_img = cv2.imread(screenshot_path)
        template_img = cv2.imread(template_path)

        if screenshot_img is None or template_img is None:
            logger.warning("[弹窗关闭] 图片加载失败: screenshot=%s template=%s",
                          screenshot_img is not None, template_img is not None)
            return False

        # Step 3: 模板匹配
        result = cv2.matchTemplate(screenshot_img, template_img, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        logger.info("[弹窗关闭] 模板匹配: max_val=%.3f threshold=%.3f template=%s",
                    max_val, threshold, os.path.basename(template_path))

        if max_val < threshold:
            logger.info("[弹窗关闭] 匹配分数 %.3f < 阈值 %.3f，未找到弹窗关闭按钮",
                        max_val, threshold)
            return False

        # Step 4: 计算模板中心坐标并点击
        template_h, template_w = template_img.shape[:2]
        center_x = max_loc[0] + template_w // 2
        center_y = max_loc[1] + template_h // 2

        logger.info("[弹窗关闭] 匹配成功，点击关闭按钮 (%d, %d)", center_x, center_y)

        from auto_engine_client.api.appium.automator import click
        click(int(center_x), int(center_y))

        logger.info("[弹窗关闭] 点击完成")
        return True

    except Exception as e:
        logger.error("[弹窗关闭] 异常: %s", e, exc_info=True)
        return False


def _dismiss_popups(device_id: str = "", match_id: str = "") -> None:
    """关闭"开始玩"之后可能出现的弹窗

    弹窗出现规律:
      - 每天第一次登录: 两个弹窗都有
      - 第二次登录: 只有1个弹窗
      - 第三次及以后: 没有弹窗

    因此每个弹窗都可能是"存在"或"不存在"的状态:
      - 存在 → 模板匹配关闭 → OCR兜底关闭
      - 不存在 → 匹配失败+OCR也失败 → 正常跳过（不是错误）

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）
    """
    _set_device_id(device_id)
    popup_templates = [
        (os.path.join(os.path.dirname(os.path.abspath(__file__)), "close_btn_1.png"), "弹窗1"),
        (os.path.join(os.path.dirname(os.path.abspath(__file__)), "close_btn_2.png"), "弹窗2"),
    ]

    closed_count = 0

    for template_path, popup_name in popup_templates:
        # 等待弹窗出现（弹窗可能在点击后延迟出现）
        time.sleep(0.5)

        # 方案1: cv2 模板匹配
        closed = _close_popup_by_image(template_path, threshold=0.7)
        if closed:
            logger.info("[弹窗关闭] %s 通过模板匹配关闭成功", popup_name)
            closed_count += 1
            continue

        # 方案2: OCR 兜底 — 单次扫描检测所有关闭文字
        logger.info("[弹窗关闭] %s 模板匹配未命中，尝试 OCR 兜底", popup_name)
        close_texts = ["关闭", "X", "×", "跳过", "以后再说"]
        ocr_matched, _ = _ocr_scan_find_texts(close_texts)
        ocr_closed = False
        for close_text in close_texts:
            if ocr_matched.get(close_text, []):
                if _ocr_find_and_click(close_text, device_id=device_id, match_id=match_id):
                    logger.info("[弹窗关闭] %s OCR 兜底关闭成功 (text='%s')", popup_name, close_text)
                    ocr_closed = True
                    closed_count += 1
                    break

        if not ocr_closed:
            # 弹窗不存在 → 正常情况，不是错误
            logger.info("[弹窗关闭] %s 未出现（可能该弹窗在本次登录中不显示）", popup_name)

    logger.info("[弹窗关闭] 关闭完成，共关闭 %d 个弹窗", closed_count)


def _load_package_name() -> str:
    """从 rpa_service_config.json 读取 package_name，缺失时用默认值"""
    default_package = "com.uc108.mobile.gamecenter"
    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        logger.warning("[配置] 配置文件不存在: %s，使用默认值", _RPA_SERVICE_CONFIG_PATH)
        return default_package
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        package = data.get("package_name", "").strip()
        if package:
            logger.info("[配置] 读取 package_name: %s", package)
            return package
        else:
            logger.warning("[配置] package_name 为空，使用默认值")
            return default_package
    except Exception as e:
        logger.error("[配置] 读取 package_name 失败: %s，使用默认值", e)
        return default_package


# ============================================================
# OCR 全量扫描（单次 OCR 识别所有文本）
# ============================================================
def _ocr_scan_all(screenshot_path: str = "") -> tuple:
    """单次 OCR 扫描屏幕所有文本，返回全部识别结果和截图路径

    调用 find_selector_by_ocr("") 一次性获取屏幕上所有文本，
    避免多次调用 OCR 造成的时间浪费。

    Args:
        screenshot_path: 截图保存路径。为空时使用临时文件（OCR 后自动删除）；
                         非空时截图保存到此路径且不删除，供调用方复用（如识别接口），
                         避免重复截图。

    Returns:
        (ocr_results, screenshot_path) 元组:
          - ocr_results: OCR 结果列表，格式: [{"text": "...", "rect": (x1, y1, x2, y2)}, ...]
          - screenshot_path: 截图本地路径（仅当传入 screenshot_path 且截图成功时有值，否则为空字符串）
        失败返回 ([], "")
    """
    try:
        from auto_engine_client.api.appium.automator import find_selector_by_ocr
    except ImportError:
        logger.error("[OCR全量] auto_engine_client.api.appium.automator 未安装")
        return [], ""

    try:
        ocr_result = find_selector_by_ocr("", screenshot_path=screenshot_path)
        if not ocr_result:
            # OCR 结果为空，但截图文件可能已保存
            saved_path = screenshot_path if (screenshot_path and os.path.isfile(screenshot_path)) else ""
            return [], saved_path
        logger.debug("[OCR全量] 识别到 %d 条文本", len(ocr_result))
        saved_path = screenshot_path if (screenshot_path and os.path.isfile(screenshot_path)) else ""
        return ocr_result, saved_path
    except Exception as e:
        logger.error("[OCR全量] 扫描异常: %s", e)
        return [], ""


def _ocr_scan_find_texts(target_texts: list, screenshot_path: str = "") -> tuple:
    """单次 OCR 扫描并匹配多个目标文本

    一次 OCR 识别所有文本，然后在结果中查找目标文本。
    返回每个目标文本的匹配结果（列表格式，与 _ocr_find_only 一致）。

    Args:
        target_texts: 要查找的文本列表，如 ["叫地主", "抢地主"]
        screenshot_path: 截图保存路径。非空时截图保存到此路径且不删除，供调用方复用。

    Returns:
        (matched, screenshot_path) 元组:
          - matched: 字典 {text: [ocr_results]}, 如 {"叫地主": [...], "抢地主": []}
          - screenshot_path: 截图本地路径（仅当传入且截图成功时有值）
    """
    all_results, saved_path = _ocr_scan_all(screenshot_path=screenshot_path)
    matched = {text: [] for text in target_texts}

    for item in all_results:
        item_text = item.get("text", "")
        for target in target_texts:
            if target in item_text:
                matched[target].append(item)

    for target in target_texts:
        if matched[target]:
            logger.debug("[OCR匹配] 找到 '%s' 共 %d 个结果", target, len(matched[target]))

    return matched, saved_path


# ============================================================
# 远程 OCR 接口（方案P：OCR 服务化，释放本地 CPU）
# 接口: POST http://192.168.102.144:9001/ocr/rapidocr
# 请求: {"uuid": str, "img": "<图片URL>"}
# 响应: {"uuid": str, "result": list[dict]}
# 调用方式参考 tests/test_remote_ocr_vs_local.py:call_remote_ocr
# ============================================================
REMOTE_OCR_URL = "http://192.168.102.144:9001/ocr/rapidocr"
# 远程OCR开关：True走远程GPU服务，False走本地RapidOCR（向后兼容）
REMOTE_OCR_ENABLED = True


def _normalize_remote_ocr_rect(rect_raw) -> Optional[tuple]:
    """把远程OCR返回的各种 rect 格式归一化为业务层 OCR 格式 (left, top, right, bottom)

    兼容:
      - 四点多边形 [[x1,y1],[x2,y2],[x3,y3],[x4,y4]] → (min_x, min_y, max_x, max_y)
      - dict {"left","top","right","bottom"} → (l, t, r, b)
      - (left, top, right, bottom) → 原样
      - (x, y, w, h) → (x, y, x+w, y+h)

    返回 (left, top, right, bottom) 或 None。
    注意：game_entry_module 中点击逻辑使用 rect 中心点 (left+right)/2, (top+bottom)/2，
    因此这里必须保持与 find_selector_by_ocr/OcrSelectorModel 一致的 l,t,r,b 格式。
    """
    try:
        if not rect_raw:
            return None

        # dict 形式
        if isinstance(rect_raw, dict):
            if all(k in rect_raw for k in ("left", "top", "right", "bottom")):
                return (rect_raw["left"], rect_raw["top"], rect_raw["right"], rect_raw["bottom"])
            return None

        # 四点多边形 [[x,y]*4]
        if isinstance(rect_raw, (list, tuple)) and len(rect_raw) >= 4 and isinstance(rect_raw[0], (list, tuple)):
            xs = [p[0] for p in rect_raw if isinstance(p, (list, tuple)) and len(p) >= 2]
            ys = [p[1] for p in rect_raw if isinstance(p, (list, tuple)) and len(p) >= 2]
            if xs and ys:
                return (min(xs), min(ys), max(xs), max(ys))
            return None

        # 四元组
        # 远程 OCR 与本地 RapidOCR 同源，统一返回 (x, y, w, h)，
        # 这里一律按 (x, y, w, h) → (x, y, x+w, y+h) 转换。
        # （旧版用 "c<a 或 d<b 判定为 (l,t,r,b)" 的启发式有缺陷：
        #   屏幕右下角的按钮 w/h 天然小于 x/y，会被误判为 (l,t,r,b)
        #   导致中心点算偏，点击落空。）
        if isinstance(rect_raw, (list, tuple)) and len(rect_raw) == 4:
            a, b, c, d = rect_raw
            return (a, b, a + c, b + d)
    except Exception:
        return None
    return None


def _normalize_remote_ocr_results(raw_list: list) -> list:
    """把远程OCR返回的 result 归一化为业务层 OCR 格式 [{"text","rect":(l,t,r,b)}]

    字段名容错: text/txt, rect/box/bbox
    """
    norm = []
    if not raw_list or not isinstance(raw_list, list):
        return norm
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        text = item.get("text") or item.get("txt") or ""
        if not isinstance(text, str):
            text = str(text) if text is not None else ""
        text = text.strip()
        rect_raw = item.get("rect") or item.get("box") or item.get("bbox")
        rect = _normalize_remote_ocr_rect(rect_raw)
        norm.append({"text": text, "rect": rect})
    return norm


def _call_remote_ocr(img_url: str, timeout: float = 30.0) -> Optional[list]:
    """调用远程 GPU OCR 接口，返回归一化后的结果 list [{"text","rect"}]，失败返回 None

    参考 tests/test_remote_ocr_vs_local.py:call_remote_ocr
    """
    try:
        import requests
        import uuid as _uuid
    except ImportError:
        logger.error("[远程OCR] requests/uuid 未安装")
        return None

    if not img_url:
        logger.warning("[远程OCR] img_url 为空，跳过")
        return None

    payload = {"uuid": str(_uuid.uuid4()), "img": img_url}
    try:
        start = time.time()
        resp = requests.post(
            REMOTE_OCR_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )
        elapsed = time.time() - start

        if resp.status_code != 200:
            logger.warning("[远程OCR] 状态码 %s, 耗时 %.3fs, 响应: %s",
                           resp.status_code, elapsed, resp.text[:300])
            return None

        data = resp.json()
        result = data.get("result")
        if not isinstance(result, list):
            logger.warning("[远程OCR] result 不是 list: %s", str(data)[:300])
            return None

        norm = _normalize_remote_ocr_results(result)
        logger.info("[远程OCR] 识别到 %d 条文本, 耗时 %.3fs", len(norm), elapsed)
        return norm
    except Exception as e:
        logger.warning("[远程OCR] 调用异常: %s", e)
        return None


def _local_path_to_url_with_fallback(local_path: str, device_id: str = "") -> Optional[str]:
    """本地截图路径转 HTTP URL（识别接口/远程OCR都需URL），含 WS/本地路径回退

    复用 _local_path_to_url 的文件服务器映射；失败时回退 WS 上传或本地路径。
    """
    _set_device_id(device_id)
    if not local_path or not os.path.isfile(local_path):
        return None

    # 1. 文件服务器路径映射
    url = _local_path_to_url(local_path)
    if url:
        return url

    # 2. WS 上传回退
    try:
        from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
        with open(local_path, "rb") as f:
            file_bytes = f.read()
        descriptor_str = WebSocketCommunicationAdapter.get_instance().send_file_to_service(
            os.path.basename(local_path), file_bytes,
        )
        if descriptor_str:
            descriptor = json.loads(descriptor_str)
            ws_url = descriptor.get("ws_url", "")
            if ws_url:
                return ws_url
    except Exception as e:
        logger.debug("[截图URL] WS上传异常: %s", e)

    # 3. 本地路径回退（远程OCR/识别接口可能不兼容，仅兜底）
    logger.warning("[截图URL] 无法获取网络地址，使用本地路径回退: %s", local_path)
    return local_path


def _remote_ocr_scan_find_texts(target_texts: list, local_screenshot_path: str) -> tuple:
    """远程OCR扫描并匹配目标文本

    用远程GPU OCR接口识别指定截图，返回匹配结果。
    与本地 _ocr_scan_find_texts 对应，返回格式一致。

    Args:
        target_texts: 要查找的文本列表
        local_screenshot_path: 截图本地路径（需先截图完成）

    Returns:
        (matched, ok) 元组:
          - matched: 字典 {text: [ocr_results]}
          - ok: 远程OCR是否成功（False表示需调用方回退到本地OCR）
    """
    matched = {text: [] for text in target_texts}

    # 截图转 URL
    img_url = _local_path_to_url_with_fallback(local_screenshot_path)
    if not img_url:
        logger.warning("[远程OCR] 无法获取截图URL，匹配结果为空")
        return matched, False

    # 调远程OCR
    norm_results = _call_remote_ocr(img_url)
    if norm_results is None:
        # 远程OCR失败，标记需回退
        return matched, False

    # 匹配
    for item in norm_results:
        item_text = item.get("text", "")
        for target in target_texts:
            if target in item_text:
                matched[target].append(item)

    for target in target_texts:
        if matched[target]:
            logger.debug("[远程OCR匹配] 找到 '%s' 共 %d 个结果", target, len(matched[target]))

    return matched, True


# ============================================================
# OCR 查找 + 点击 封装（带截图）
# ============================================================
def _ocr_find_and_click(
    text: str,
    click_offset_y: int = -20,
    device_id: str = "",
    match_id: str = "",
) -> bool:
    """OCR 查找文本并点击，操作前后自动截图

    Args:
        text: 要查找的 OCR 文本
        click_offset_y: 点击位置相对 OCR 识别区域右下角的 Y 轴偏移，默认 -20
        device_id: 设备 ID，用于截图分目录
        match_id: 对局 ID（可选），体现在截图文件名中

    Returns:
        True 点击成功，False 查找失败或点击异常
    """
    action_name = "click_{}".format(text)

    # 优先使用记忆的按钮坐标（通过记牌器设备状态记忆）
    _PASS_TEXTS = {"不出", "不叫", "不抢"}
    use_memorized_coords = False
    memo_x, memo_y = None, None
    if device_id:
        try:
            from rpa_service_app.card_game.card_counter_module import CardDeckManager
            deck = CardDeckManager.get_or_create(device_id)
            if text == "出牌":
                saved_coords = deck.get_play_button_coords()
                if saved_coords:
                    memo_x = saved_coords.get("x")
                    memo_y = saved_coords.get("y")
                    if memo_x and memo_y:
                        use_memorized_coords = True
                        logger.info("[OCR点击] 使用记忆的'出牌'按钮坐标: (%d, %d)", memo_x, memo_y)
            elif text in _PASS_TEXTS:
                saved_coords = deck.get_pass_button_coords()
                if saved_coords:
                    memo_x = saved_coords.get("x")
                    memo_y = saved_coords.get("y")
                    if memo_x and memo_y:
                        use_memorized_coords = True
                        logger.info("[OCR点击] 使用记忆的'不出'按钮坐标: (%d, %d)", memo_x, memo_y)
        except Exception as e:
            logger.debug("[OCR点击] 获取记忆坐标异常（忽略）: %s", e)

    # 记忆坐标模式下跳过截图（截图耗时约2秒），OCR 模式下保留截图
    if not use_memorized_coords:
        take_before_screenshot(action_name, device_id=device_id, match_id=match_id)

    try:
        # 服务端进程内执行：使用 SDK 的 Appium driver（auto_engine_client.api.appium.automator），
        # 而不是 engine_api.automator.uiautomation（后者依赖 client_device_manager，
        # 在服务端进程内未初始化，会拿到 None driver 导致操作失败）。
        from auto_engine_client.api.appium.automator import find_selector_by_ocr, click
    except ImportError:
        logger.error("[OCR点击] auto_engine_client.api.appium.automator 未安装")
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False

    try:
        if use_memorized_coords:
            # 使用记忆坐标直接点击
            x, y = memo_x, memo_y
            logger.info("[OCR点击] 找到 '%s' at (%d, %d) [记忆坐标]", text, x, y)
        else:
            # OCR 识别获取坐标
            ocr_result = find_selector_by_ocr(text)
            if not ocr_result:
                logger.warning("[OCR点击] 未找到文本: %s", text)
                if "托管" in text:
                    # 尝试通过绝对坐标点击
                    click((141, 133))
                take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
                return False

            # 取第一个匹配结果，使用中心点 + offset_y
            target = ocr_result[0]
            r = target["rect"]
            x = (int(r[0]) + int(r[2])) // 2
            y = (int(r[1]) + int(r[3])) // 2 + click_offset_y
            logger.info("[OCR点击] 找到 '%s' 中心点 at (%d, %d), offset_y=%d", text, x, y, click_offset_y)

        # SDK Appium 的 click 签名: click(x, y, times, click_event)
        click(x, y)
        logger.info("[OCR点击] 已点击 '%s'", text)

        # 成功后记忆按钮坐标（供后续使用）
        if text == "出牌" and device_id:
            try:
                from rpa_service_app.card_game.card_counter_module import CardDeckManager
                deck = CardDeckManager.get_or_create(device_id)
                deck.set_play_button_coords(x, y)
                logger.info("[OCR点击] 记忆 '出牌' 按钮坐标: (%d, %d)", x, y)
            except Exception as e:
                logger.debug("[OCR点击] 记忆坐标异常（忽略）: %s", e)
        elif text in _PASS_TEXTS and device_id:
            try:
                from rpa_service_app.card_game.card_counter_module import CardDeckManager
                deck = CardDeckManager.get_or_create(device_id)
                deck.set_pass_button_coords(x, y)
                logger.info("[OCR点击] 记忆 '不出' 按钮坐标: (%d, %d)", x, y)
            except Exception as e:
                logger.debug("[OCR点击] 记忆坐标异常（忽略）: %s", e)

        if not use_memorized_coords:
            take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return True

    except Exception as e:
        logger.error("[OCR点击] 点击 '%s' 异常: %s", text, e)
        if not use_memorized_coords:
            take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False


# ============================================================
# OCR 仅查找（不点击）
# ============================================================
def _ocr_find_only(
    text: str,
    device_id: str = "",
    match_id: str = "",
) -> list:
    """OCR 仅查找文本，不点击，返回识别结果列表

    Args:
        text: 要查找的 OCR 文本
        device_id: 设备 ID，用于截图分目录
        match_id: 对局 ID（可选），体现在截图文件名中

    Returns:
        识别结果列表，未找到返回空列表
    """
    try:
        from auto_engine_client.api.appium.automator import find_selector_by_ocr
    except ImportError:
        logger.error("[OCR查找] auto_engine_client.api.appium.automator 未安装")
        return []

    try:
        ocr_result = find_selector_by_ocr(text)
        if not ocr_result:
            logger.warning("[OCR查找] 未找到文本: %s", text)
            return []
        logger.info("[OCR查找] 找到 '%s' 共 %d 个结果", text, len(ocr_result))
        return ocr_result
    except Exception as e:
        logger.error("[OCR查找] 查找 '%s' 异常: %s", text, e)
        return []


# ============================================================
# 点击所有识别结果（带截图）
# ============================================================
def _click_all_results(
    ocr_results: list,
    click_offset_y: int = -20,
    device_id: str = "",
    match_id: str = "",
) -> int:
    """点击所有 OCR 识别结果

    Args:
        ocr_results: OCR 识别结果列表
        click_offset_y: 点击位置偏移
        device_id: 设备 ID
        match_id: 对局 ID

    Returns:
        成功点击的数量
    """
    if not ocr_results:
        return 0

    try:
        from auto_engine_client.api.appium.automator import click
    except ImportError:
        logger.error("[批量点击] auto_engine_client.api.appium.automator 未安装")
        return 0

    success_count = 0
    for i, target in enumerate(ocr_results):
        try:
            r = target["rect"]
            x = (int(r[0]) + int(r[2])) // 2
            y = (int(r[1]) + int(r[3])) // 2 + click_offset_y
            logger.info("[批量点击] 点击第 %d 个结果中心点 at (%d, %d)", i + 1, x, y)
            click(x, y)
            success_count += 1
            # time.sleep(0.5)  # 每次点击后短暂等待
        except Exception as e:
            logger.error("[批量点击] 点击第 %d 个结果异常: %s", i + 1, e)

    return success_count


def _click_game_button(text: str, memorized_coord: Optional[dict] = None) -> Optional[dict]:
    """点击 enter_game_hall 流程中的按钮，返回点击坐标 {"x","y"}，失败返回 None

    优先使用记忆坐标（直接点击）；无记忆坐标则 OCR 识别中心点点击。

    Args:
        text: 按钮文本
        memorized_coord: 记忆坐标 {"x","y"}，为空/无效则走 OCR

    Returns:
        实际点击的坐标 {"x": int, "y": int}，失败返回 None
    """
    try:
        from auto_engine_client.api.appium.automator import click, find_selector_by_ocr
    except ImportError:
        logger.error("[进入游戏] auto_engine_client.api.appium.automator 未安装")
        return None

    # 优先用记忆坐标
    if memorized_coord and "x" in memorized_coord and "y" in memorized_coord:
        x, y = int(memorized_coord["x"]), int(memorized_coord["y"])
        try:
            click(x, y)
            logger.info("[进入游戏] 用记忆坐标点击 '%s' at (%d, %d)", text, x, y)
            return {"x": x, "y": y}
        except Exception as e:
            logger.warning("[进入游戏] 记忆坐标点击 '%s' 异常: %s，回退 OCR", text, e)

    # OCR 识别中心点点击
    ocr_result = find_selector_by_ocr(text)
    if not ocr_result:
        logger.warning("[进入游戏] OCR 未找到 '%s'", text)
        return None
    try:
        r = ocr_result[0]["rect"]
        x = (int(r[0]) + int(r[2])) // 2
        y = (int(r[1]) + int(r[3])) // 2
        click(x, y)
        logger.info("[进入游戏] OCR 识别 '%s' 中心点 at (%d, %d)", text, x, y)
        return {"x": x, "y": y}
    except Exception as e:
        logger.warning("[进入游戏] OCR 点击 '%s' 异常: %s", text, e)
        return None


# ============================================================
# start_app 封装（带截图）
# ============================================================
def _start_app_with_screenshot(
    package_name: str,
    app_args: str = "",
    device_id: str = "",
    match_id: str = "",
) -> bool:
    """启动应用，操作前后自动截图

    Args:
        package_name: 应用包名
        app_args: 启动参数
        device_id: 设备 ID，用于截图分目录
        match_id: 对局 ID（可选），体现在截图文件名中

    Returns:
        True 启动成功，False 启动异常
    """
    action_name = "start_app_{}".format(package_name)
    take_before_screenshot(action_name, device_id=device_id, match_id=match_id)

    try:
        # 服务端进程内执行：使用 SDK 的 Appium driver
        from auto_engine_client.api.appium.automator import start_app
        start_app(package_name, app_args)
        logger.info("[启动应用] %s 启动成功", package_name)
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return True
    except ImportError:
        logger.error("[启动应用] auto_engine_client.api.appium.automator 未安装")
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False
    except Exception as e:
        logger.error("[启动应用] %s 启动异常: %s", package_name, e)
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False


# ============================================================
# 关闭应用封装（带截图）
# ============================================================
def _close_app_with_screenshot(
    package_name: str = "",
    device_id: str = "",
    match_id: str = "",
) -> bool:
    """关闭应用，操作前后自动截图

    调用: auto_engine_client.api.appium.automator.close(target)

    Args:
        package_name: 应用包名，为空则关闭当前 caps 对应的 app
        device_id: 设备 ID，用于截图分目录
        match_id: 对局 ID（可选），体现在截图文件名中

    Returns:
        True 关闭成功，False 关闭异常
    """
    action_name = "close_app_{}".format(package_name or "current")
    take_before_screenshot(action_name, device_id=device_id, match_id=match_id)

    try:
        from auto_engine_client.api.appium.automator import close
        close(package_name)
        logger.info("[关闭应用] %s 关闭成功", package_name or "当前应用")
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return True
    except ImportError:
        logger.error("[关闭应用] auto_engine_client.api.appium.automator 未安装")
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False
    except Exception as e:
        logger.error("[关闭应用] %s 关闭异常: %s", package_name or "当前应用", e)
        take_after_screenshot(action_name, device_id=device_id, match_id=match_id)
        return False


# ============================================================
# 核心业务函数: 进入棋牌游戏对局
# ============================================================
def enter_game_hall(data: str) -> str:
    """启动手机 app 并进入棋牌游戏对局

    执行流程:
      1. 启动应用（从配置文件读取 package_name）
      2. OCR 查找 "我的游戏" 并点击
      3. OCR 查找 "开始玩" 并点击
      4. OCR 查找 "经典场" 并点击
      5. OCR 查找 "rpa测试" 并点击

    每个操作前后自动截图，按设备ID分目录，文件名含对局ID（可选）。

    Args:
        data: 进入游戏所必须的数据

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}
    """
    data = json.loads(data)
    device_id = data.get("device_id", "")  # 设备ID
    _set_device_id(device_id)
    match_id = data.get("match_id", "")  # 对局ID（可选）
    session_id = data.get("session_id", "")  # 会话ID（可选）
    game_id = data.get("game_id", "")  # 游戏ID（可选）
    phase = data.get("phase", "")  # 阶段（可选）
    robot_role_id = data.get("robot_role_id", "")  # 机器人角色ID（可选）
    scene_role_id = data.get("scene_role_id", "")  # 场景角色ID（可选）
    scenario_id = data.get("scenario_id", "")  # 场景ID（可选）
    current_step = data.get("current_step", 0)  # 当前步骤（可选）
    total_steps = data.get("total_steps", 0)  # 总步骤数（可选）
    last_error = data.get("last_error", "")  # 最后错误信息（可选）
    mock_mode = data.get("mock_mode", True)  # 是否是mock模式（可选）
    updated_at = data.get("updated_at", "")  # 更新时间（可选）
    current_hand = data.get("current_hand", "")  # 当前手牌（可选）
    initial_hand_count = data.get("initial_hand_count", 0)  # 初始手牌数（可选）

    try:
        # 先关闭应用，确保干净的状态再启动
        try:
            close_game_app(device_id=device_id, match_id=match_id)
        except Exception as e:
            logger.warning("[进入游戏] 预关闭应用异常（忽略）: %s", e)

        package_name = _load_package_name()
        logger.info("[进入游戏] 开始执行 device_id=%s match_id=%s", device_id, match_id)

        # Step 1: 启动应用
        logger.info("[进入游戏] Step 1: 启动应用 %s", package_name)
        if not _start_app_with_screenshot(
            package_name, "",
            device_id=device_id, match_id=match_id,
        ):
            _screenshot_url = _take_error_screenshot("start_app_{}".format(package_name), device_id=device_id, match_id=match_id)
            return _error_response(1001, "启动应用 %s 失败" % package_name, {"step": "start_app", "error_screenshot": _screenshot_url})

        # 等待应用加载
        time.sleep(33)

        # 读取该设备的按钮坐标记忆；记忆完整则优先用坐标点击，否则走 OCR
        memos = _load_enter_game_coords(device_id)
        use_memorized = _has_full_enter_game_coords(memos)
        collected = {}  # 本次实际点击的坐标 {button_text: {"x","y"}}
        if use_memorized:
            logger.info("[进入游戏] 检测到完整坐标记忆，优先使用记忆坐标点击 device_id=%s", device_id)
        else:
            logger.info("[进入游戏] 无完整坐标记忆，使用 OCR 识别（成功后将保存坐标）device_id=%s", device_id)

        # Step 2: 点击"我的游戏"
        logger.info("[进入游戏] Step 2: 点击 '我的游戏'")
        coord = _click_game_button("我的游戏", memos.get("我的游戏") if use_memorized else None)
        if not coord:
            _screenshot_url = _take_error_screenshot("click_我的游戏", device_id=device_id, match_id=match_id)
            return _error_response(1002, "未找到或点击 '我的游戏' 失败", {"step": "click_my_game", "error_screenshot": _screenshot_url})
        collected["我的游戏"] = coord

        # 等待页面切换
        time.sleep(1)

        # Step 3: 点击"开始玩"
        logger.info("[进入游戏] Step 3: 点击 '开始玩'")
        coord = _click_game_button("开始玩", memos.get("开始玩") if use_memorized else None)
        if not coord:
            _screenshot_url = _take_error_screenshot("click_开始玩", device_id=device_id, match_id=match_id)
            return _error_response(1003, "未找到或点击 '开始玩' 失败", {"step": "click_start_play", "error_screenshot": _screenshot_url})
        collected["开始玩"] = coord

        # 等待加载牌局大厅
        time.sleep(4)

        # Step 3.5: 关闭弹窗（"开始玩"之后可能出现两个弹窗）
        if _load_config_bool("dismiss_popups_enabled", default=True):
            logger.info("[进入游戏] Step 3.5: 关闭弹窗")
            _dismiss_popups(device_id=device_id, match_id=match_id)
        else:
            logger.info("[进入游戏] Step 3.5: 弹窗关闭已禁用(dismiss_popups_enabled=false)，跳过")

        # Step 4: 点击"经典场"
        logger.info("[进入游戏] Step 4: 点击 '经典场'")
        coord = _click_game_button("经典场", memos.get("经典场") if use_memorized else None)
        if not coord:
            _screenshot_url = _take_error_screenshot("click_经典场", device_id=device_id, match_id=match_id)
            return _error_response(1004, "未找到或点击 '经典场' 失败", {"step": "click_classic_mode", "error_screenshot": _screenshot_url})
        collected["经典场"] = coord

        # 等待1秒
        time.sleep(1)

        # Step 5: 点击"rpa测试"（测试房间）
        logger.info("[进入游戏] Step 5: 点击 'rpa测试'")
        coord = _click_game_button("rpa测试", memos.get("rpa测试") if use_memorized else None)
        if not coord:
            _screenshot_url = _take_error_screenshot("click_rpa测试", device_id=device_id, match_id=match_id)
            return _error_response(1005, "未找到或点击 'rpa测试' 失败", {"step": "click_rpa_test", "error_screenshot": _screenshot_url})
        collected["rpa测试"] = coord

        # 全部按钮点击成功 → 保存坐标记忆（OCR 模式或记忆坐标回退 OCR 时都会更新）
        if _has_full_enter_game_coords(collected):
            _save_enter_game_coords(device_id, collected)

        # Step 5.5: 点击"rpa测试"后截图，作为成功响应的证据
        logger.info("[进入游戏] Step 5.5: 截图（进入游戏完成）")
        enter_screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)

        logger.info("[进入游戏] 流程执行完成 device_id=%s match_id=%s", device_id, match_id)

        # Step 6: 记录当前手牌到记牌器
        if current_hand and device_id:
            # current_hand 格式为 [str, str]，如 ["3","4","5","K","A","2","L","B"]
            current_hand_str = ",".join(current_hand)
            logger.info("[进入游戏] Step 6: 记录当前手牌到记牌器 device_id=%s current_hand=%s", device_id, current_hand_str)
            try:
                from rpa_service_app.card_game.card_counter_module import (
                    start_deck, set_my_hand_cards,
                    set_card_classifier_params, get_classifier_config_for_device,
                )

                # 初始化记牌器（新一局）
                start_deck(device_id)

                # 设置分类器参数（从设备配置表自动加载）
                classifier_config = get_classifier_config_for_device(device_id)
                if classifier_config:
                    set_card_classifier_params(device_id, json.dumps({
                        "screen_width": classifier_config["screen_width"],
                        "screen_height": classifier_config["screen_height"],
                    }))

                # 记录自己的手牌（[str, str] → 逗号分隔字符串）
                set_my_hand_cards(device_id, current_hand_str)
                logger.info("[进入游戏] 手牌记录成功 device_id=%s current_hand=%s", device_id, current_hand_str)

            except ImportError as e:
                logger.warning("[进入游戏] 记牌器模块未安装，跳过手牌记录: %s", e)
            except Exception as e:
                logger.warning("[进入游戏] 记录手牌异常（不影响进入游戏）: %s", e)

        return _success_response({"screenshot_url": enter_screenshot_url or ""})

    except Exception as e:
        logger.error("[进入游戏] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("enter_game_hall", device_id=device_id, match_id=match_id)
        return _error_response(1999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})


# ============================================================
# 核心业务函数: 关闭棋牌游戏应用
# ============================================================
def close_game_app(device_id: str = "", match_id: str = "") -> str:
    """关闭棋牌游戏应用

    执行流程:
      1. 关闭应用（从配置文件读取 package_name）

    每个操作前后自动截图，按设备ID分目录，文件名含对局ID（可选）。

    Args:
        device_id: 设备 ID，用于截图按设备分目录
        match_id: 对局 ID（可选），体现在截图文件名中，便于关联对局

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='close_game_app',
          parameterTypes=['str', 'str'],
          params=['device_001', 'match_a3f9b21c']
      )
    """
    _set_device_id(device_id)
    try:
        package_name = _load_package_name()
        logger.info("[关闭游戏] 开始执行 device_id=%s match_id=%s", device_id, match_id)

        # Step 1: 关闭应用
        logger.info("[关闭游戏] Step 1: 关闭应用 %s", package_name)
        if not _close_app_with_screenshot(
            package_name,
            device_id=device_id, match_id=match_id,
        ):
            _screenshot_url = _take_error_screenshot("close_app_{}".format(package_name), device_id=device_id, match_id=match_id)
            return _error_response(2001, "关闭应用 %s 失败" % package_name, {"step": "close_app", "error_screenshot": _screenshot_url})

        logger.info("[关闭游戏] 流程执行完成 device_id=%s match_id=%s", device_id, match_id)
        return _success_response({})

    except Exception as e:
        logger.error("[关闭游戏] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("close_game_app", device_id=device_id, match_id=match_id)
        return _error_response(2999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})


# ============================================================
# 核心业务函数: 开启托管功能
# ============================================================
def enable_hosting(device_id: str = "", match_id: str = "") -> str:
    """开启托管功能，前提是已经进入对局游戏中

    执行流程:
      1. OCR 查找 "菜单" 并点击
      2. OCR 查找 "托管" 并点击

    每个操作前后自动截图，按设备ID分目录，文件名含对局ID（可选）。

    Args:
        device_id: 设备 ID，用于截图按设备分目录
        match_id: 对局 ID（可选），体现在截图文件名中，便于关联对局

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}
    """
    _set_device_id(device_id)
    try:
        logger.info("[开启托管] 开始执行 device_id=%s match_id=%s", device_id, match_id)

        # Step 1: 点击"菜单"
        logger.info("[开启托管] Step 1: OCR 查找并点击 '菜单'")
        if not _ocr_find_and_click("菜单", device_id=device_id, match_id=match_id):
            _screenshot_url = _take_error_screenshot("click_菜单", device_id=device_id, match_id=match_id)
            return _error_response(3001, "未找到或点击 '菜单' 失败", {"step": "click_menu", "error_screenshot": _screenshot_url})

        # 等待菜单弹出
        time.sleep(1)

        # Step 2: 点击"托管"
        logger.info("[开启托管] Step 2: OCR 查找并点击 '托管'")
        if not _ocr_find_and_click("托管", device_id=device_id, match_id=match_id):
            _screenshot_url = _take_error_screenshot("click_托管", device_id=device_id, match_id=match_id)
            return _error_response(3002, "未找到或点击 '托管' 失败", {"step": "click_hosting", "error_screenshot": _screenshot_url})

        logger.info("[开启托管] 流程执行完成 device_id=%s match_id=%s", device_id, match_id)
        return _success_response({})

    except Exception as e:
        logger.error("[开启托管] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("enable_hosting", device_id=device_id, match_id=match_id)
        return _error_response(3999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})


# ============================================================
# 核心业务函数: 叫地主/不叫地主
# ============================================================
def _wait_for_matching_done(device_id: str = "", match_id: str = "") -> None:
    """等待"正在速配玩伴"消失

    检测到"正在速配玩伴"时等待 12 秒后重新检测，直到消失为止。
    """
    _set_device_id(device_id)
    while True:
        matching = _ocr_find_only("正在速配玩伴", device_id=device_id, match_id=match_id)
        if not matching:
            logger.info("[叫/不叫地主] 速配完成，进入叫地主阶段")
            return
        logger.info("[叫/不叫地主] 检测到'正在速配玩伴'，等待12秒...")
        time.sleep(3)


def bid_landlord(action: str = "call", device_id: str = "", match_id: str = "") -> str:
    """叫地主或不叫地主功能，前提是已经进入对局游戏中

    执行流程:
      1. 等待"正在速配玩伴"消失
      2. 根据 action 参数执行不同逻辑:
        - action="call" (叫地主):
          - 单次 OCR 识别"叫地主"或"抢地主"，遍历所有结果点击
          - 每轮单次 OCR 同时检测"叫地主"/"抢地主"+"加倍"/"不加倍"
          - 退出条件：检测到"加倍"或"不加倍"
        - action="pass" (不叫地主):
          - 单次 OCR 识别"不叫"或"不抢"，遍历所有结果点击
          - 每轮单次 OCR 同时检测"不叫"/"不抢"+"加倍"/"不加倍"
          - 退出条件：检测到"加倍"或"不加倍"

    Args:
        action: 操作类型，"call"=叫地主，"pass"=不叫地主
        device_id: 设备 ID，用于截图按设备分目录
        match_id: 对局 ID（可选），体现在截图文件名中，便于关联对局

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"action": "call"/"pass"}}
                    或 {"code": 非0, "message": "错误说明", "data": null}
    """
    _set_device_id(device_id)
    action = action.strip().lower()
    action_name = "叫地主" if action == "call" else "不叫地主"

    try:
        logger.info("[%s] 开始执行 action=%s device_id=%s match_id=%s", action_name, action, device_id, match_id)

        # Step 1: 等待速配完成（共同步骤）
        _wait_for_matching_done(device_id=device_id, match_id=match_id)

        # Step 2: 根据 action 执行不同逻辑
        if action == "call":
            # ====== 叫地主 ======
            # 首次单次 OCR 识别"叫地主"或"抢地主"
            matched, _ = _ocr_scan_find_texts(["叫地主", "抢地主"])
            bid_results = matched.get("叫地主", []) + matched.get("抢地主", [])

            if bid_results:
                clicked = _click_all_results(bid_results, device_id=device_id, match_id=match_id)
                logger.info("[%s] 首次点击完成，共点击 %d 次", action_name, clicked)
            else:
                logger.info("[%s] 首次未找到'叫地主'或'抢地主'，进入循环检测", action_name)

            # 循环检测，每轮单次 OCR 同时检测所有目标
            click_state = False
            max_rounds = 20  # 最多检测 60 轮（约 3 分钟），防止死循环
            for round_idx in range(max_rounds):
                time.sleep(0.3)

                # 单次 OCR 同时检测"加倍"/"不加倍"+"叫地主"/"抢地主"
                matched, _ = _ocr_scan_find_texts(["加倍", "不加倍", "叫地主", "抢地主"])
                jia_bei = matched.get("加倍", [])
                bu_jia_bei = matched.get("不加倍", [])

                # 退出条件：检测到"加倍"或"不加倍"
                if jia_bei or bu_jia_bei:
                    logger.info("[%s] 检测到'加倍'或'不加倍'，流程结束 (round=%d)", action_name, round_idx + 1)
                    break

                # 继续识别"叫地主"或"抢地主"
                bid_results = matched.get("叫地主", []) + matched.get("抢地主", [])

                if bid_results:
                    clicked = _click_all_results(bid_results, device_id=device_id, match_id=match_id)
                    logger.info("[%s] 循环检测 round=%d，点击 %d 次", action_name, round_idx + 1, clicked)
                    click_state = True
                    continue
                else:
                    logger.info("[%s] 循环检测 round=%d，未找到叫/抢地主按钮", action_name, round_idx + 1)
                if click_state:
                    break
            else:
                logger.warning("[%s] 循环检测已达上限 %d 轮，退出", action_name, max_rounds)

        else:
            # ====== 不叫地主 ======
            # 首次单次 OCR 识别"不叫"或"不抢"
            matched, _ = _ocr_scan_find_texts(["不叫", "不抢"])
            pass_results = matched.get("不叫", []) + matched.get("不抢", [])

            if pass_results:
                clicked = _click_all_results(pass_results, device_id=device_id, match_id=match_id)
                logger.info("[%s] 首次点击完成，共点击 %d 次", action_name, clicked)
            else:
                logger.info("[%s] 首次未找到'不叫'或'不抢'，进入循环检测", action_name)

            # 循环检测，每轮单次 OCR 同时检测所有目标
            click_state = False
            max_rounds = 20  # 最多检测 60 轮（约 3 分钟），防止死循环
            for round_idx in range(max_rounds):
                time.sleep(0.3)

                # 单次 OCR 同时检测"加倍"/"不加倍"+"不叫"/"不抢"
                matched, _ = _ocr_scan_find_texts(["加倍", "不加倍", "不叫", "不抢"])
                jia_bei = matched.get("加倍", [])
                bu_jia_bei = matched.get("不加倍", [])

                # 退出条件：检测到"加倍"或"不加倍"
                if jia_bei or bu_jia_bei:
                    logger.info("[%s] 检测到'加倍'或'不加倍'，流程结束 (round=%d)", action_name, round_idx + 1)
                    break

                # 继续识别"不叫"或"不抢"
                pass_results = matched.get("不叫", []) + matched.get("不抢", [])

                if pass_results:
                    clicked = _click_all_results(pass_results, device_id=device_id, match_id=match_id)
                    logger.info("[%s] 循环检测 round=%d，点击 %d 次", action_name, round_idx + 1, clicked)
                    click_state = True
                    continue
                else:
                    logger.info("[%s] 循环检测 round=%d，未找到'不叫'/'不抢'按钮", action_name, round_idx + 1)
                if click_state:
                    break
            else:
                logger.warning("[%s] 循环检���已达上限 %d 轮，退出", action_name, max_rounds)

        logger.info("[%s] 流程执行完成 device_id=%s match_id=%s", action_name, device_id, match_id)
        return _success_response({"action": action})

    except Exception as e:
        logger.error("[%s] 执行异常: %s", action_name, e, exc_info=True)
        _screenshot_url = _take_error_screenshot("bid_landlord", device_id=device_id, match_id=match_id)
        return _error_response(4999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})




# ============================================================
# 核心业务函数: 开始下一局
# ============================================================
def start_next_round(device_id: str = "", match_id: str = "", room_id: str = "") -> str:
    """开始下一局，支持多种场景：

    场景 0 — 指定房间 (room_id 有值):
        单次 OCR 扫描所有文本，查找包含 room_id 的文本并点击。
        如果屏幕上存在 room_id 对应的房间名称，直接点击进入。
        如果未找到 room_id，则回退到默认按钮匹配逻辑。

    场景 1 — 游戏中途退出后：识别并点击"继续游戏"
    场景 2 — 斗地主主页面：识别并点击"快速开始"
    场景 3 — 打完一局后：识别并点击"准备"

    Args:
        device_id: 设备 ID，用于截图按设备分目录
        match_id: 对局 ID（可选），体现在截图文件名中
        room_id: 房间 ID/名称（可选），有值时优先匹配屏幕上的房间文本

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"action": "点击的文本"}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}
    """
    _set_device_id(device_id)
    try:
        logger.info("[开始下一局] 开始执行 device_id=%s match_id=%s room_id=%s", device_id, match_id, room_id)
        # time.sleep(1)

        # 单次 OCR 扫描所有文本
        all_texts, _ = _ocr_scan_all()

        # ---- 场景 0: room_id 有值 → 优先在 OCR 结果中查找包含 room_id 的文本 ----
        if room_id:
            max_room_click_retries = 2  # 最多重试次数（含首次）
            room_found_and_clicked = False
            room_all_retries_failed = False

            for retry in range(max_room_click_retries):
                if retry > 0:
                    # 重试前重新 OCR 识别
                    logger.info("[开始下一局] 点击 room_id='%s' 失败，重新 OCR 识别 (第 %d 次)", room_id, retry + 1)
                    # time.sleep(1)
                    all_texts, _ = _ocr_scan_all()

                found_item = None
                for item in all_texts:
                    item_text = item.get("text", "")
                    if room_id in item_text:
                        found_item = item_text
                        break

                if not found_item:
                    # 未找到 room_id 文本
                    if retry == 0:
                        logger.info("[开始下一局] 未在屏幕文本中找到 room_id='%s'，回退到默认按钮匹配", room_id)
                    else:
                        logger.warning("[开始下一局] 重试后仍未找到 room_id='%s'", room_id)
                    break  # 未找到文本，无需继续重试

                logger.info("[开始下一局] 找到包含 room_id='%s' 的文本: '%s'，点击", room_id, found_item)
                if _ocr_find_and_click(found_item, device_id=device_id, match_id=match_id):
                    # time.sleep(0.5)
                    logger.info("[开始下一局] 点击 room_id 文本 '%s' 成功", found_item)
                    room_found_and_clicked = True
                    break
                else:
                    _screenshot_url = _take_error_screenshot("click_room_%s" % room_id, device_id=device_id, match_id=match_id)
                    logger.warning("[开始下一局] 点击 room_id='%s' 文本 '%s' 失败 (第 %d/%d 次)",
                                   room_id, found_item, retry + 1, max_room_click_retries)
            else:
                # for 正常结束 → 所有重试均点击失败
                room_all_retries_failed = True

            if room_found_and_clicked:
                return _success_response({"action": found_item})

            if room_all_retries_failed:
                # 兜底：两次点击房间均失败 → 尝试点击"快速开始"
                logger.warning("[开始下一局] %d 次点击 room_id='%s' 均失败，兜底点击 '快速开始'",
                               max_room_click_retries, room_id)
                if _ocr_find_and_click("快速开始", device_id=device_id, match_id=match_id):
                    # time.sleep(0.5)
                    logger.info("[开始下一局] 兜底点击 '快速开始' 成功")
                    return _success_response({"action": "快速开始", "fallback": True})
                else:
                    _screenshot_url = _take_error_screenshot("click_快速开始", device_id=device_id, match_id=match_id)
                    return _error_response(5005,
                                           "找到包含 room_id='%s' 的文本但 %d 次点击均失败，兜底点击 '快速开始' 也失败" % (room_id, max_room_click_retries),
                                           {"step": "click_room_id_fallback", "room_id": room_id, "error_screenshot": _screenshot_url})

        # ---- 场景 1-3: 默认按钮匹配 ----
        matched, _ = _ocr_scan_find_texts(["继续游戏", "快速开始", "准备"])

        # 按优先级匹配并点击
        for btn_text in ["继续游戏", "快速开始", "准备"]:
            results = matched.get(btn_text, [])
            if results:
                logger.info("[开始下一局] 找到 '%s'，点击", btn_text)
                if _ocr_find_and_click(btn_text, device_id=device_id, match_id=match_id):
                    # time.sleep(0.5)
                    logger.info("[开始下一局] 点击 '%s' 成功 device_id=%s match_id=%s", btn_text, device_id, match_id)
                    return _success_response({"action": btn_text})
                else:
                    _screenshot_url = _take_error_screenshot("click_%s" % btn_text, device_id=device_id, match_id=match_id)
                    return _error_response(5001 if btn_text == "继续游戏" else 5002 if btn_text == "快速开始" else 5003,
                                           "找到 '%s' 但点击失败" % btn_text,
                                           {"step": "click_%s" % btn_text, "error_screenshot": _screenshot_url})

        # 所有按钮都未找到
        logger.warning("[开始下一局] 未找到 '继续游戏'、'快速开始' 或 '准备'")
        _screenshot_url = _take_error_screenshot("find_next_round_button", device_id=device_id, match_id=match_id)
        return _error_response(5004, "未找到 '继续游戏'、'快速开始' 或 '准备'", {"step": "find_next_round_button", "error_screenshot": _screenshot_url})

    except Exception as e:
        logger.error("[开始下一局] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("start_next_round", device_id=device_id, match_id=match_id)
        return _error_response(5999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})




def into_room(data: str) -> str:
    """进入房间：开始下一局

    从 init_actions 中解析各步骤的 command，按 step 顺序执行：
      - step=1, command=Btn_Ready → 开始下一局

    init_actions 格式示例:
      [
        {"step": 1, "command": "Btn_Ready", "cards": [], "purpose": "主角准备就绪"},
      ]

    Args:
        data: 包含 device_id、match_id、init_actions 等字段的字典

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"actions": [...]}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='ready_game',
          parameterTypes=['str'],
          params=[json.dumps({
              "device_id": "device_001",
              "match_id": "match_a3f9b21c",
              "init_actions": [
                  {"step": 1, "command": "Btn_Ready", "cards": []},
                  {"step": 2, "command": "Btn_CallLord", "cards": []}
              ]
          })]
      )
    """
    data = json.loads(data)
    device_id = data.get("device_id", "")
    _set_device_id(device_id)
    match_id = data.get("match_id", "")
    room_id = data.get("RoomID", "")  # 房间 ID（可选），体现在截图文件名中
    room_id = str(room_id) if room_id else ""

    try:
        logger.info("[进入房间] 开始执行 device_id=%s match_id=%s",
                    device_id, match_id)

        # step=1: Btn_Ready → 开始下一局
        start_result_str = start_next_round(device_id=device_id, match_id=match_id, room_id=room_id)
        start_result = json.loads(start_result_str)
        if start_result.get("code") != 0:
            logger.error("[进入房间 ] 开始下一局失败: %s", start_result.get("message"))
            return start_result_str
        start_action = start_result.get("data", {}).get("action", "")
        logger.info("[进入房间] 开始下一局成功，action=%s", start_action)

        logger.info("[进入房间] 流程执行完成 device_id=%s match_id=%s", device_id, match_id)

        # 流程完成后截图，作为成功响应的证据
        into_room_screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)

        return _success_response({"actions": [start_action], "screenshot_url": into_room_screenshot_url or ""})

    except Exception as e:
        logger.error("[进入房间] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("into_room", device_id=device_id, match_id=match_id)
        return _error_response(6998, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})



# ============================================================
# 核心业务函数: 初始化对局（开始下一局 + 叫地主）
# ============================================================
def ready_game(data: str) -> str:
    """初始化对局：先开始下一局，再叫/不叫地主

    从 init_actions 中解析各步骤的 command，按 step 顺序执行：
      - step=1, command=Btn_Ready → 开始下一局
      - step=2, command=Btn_CallLord → 叫地主；command=Btn_Pass → 不叫地主
      - step=3, command=Btn_Double → 加倍（暂不支持，跳过）

    init_actions 格式示例:
      [
        {"step": 1, "command": "Btn_Ready", "cards": [], "purpose": "主角准备就绪"},
        {"step": 2, "command": "Btn_CallLord", "cards": [], "purpose": "主角叫地主"},
        {"step": 3, "command": "Btn_Double", "cards": [], "purpose": "主角加倍"}
      ]

    Args:
        data: 包含 device_id、match_id、init_actions 等字段的字典

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"actions": [...]}}
                    或 {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='ready_game',
          parameterTypes=['str'],
          params=[json.dumps({
              "device_id": "device_001",
              "match_id": "match_a3f9b21c",
              "init_actions": [
                  {"step": 1, "command": "Btn_Ready", "cards": []},
                  {"step": 2, "command": "Btn_CallLord", "cards": []}
              ]
          })]
      )
    """
    data = json.loads(data)
    device_id = data.get("device_id", "")
    _set_device_id(device_id)
    match_id = data.get("match_id", "")
    room_id = data.get("RoomID", "")  # 房间 ID（可选），体现在截图文件名中
    room_id = str(room_id) if room_id else ""
    init_actions = data.get("init_actions", [])

    try:
        logger.info("[初始化对局] 开始执行 device_id=%s match_id=%s init_actions=%s",
                    device_id, match_id, init_actions)

        # 按 step 排序，确保执行顺序正确
        sorted_actions = sorted(init_actions, key=lambda a: a.get("step", 0))

        executed_actions = []

        for act in sorted_actions:
            step = act.get("step", 0)
            command = act.get("command", "")
            purpose = act.get("purpose", "")
            logger.info("[初始化对局] 执行 step=%d command=%s purpose=%s", step, command, purpose)

            # step=1: Btn_Ready → 开始下一局
            if command == "Btn_Ready":
                start_result_str = start_next_round(device_id=device_id, match_id=match_id, room_id=room_id)
                start_result = json.loads(start_result_str)
                if start_result.get("code") != 0:
                    logger.error("[初始化对局] 开始下一局失败: %s", start_result.get("message"))
                    return start_result_str
                start_action = start_result.get("data", {}).get("action", "")
                logger.info("[初始化对局] 开始下一局成功，action=%s", start_action)
                executed_actions.append({"step": step, "command": command, "result": "ok", "action": start_action})

            # step=2: Btn_CallLord → 叫地主；Btn_Pass → 不叫地主
            elif command in ["Btn_CallLord", "Btn_NoCall"]:
                bid_action = "call" if command == "Btn_CallLord" else "pass"
                bid_result_str = bid_landlord(action=bid_action, device_id=device_id, match_id=match_id)
                bid_result = json.loads(bid_result_str)
                if bid_result.get("code") != 0:
                    logger.error("[初始化对局] 叫/不叫地主失败: %s", bid_result.get("message"))
                    return bid_result_str
                logger.info("[初始化对局] 叫/不叫地主成功，action=%s", bid_action)
                executed_actions.append({"step": step, "command": command, "result": "ok", "bid_action": bid_action})

            # step=3+: 暂不支持的 command，跳过
            else:
                logger.info("[初始化对局] step=%d command=%s 暂不支持，跳过", step, command)
                executed_actions.append({"step": step, "command": command, "result": "skipped"})

        logger.info("[初始化对局] 流程执行完成 device_id=%s match_id=%s", device_id, match_id)

        # 流程完成后截图，作为成功响应的证据
        ready_screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)

        return _success_response({"actions": executed_actions, "screenshot_url": ready_screenshot_url or ""})

    except Exception as e:
        logger.error("[初始化对局] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("ready_game", device_id=device_id, match_id=match_id)
        return _error_response(6999, "执行异常: %s" % str(e), {"error_screenshot": _screenshot_url})


# ============================================================
# 识别接口调用
# ============================================================
def _load_card_recognition_api_url() -> str:
    """从 rpa_service_config.json 读取牌面识别接口 URL"""
    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return ""
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        url = data.get("card_recognition_api_url", "").strip()
        return url
    except Exception as e:
        logger.error("[配置] 读取 card_recognition_api_url 失败: %s", e)
        return ""


# 斗地主牌面排序顺序: B(大王) > L(小王) > 2 > A > K > Q > J > x(10) > 9 > 8 > 7 > 6 > 5 > 4 > 3
_DOUDIZHU_CARD_ORDER = {"B": 0, "L": 1, "2": 2, "A": 3, "K": 4, "Q": 5, "J": 6, "x": 7,
                         "9": 8, "8": 9, "7": 10, "6": 11, "5": 12, "4": 13, "3": 14}


def _sort_doudizhu_cards(cards: list) -> list:
    """按斗地主牌面大小排序

    排序规则（从大到小）: B(大王) | L(小王) | 2 | A | K | Q | J | x(10) | 9 | 8 | 7 | 6 | 5 | 4 | 3

    Args:
        cards: 牌面 label 列表，如 ["7", "4", "B", "3", "K"]

    Returns:
        排序后的列表，如 ["B", "K", "7", "4", "3"]
    """
    return sorted(cards, key=lambda c: _DOUDIZHU_CARD_ORDER.get(c, 99))


# 识别接口重试配置
RECOGNITION_MAX_ATTEMPTS = 3        # 识别接口最多尝试次数（含首次）
RECOGNITION_RETRY_INTERVAL = 0.3    # 识别重试间隔秒


def _fetch_recognition_with_retry(recog_future, screenshot_url: str, device_id: str = "") -> dict:
    """获取牌面识别结果，失败/超时时重试，最多 RECOGNITION_MAX_ATTEMPTS 次

    首次优先取并发 future 结果（如有，3s 超时）；后续重试走串行 call_card_recognition_api。
    用于 detect_game_perception 出牌分支，应对识别接口偶发超时/网络抖动。

    Args:
        recog_future: 并发提交的识别 future（可为 None）
        screenshot_url: 截图 URL，串行重试时用
        device_id: 设备 ID

    Returns:
        识别结果 dict，成功 {"ok": True, ...}，失败 {"ok": False, "error": ...}
    """
    _set_device_id(device_id)
    result = {"ok": False, "error": "no attempt made"}
    for attempt in range(1, RECOGNITION_MAX_ATTEMPTS + 1):
        # 第 1 次且有并发 future：优先取 future 结果
        if attempt == 1 and recog_future is not None:
            try:
                result = recog_future.result(timeout=3.0)
                logger.debug("[感知检测] 取得并发识别结果 (第%d次)", attempt)
            except Exception as e:
                logger.warning("[感知检测] 并发识别结果获取异常/超时 (%d/%d): %s",
                               attempt, RECOGNITION_MAX_ATTEMPTS, e)
                result = {"ok": False, "error": "recognition timeout: %s" % e}
        else:
            # 重试：串行调用识别接口
            if not screenshot_url:
                logger.warning("[感知检测] 识别重试跳过：screenshot_url 为空 (%d/%d)",
                               attempt, RECOGNITION_MAX_ATTEMPTS)
                break
            logger.info("[感知检测] 识别接口第 %d/%d 次尝试", attempt, RECOGNITION_MAX_ATTEMPTS)
            result = call_card_recognition_api(screenshot_url, device_id=device_id)

        if result and result.get("ok"):
            return result

        # 未成功，间隔后继续
        if attempt < RECOGNITION_MAX_ATTEMPTS:
            time.sleep(RECOGNITION_RETRY_INTERVAL)

    logger.warning("[感知检测] 识别接口已尝试 %d 次仍失败: %s",
                   RECOGNITION_MAX_ATTEMPTS, (result or {}).get("error"))
    return result or {"ok": False,
                      "error": "recognition failed after %d attempts" % RECOGNITION_MAX_ATTEMPTS}


def call_card_recognition_api(screenshot_url: str, device_id: str = "", raw_response: bool = False) -> dict:
    """调用牌面识别接口，识别截图中的扑克牌

    识别接口协议:
      请求: POST http://192.168.102.144:9000/detect/doudizhu
            Content-Type: application/json
            Body: {"uuid": "请求id", "img": "图片地址(URL)"}
      返回: {"uuid": "请求id", "objects": [{"label": "7", "coordinate": [x, y], "shape": [w, h]}, ...]}

    Args:
        screenshot_url: 截图的网络地址 (ws:// 或 http:// URL)
        device_id: 设备 ID（可选，用于日志追踪）
        raw_response: 是否直接返回识别接口的原始响应。
                      False (默认): 提取所有牌面，返回 {"ok": True, "cards": [...], "objects": [...]}
                      True: 直接返回接口原始 JSON，不提取 cards 字段

    Returns:
        dict: raw_response=False 时
                {"ok": True, "cards": ["3", "4", ...], "objects": [...]} 识别成功
                {"ok": False, "error": "错误描述"}                       识别失败
              raw_response=True 时
                直接返回识别接口的原始响应 dict（可能包含 uuid、objects 等字段）

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='call_card_recognition_api',
          parameterTypes=['str', 'str'],
          params=['ws://192.168.58.27:8765/files/xxx.png', 'device_001']
      )
    """
    _set_device_id(device_id)
    import uuid as uuid_module

    api_url = _load_card_recognition_api_url()
    if not api_url:
        logger.warning("[识别接口] card_recognition_api_url 未配置，跳过识别")
        return {"ok": False, "error": "card_recognition_api_url not configured"}

    if not screenshot_url:
        logger.warning("[识别接口] screenshot_url 为空")
        return {"ok": False, "error": "screenshot_url is empty"}

    try:
        import requests

        req_uuid = uuid_module.uuid4().hex[:16]
        payload = {
            "uuid": req_uuid,
            "img": screenshot_url,
        }

        logger.info("[识别接口] 调用识别接口 url=%s payload=%s device_id=%s",
                     api_url, payload, device_id)

        resp = requests.post(api_url, json=payload, timeout=30)

        if resp.status_code != 200:
            logger.error("[识别接口] HTTP 状态码 %d: %s", resp.status_code, resp.text[:200])
            return {"ok": False, "error": "HTTP {} {}".format(resp.status_code, resp.text[:200])}

        result = resp.json()
        logger.debug("[识别接口] 识别结果: %s", result)

        # 直接返回原始响应
        if raw_response:
            logger.info("[识别接口] raw_response 模式，直接返回原始结果 uuid=%s", req_uuid)
            return result

        # 提取所有 label（牌面）
        objects = result.get("objects", [])
        cards = []
        for obj in objects:
            label = obj.get("label", "")
            if label:
                cards.append(label)

        # 按斗地主牌面顺序排列: B(大王) > L(小王) > 2 > A > K > Q > J > x(10) > 9 > ... > 3
        cards = _sort_doudizhu_cards(cards)

        logger.info("[识别接口] 识别成功 uuid=%s 牌数=%d cards=%s", req_uuid, len(cards), cards)
        return {"ok": True, "cards": cards, "objects": objects}

    except ImportError:
        logger.error("[识别接口] requests 库未安装")
        return {"ok": False, "error": "requests library not installed"}
    except Exception as e:
        logger.error("[识别接口] 调用异常: %s", e, exc_info=True)
        return {"ok": False, "error": str(e)}


# ============================================================
# 核心业务函数: 游戏感知检测（心跳 tick 调用）
# ============================================================
def _take_and_upload_perception_screenshot(device_id: str = "", match_id: str = "") -> Optional[str]:
    """感知检测专用截图并上传，返回 HTTP 网络图片地址

    识别接口要求 HTTP/HTTPS 图片地址，不兼容 ws:// 协议。
    因此优先用 screenshot_helper 截图（保存到 _SCREENSHOT_BASE_DIR），
    再通过 _local_path_to_url 转为文件服务器 HTTP URL。
    若文件服务器未配置，回退到 WS 文件服务上传（ws:// URL）。

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        HTTP 网络图片地址，失败返回 None
    """
    _set_device_id(device_id)
    # 方案1：用 screenshot_helper 截图 → HTTP 文件服务器 URL（识别接口兼容）
    local_path = take_screenshot("perception", "detect", device_id=device_id, match_id=match_id)
    if local_path:
        http_url = _local_path_to_url(local_path)
        if http_url:
            logger.debug("[感知截图] HTTP URL: %s", http_url)
            return http_url
        # 文件服务器未配置，截图文件已存在，继续尝试其他方式
        logger.debug("[感知截图] 文件服务器未配置，尝试 WS 上传")

        # 方案2：WS 文件服务上传（返回 ws:// URL，识别接口不兼容，仅作回退）
        try:
            from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
            with open(local_path, "rb") as f:
                file_bytes = f.read()
            descriptor_str = WebSocketCommunicationAdapter.get_instance().send_file_to_service(
                os.path.basename(local_path), file_bytes,
            )
            if descriptor_str:
                descriptor = json.loads(descriptor_str)
                ws_url = descriptor.get("ws_url", "")
                if ws_url:
                    logger.debug("[感知截图] WS上传成功(回退): %s", ws_url)
                    return ws_url
                logger.warning("[感知截图] WS上传返回描述符但无 ws_url: %s", descriptor_str[:200])
            else:
                logger.warning("[感知截图] WS上传返回空描述符")
        except Exception as e:
            logger.warning("[感知截图] WS上传异常: %s", e)

        # 方案3：返回本地路径（最后回退）
        logger.warning("[感知截图] 截图成功但无法获取网络地址: %s", local_path)
        return local_path

    logger.warning("[感知截图] take_screenshot 失败")
    return None


# ============================================================
# 核心业务函数: 托管感知检测与自动取消
# ============================================================
def _click_screen_center() -> bool:
    """点击屏幕中心点坐标（用于触发取消托管等 UI 操作）

    通过 Appium driver 获取屏幕宽高，计算中心坐标后点击。

    Returns:
        True 点击成功，False 点击失败
    """
    try:
        from auto_engine_client.api.appium.automator import click, get_display_width, get_display_height
        width = get_display_width()
        height = get_display_height()
        if width <= 0 or height <= 0:
            logger.warning("[点击中心] 获取屏幕尺寸异常 width=%d height=%d，使用默认值", width, height)
            width, height = 720, 1280  # 默认分辨率兜底
        center_x = width // 2
        center_y = height // 2
        logger.info("[点击中心] 屏幕中心坐标 (%d, %d)", center_x, center_y)
        click(center_x, center_y)
        return True
    except ImportError:
        logger.error("[点击中心] auto_engine_client.api.appium.automator 未安装")
        return False
    except Exception as e:
        logger.error("[点击中心] 点击异常: %s", e)
        return False


def _handle_hosted_cancel(device_id: str = "", match_id: str = "") -> Optional[Dict[str, str]]:
    """托管取消执行流程（已确认检测到"点击取消托管"后调用）

    执行流程:
      1. 截图（托管状态证据）
      2. 点击屏幕中心点坐标 → 触发取消托管功能
      3. 立即上抛事件，不等待云端操作，不做二次 OCR 验证

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        感知事件字典 {"resId": "EVENT_GAME_HOSTED", "text": "..."}
    """
    _set_device_id(device_id)
    try:
        # ---- Step 1: 截图（托管状态证据） ----
        screenshot = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)
        logger.info("[托管取消] 截图（托管状态）: %s", screenshot or "失败")

        # ---- Step 2: 点击屏幕中心 → 触发取消托管 ----
        click_ok = _click_screen_center()
        if not click_ok:
            logger.warning("[托管取消] 点击屏幕中心失败")

        # ---- Step 3: 立即上抛事件，不等待云端操作 ----
        perception_data = {
            "event_type": EVENT_GAME_HOSTED,
            "hosted_status": "cancelled",
            "message": "识别到托管，已点击取消托管",
            "screenshot_url": screenshot or "",
            "click_ok": click_ok,
            "error": None,
        }
        logger.info("[托管取消] 已点击取消托管，立即上抛事件")
        return {
            "resId": EVENT_GAME_HOSTED,
            "text": json.dumps(perception_data, ensure_ascii=False),
        }

    except Exception as e:
        logger.error("[托管取消] 异常: %s", e, exc_info=True)
        perception_data = {
            "event_type": EVENT_GAME_HOSTED,
            "hosted_status": "error",
            "message": "托管取消执行异常",
            "screenshot_url": "",
            "click_ok": False,
            "error": "hosted_cancel_exception: {}".format(str(e)),
        }
        return {
            "resId": EVENT_GAME_HOSTED,
            "text": json.dumps(perception_data, ensure_ascii=False),
        }


# ============================================================
# 核心业务函数: 确认弹窗处理（点"确定"后上抛，通用）
# ============================================================
def _handle_confirm_popup(event_type: str, log_tag: str, success_msg: str,
                          device_id: str = "", match_id: str = "",
                          confirm_coords: Optional[list] = None) -> Optional[Dict[str, str]]:
    """确认弹窗处理流程 — 截图 → 点击"确定" → 上抛事件（不等待）

    通用处理"服务连接断开"/"进入游戏失败"等弹窗场景：
    OCR 已识别到提示文本和"确定"按钮，直接用坐标点击，避免二次 OCR。

    Args:
        event_type: 事件类型常量，如 EVENT_GAME_DISCONNECTED / EVENT_GAME_ENTER_FAILED
        log_tag: 日志标签，如 "[服务断开]" / "[进入失败]"
        success_msg: 成功消息，如 "识别到服务连接断开，已点击确定"
        device_id: 设备 ID
        match_id: 对局 ID（可选）
        confirm_coords: matched["确定"] 的 OCR 结果列表，每项含 {"text", "rect":(x1,y1,x2,y2)}

    Returns:
        感知事件字典 {"resId": event_type, "text": "..."}
    """
    try:
        # ---- Step 1: 截图（状态证据） ----
        screenshot = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)
        logger.info("%s 截图: %s", log_tag, screenshot or "失败")

        # ---- Step 2: 点击 "确定" 按钮（优先使用 matched 中已有的坐标） ----
        click_ok = False
        if confirm_coords:
            try:
                # rect 格式: (x1, y1, x2, y2) 即 (left, top, right, bottom)
                # 使用中心点点击，比右下角更可靠（右下角可能落在按钮边缘外）
                rect = confirm_coords[0].get("rect", ())
                if isinstance(rect, (tuple, list)) and len(rect) == 4:
                    x = (int(rect[0]) + int(rect[2])) // 2
                    y = (int(rect[1]) + int(rect[3])) // 2
                    from auto_engine_client.api.appium.automator import click
                    click(x, y)
                    click_ok = True
                    logger.info("%s 使用 matched 坐标点击 '确定' 中心点 at (%d, %d) [rect=%s]",
                                log_tag, x, y, tuple(rect))
            except Exception as e:
                logger.warning("%s 使用 matched 坐标点击 '确定' 失败: %s", log_tag, e)

        if not click_ok:
            logger.warning("%s 无坐标或点击失败，尝试点击屏幕中心", log_tag)
            click_ok = _click_screen_center()

        # ---- Step 3: 立即上抛事件，不等待云端操作 ----
        perception_data = {
            "event_type": event_type,
            "message": success_msg,
            "screenshot_url": screenshot or "",
            "click_ok": click_ok,
            "error": None,
        }
        logger.info("%s 已点击确定，立即上抛事件", log_tag)
        return {
            "resId": event_type,
            "text": json.dumps(perception_data, ensure_ascii=False),
        }

    except Exception as e:
        logger.error("%s 异常: %s", log_tag, e, exc_info=True)
        perception_data = {
            "event_type": event_type,
            "message": "确认弹窗处理异常",
            "screenshot_url": "",
            "click_ok": False,
            "error": "confirm_popup_exception: {}".format(str(e)),
        }
        return {
            "resId": event_type,
            "text": json.dumps(perception_data, ensure_ascii=False),
        }


def detect_hosted_perception(device_id: str = "", match_id: str = "") -> Optional[Dict[str, str]]:
    """托管感知检测 — 识别"点击取消托管"后自动取消托管并上抛结果

    此方法可独立调用，内部自行做 OCR 检测。
    在 detect_game_perception 中已合并为单次 OCR，不再调用此方法，
    而是直接调用 _handle_hosted_cancel 省去首次 OCR。

    执行流程:
      1. 单次 OCR 扫描检测 "点击取消托管"
      2. 如果识别到 → 调用 _handle_hosted_cancel 执行取消流程
      3. 未识别到 → 返回 None

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        感知事件字典 {"resId": "EVENT_GAME_HOSTED", "text": "..."} 或 None

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='detect_hosted_perception',
          parameterTypes=['str', 'str'],
          params=['device_001', 'match_a3f9b21c']
      )
    """
    _set_device_id(device_id)
    try:
        logger.debug("[托管感知] 开始检测 device_id=%s match_id=%s", device_id, match_id)

        # 单次 OCR 扫描检测 "点击取消托管"
        matched, _ = _ocr_scan_find_texts(["点击取消托管"])
        if not matched.get("点击取消托管", []):
            logger.debug("[托管感知] 未检测到 '点击取消托管'")
            return None

        logger.info("[托管感知] 检测到 '点击取消托管'，进入取消托管流程")
        return _handle_hosted_cancel(device_id=device_id, match_id=match_id)

    except Exception as e:
        logger.error("[托管感知] 异常: %s", e, exc_info=True)
        perception_data = {
            "event_type": EVENT_GAME_HOSTED,
            "hosted_status": "error",
            "message": "托管感知检测异常",
            "screenshot_url": "",
            "click_ok": False,
            "error": "hosted_perception_exception: {}".format(str(e)),
        }
        return {
            "resId": EVENT_GAME_HOSTED,
            "text": json.dumps(perception_data, ensure_ascii=False),
        }


# ============================================================
# 心跳等待控制
# ============================================================
def cancel_event_wait(data: str = "") -> str:
    """取消心跳等待，强制进入下一轮感知检测

    调用场景：感知事件已处理完成，但心跳线程仍阻塞在等待云端响应时，
    调用此方法可强制唤醒等待，继续下一轮循环。

    Args:
        data: 设备 ID 字符串，或包含 device_id 的 JSON 字符串
              - 纯字符串: "10AD952G9H000G2"
              - JSON: '{"device_id": "10AD952G9H000G2"}'
              - 空字符串或不传: 取消当前全局心跳等待

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"robot_id": "..."}}
                    或 {"code": 非0, "message": "错误说明", "data": null}

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='cancel_event_wait',
          parameterTypes=['str'],
          params=['{"device_id": "10AD952G9H000G2"}']
      )
    """
    # 兼容纯字符串和 JSON 两种参数格式
    device_id = ""
    if data and isinstance(data, str):
        data_stripped = data.strip()
        if data_stripped.startswith("{"):
            # JSON 格式: {"device_id": "10AD952G9H000G2"}
            try:
                parsed = json.loads(data_stripped)
                device_id = parsed.get("device_id", "")
            except (json.JSONDecodeError, TypeError):
                device_id = data_stripped
        else:
            # 纯字符串: "10AD952G9H000G2"
            device_id = data_stripped

    try:
        from rpa_service import get_heartbeat_publisher
        publisher = get_heartbeat_publisher()
        logger.info("[取消等待] 调试 device_id='%s' publisher=%s publisher._robot_id='%s'",
                    device_id, publisher is not None, publisher._robot_id if publisher else None)
        if device_id:
            if publisher and publisher._robot_id == device_id:
                publisher._response_event.set()
                logger.info("[取消等待] 已取消设备 %s 的心跳等待", device_id)
                return _success_response({"robot_id": device_id}, "已取消心跳等待")
            return _error_response(9001, "未找到对应设备的心跳发布者")
        else:
            if publisher:
                publisher._response_event.set()
                logger.info("[取消等待] 已取消全局心跳等待")
                return _success_response({"robot_id": publisher._robot_id}, "已取消心跳等待")
            return _error_response(9002, "未启动心跳发布者")
    except Exception as e:
        logger.error("[取消等待] 异常: %s", e)
        return _error_response(9999, "取消等待异常: %s" % str(e))


def detect_game_perception(device_id: str = "", match_id: str = "") -> Optional[Dict[str, str]]:
    """游戏感知检测 — 每次心跳 tick 调用一次

    检测逻辑（单次 OCR 扫描，按优先级从高到低判断）:
      1. 匹配到 "点击取消托管" → 托管状态 → 自动取消托管 → 返回 EVENT_GAME_HOSTED
      2. 匹配到 "服务连接断开" → 点击"确定" → 返回 EVENT_GAME_DISCONNECTED
      3. 匹配到 "进入游戏失败" → 点击"确定" → 返回 EVENT_GAME_ENTER_FAILED
      4. 匹配到 "出牌" 或 "提示" → 轮到我出牌
         ├── 截图 → 调用识别接口 → 返回 EVENT_GAME_TURN_START（识别成功）
         └── 截图 → 调用识别接口 → 返回 EVENT_GAME_RECOGNITION_ERROR（识别异常）
      5. 匹配到 "继续游戏" → 牌局结束 → 返回 EVENT_GAME_OVER
      6. 以上都未找到 → 无感知事件（返回 None）

    注意: 托管取消、服务断开、进入失败流程中点击后立即上抛事件，不阻塞等待云端响应。

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        感知事件字典 {"resId": "...", "text": "..."} 或 None

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='detect_game_perception',
          parameterTypes=['str', 'str'],
          params=['device_001', 'match_a3f9b21c']
      )
    """
    _set_device_id(device_id)
    try:
        logger.info("[感知检测] 开始 device_id=%s match_id=%s", device_id, match_id)

        # ============================================================
        # 方案P：并行执行 OCR 接口 + 牌面识别接口
        # 流程：截图(同步) → 拿到截图URL → 并发[远程OCR + 识别接口]
        #      → OCR结果先返回判定事件 → 出牌分支取识别结果，非出牌分支丢弃识别结果
        # ============================================================
        from rpa_service_app.game_hall.screenshot_helper import _build_screenshot_path
        from concurrent.futures import ThreadPoolExecutor

        ocr_screenshot_path = _build_screenshot_path("perception", "detect", device_id=device_id, match_id=match_id)
        target_texts = ["点击取消托管", "服务连接断开", "进入游戏失败", "确定", "出牌", "提示", "继续游戏"]
        matched = {text: [] for text in target_texts}
        ocr_saved_path = ""
        recog_future = None
        screenshot_url = None

        # 1) 截图（同步，必须先有截图文件才能并发）
        if REMOTE_OCR_ENABLED:
            try:
                from auto_engine_client.api.appium.automator import snapshot
                ok = snapshot(ocr_screenshot_path, use_adb=True)
                if ok and os.path.isfile(ocr_screenshot_path):
                    ocr_saved_path = ocr_screenshot_path
                else:
                    logger.warning("[感知检测] 截图失败 path=%s, 将回退本地OCR模式", ocr_screenshot_path)
            except Exception as e:
                logger.warning("[感知检测] 截图异常: %s, 将回退本地OCR模式", e)

            # 2) 拿到截图URL；并发提交 远程OCR + 识别接口
            if ocr_saved_path:
                screenshot_url = _local_path_to_url_with_fallback(ocr_saved_path, device_id=device_id)

            if screenshot_url:
                executor = ThreadPoolExecutor(max_workers=2)
                try:
                    ocr_future = executor.submit(_remote_ocr_scan_find_texts, target_texts, ocr_saved_path)
                    recog_future = executor.submit(call_card_recognition_api, screenshot_url, device_id=device_id)

                    # OCR 先返回，用于事件分流
                    matched_remote, ocr_ok = ocr_future.result()
                    if ocr_ok:
                        matched = matched_remote
                    else:
                        # 远程OCR失败，回退本地OCR（仍保留 recog_future 供出牌分支使用）
                        logger.warning("[感知检测] 远程OCR失败，回退本地OCR")
                        matched, _ = _ocr_scan_find_texts(target_texts, screenshot_path=ocr_saved_path)
                finally:
                    # 不立即 shutdown，避免阻塞 recog_future；让 GC 自然清理
                    executor.shutdown(wait=False)
            else:
                # 无 URL：远程OCR/识别接口都做不了，完全回退本地OCR串行流程
                logger.warning("[感知检测] 无法获取截图URL，回退本地OCR串行流程")
                matched, ocr_saved_path = _ocr_scan_find_texts(target_texts, screenshot_path=ocr_screenshot_path)
        else:
            # 关闭远程OCR开关，走旧的本地OCR串行流程
            matched, ocr_saved_path = _ocr_scan_find_texts(target_texts, screenshot_path=ocr_screenshot_path)

        # ---- 检测 0: 托管状态 (匹配到 "点击取消托管") ----
        if matched.get("点击取消托管", []):
            logger.info("[感知检测] 检测到 '点击取消托管'，进入取消托管流程")
            return _handle_hosted_cancel(device_id=device_id, match_id=match_id)

        # ---- 检测 1: 服务连接断开 (匹配到 "服务连接断开") ----
        if matched.get("服务连接断开", []):
            logger.info("[感知检测] 检测到 '服务连接断开'，进入断开处理流程")
            confirm_coords = matched.get("确定", [])
            return _handle_confirm_popup(
                EVENT_GAME_DISCONNECTED, "[服务断开]", "识别到服务连接断开，已点击确定",
                device_id=device_id, match_id=match_id, confirm_coords=confirm_coords)

        # ---- 检测 2: 进入游戏失败 (匹配到 "进入游戏失败") ----
        if matched.get("进入游戏失败", []):
            logger.info("[感知检测] 检测到 '进入游戏失败'，进入失败处理流程")
            confirm_coords = matched.get("确定", [])
            return _handle_confirm_popup(
                EVENT_GAME_ENTER_FAILED, "[进入失败]", "识别到进入游戏失败，已点击确定",
                device_id=device_id, match_id=match_id, confirm_coords=confirm_coords)

        # ---- 检测 3: 轮到我出牌 (匹配到 "出牌" 或 "提示") ----
        turn_found = matched.get("出牌", []) or matched.get("提示", [])
        if turn_found:
            logger.info("[感知检测] 检测到 '出牌'/'提示'，轮到我出牌")

            # 取识别接口结果：方案P下识别接口已与OCR并发提交
            # 失败/超时重试最多 RECOGNITION_MAX_ATTEMPTS 次（首次取 future，后续串行重试）
            if recog_future is not None:
                recognition_result = _fetch_recognition_with_retry(
                    recog_future, screenshot_url, device_id=device_id)
            else:
                # 串行回退路径：识别接口未并发提交，补调（含重试）
                if not screenshot_url:
                    screenshot_url = _take_and_upload_perception_screenshot(
                        device_id=device_id, match_id=match_id)
                recognition_result = _fetch_recognition_with_retry(
                    None, screenshot_url, device_id=device_id)

            if recognition_result.get("ok"):
                # 识别成功 → EVENT_GAME_TURN_START
                cards = recognition_result.get("cards", [])
                objects = recognition_result.get("objects", [])

                # 按区域分类牌面（自己手牌、左边玩家牌、右边玩家牌等）
                classified_cards = {}
                try:
                    from rpa_service_app.card_game.card_counter_module import (
                        CardDeckManager, DoudizhuCardClassifier, get_classifier_config_for_device,
                    )
                    deck = CardDeckManager.get_or_create(device_id)
                    if deck.classifier:
                        classified = deck.classifier.classify_cards_by_region(objects)
                    else:
                        # 分类器未配置，根据 device_id 自动创建
                        config = get_classifier_config_for_device(device_id)
                        if config:
                            classifier = DoudizhuCardClassifier(
                                screen_width=config.get("screen_width", 2080),
                                screen_height=config.get("screen_height", 960),
                                bottom_cards_y_end=config.get("bottom_cards_y_end"),
                                player_play_y_end=config.get("player_play_y_end"),
                                self_play_y_end=config.get("self_play_y_end"),
                                center_x=config.get("center_x"),
                            )
                        else:
                            # 无设备配置，使用默认参数
                            classifier = DoudizhuCardClassifier(
                                screen_width=2080,
                                screen_height=960,
                            )
                        classified = classifier.classify_cards_by_region(objects)

                    # 提取三区域牌面标签列表
                    classified_cards = {
                        "my_hand": [c.get("label", "") for c in classified.get("自己手牌", [])],
                        "left_player": [c.get("label", "") for c in classified.get("左边玩家出牌", [])],
                        "right_player": [c.get("label", "") for c in classified.get("右边玩家出牌", [])],
                    }

                    # 提取自己手牌区域的坐标信息并存储到 DeviceDeck（供出牌时使用识别坐标兜底）
                    my_hand_cards_with_coords = []
                    for c in classified.get("自己手牌", []):
                        center = c.get("center", (0, 0))
                        if center:
                            my_hand_cards_with_coords.append({
                                "label": c.get("label", ""),
                                "x": float(center[0]),
                                "y": float(center[1]),
                            })
                    if my_hand_cards_with_coords:
                        deck.set_recognized_hand_cards(my_hand_cards_with_coords)
                        logger.info("[感知检测] 已存储手牌坐标供出牌使用, 共 %d 张", len(my_hand_cards_with_coords))

                    logger.info("[感知检测] 牌面分类 自己手牌=%s 左边玩家出牌=%s 右边玩家出牌=%s",
                                classified_cards["my_hand"],
                                classified_cards["left_player"],
                                classified_cards["right_player"])
                except Exception as e:
                    logger.warning("[感知检测] 牌面分类异常: %s", e, exc_info=True)

                perception_data = {
                    "event_type": EVENT_GAME_TURN_START,
                    "cards": cards,
                    "classified_cards": classified_cards,
                    "screenshot_url": screenshot_url or "",
                    "error": None,
                }
                logger.info("[感知检测] 识别成功 cards=%s", cards)
                return {
                    "resId": EVENT_GAME_TURN_START,
                    "text": json.dumps(perception_data, ensure_ascii=False),
                }
            else:
                # 识别异常 → EVENT_GAME_RECOGNITION_ERROR
                error_msg = recognition_result.get("error", "unknown")
                perception_data = {
                    "event_type": EVENT_GAME_RECOGNITION_ERROR,
                    "cards": [],
                    "screenshot_url": screenshot_url or "",
                    "error": error_msg,
                }
                logger.warning("[感知检测] 识别接口异常: %s", error_msg)
                return {
                    "resId": EVENT_GAME_RECOGNITION_ERROR,
                    "text": json.dumps(perception_data, ensure_ascii=False),
                }

        # ---- 检测 4: 牌局结束 (匹配到 "继续游戏") ----
        game_over_found = matched.get("继续游戏", [])
        if game_over_found:
            logger.info("[感知检测] 检测到 '继续游戏'，牌局结束")
            # 重置记牌器（清除已出牌/手牌/识别坐标等每局变化的数据，保留定位器和分类器）
            try:
                from rpa_service_app.card_game.card_counter_module import CardDeckManager
                if device_id:
                    deck = CardDeckManager.get_or_create(device_id)
                    deck.reset()
                    logger.info("[感知检测] 已重置记牌器 device_id=%s", device_id)
            except Exception as e:
                logger.warning("[感知检测] 重置记牌器异常: %s", e, exc_info=True)

            screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)
            perception_data = {
                "event_type": EVENT_GAME_OVER,
                "cards": [],
                "screenshot_url": screenshot_url or "",
                "error": None,
            }
            return {
                "resId": EVENT_GAME_OVER,
                "text": json.dumps(perception_data, ensure_ascii=False),
            }

        # ---- 无感知事件 ----
        logger.debug("[感知检测] 未检测到感知事件 device_id=%s", device_id)
        return None

    except Exception as e:
        logger.error("[感知检测] 异常: %s", e, exc_info=True)
        # 感知异常也上抛，避免静默丢失
        return {
            "resId": EVENT_GAME_RECOGNITION_ERROR,
            "text": json.dumps({
                "event_type": EVENT_GAME_RECOGNITION_ERROR,
                "cards": [],
                "screenshot_url": "",
                "error": "perception_detect_exception: {}".format(str(e)),
            }, ensure_ascii=False),
        }


# ============================================================
# 核心业务函数: 执行场景动作（阶段4 主入口）
# ============================================================
def execute_scene_action(action_payload_json: str) -> str:
    """执行场景动作 — 阶段4主入口，远程函数样式

    Worker 通过 invoke_native_method 调用，引擎根据动作类型执行出牌或不出。

    动作类型:
      - ACTION_PLAY ("play"): 出牌 — 解析牌面 → 点击牌 → 点击出牌按钮 → 验证结果
      - ACTION_PASS ("pass"): 不出 — OCR 检测并点击"不出"按钮

    action_payload_json 格式（占位，后续 Worker 端可调整）:
      {
          "action": "play" 或 "pass",
          "cards": "3,3,4" (仅 play 时，逗号分隔牌面，CARD_RANKS格式),
          "device_id": "device_001",
          "match_id": "match_xxx"
      }

    Args:
        action_payload_json: JSON 字符串，包含动作类型和牌面数据

    Returns:
        JSON 字符串:
          成功: {"code": 0, "message": "ok", "data": {"action": "play", "cards": "3,3,4", ...}}
          失败: {"code": 非0, "message": "错误说明", "data": {"step": "失败步骤", ...}}

    远程调用示例:
      invoke_native_method(
          className='game_hall.game_entry_module',
          methodName='execute_scene_action',
          parameterTypes=['str'],
          params=[json.dumps({"action": "play", "cards": "3,3,4", "device_id": "device_001", "match_id": "match_xxx"})]
      )
    """
    try:
        payload = json.loads(action_payload_json)
    except (json.JSONDecodeError, TypeError) as e:
        return _error_response(8001, "action_payload JSON 解析失败: %s" % str(e))

    action = payload.get("action", "").strip().lower()
    cards_str = payload.get("cards", "")
    device_id = payload.get("device_id", "")
    _set_device_id(device_id)
    match_id = payload.get("match_id", "")

    logger.info("[场景动作] 开始执行 action=%s cards=%s device_id=%s match_id=%s",
                action, cards_str, device_id, match_id)

    if action == ACTION_PLAY:
        result = _play_cards(cards_str, device_id=device_id, match_id=match_id)
    elif action == ACTION_PASS:
        result = _pass_turn(device_id=device_id, match_id=match_id)
    else:
        result = _error_response(8002, "未知动作类型: '%s'，支持: play/pass" % action)

    logger.info("[场景动作] 执行完成 action=%s 响应数据=%s", action, result)
    return result


# ============================================================
# 核心业务函数: 不出（过牌）
# ============================================================
def _pass_turn(device_id: str = "", match_id: str = "") -> str:
    """不出/过牌 — 优先使用记忆坐标点击"不出"/"不叫"/"不抢"按钮，截图验证

    执行流程:
      1. 优先使用记忆坐标直接点击"不出"按钮（跳过 OCR，快速执行）
      2. 若无记忆坐标，OCR 扫描并点击
      3. 点击前后截图，响应中包含截图信息（与出牌数据结构一致）

    Args:
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        JSON 字符串，成功时 data 含:
          - action: "pass"
          - screenshot_url: 点击后感知截图 URL
          - button_text: 实际点击的按钮文本
          - coords: 点击坐标 {"x": int, "y": int}
    """
    _set_device_id(device_id)
    try:
        logger.info("[不出] 开始执行 device_id=%s match_id=%s", device_id, match_id)

        # ---- Step 1: 尝试使用记忆坐标直接点击 ----
        use_memorized = False
        memo_x, memo_y = None, None
        btn_text = None
        if device_id:
            try:
                from rpa_service_app.card_game.card_counter_module import CardDeckManager
                deck = CardDeckManager.get_or_create(device_id)
                saved_coords = deck.get_pass_button_coords()
                if saved_coords:
                    memo_x = saved_coords.get("x")
                    memo_y = saved_coords.get("y")
                    if memo_x and memo_y:
                        use_memorized = True
                        btn_text = "不出"
                        logger.info("[不出] 使用记忆坐标: (%d, %d)", memo_x, memo_y)
            except Exception as e:
                logger.debug("[不出] 获取记忆坐标异常（忽略）: %s", e)

        if use_memorized:
            # 记忆坐标模式：直接点击，前后截图
            take_before_screenshot("click_不出", device_id=device_id, match_id=match_id)
            try:
                from auto_engine_client.api.appium.automator import click
            except ImportError:
                logger.error("[不出] auto_engine_client.api.appium.automator 未安装")
                _screenshot_url = _take_error_screenshot("pass_turn", device_id=device_id, match_id=match_id)
                return _error_response(8198, "Appium driver 未安装，无法执行坐标点击",
                                       {"step": "memorized_click", "error_screenshot": _screenshot_url})

            click(memo_x, memo_y)
            logger.info("[不出] 记忆坐标点击完成 at (%d, %d)", memo_x, memo_y)
            take_after_screenshot("click_不出", device_id=device_id, match_id=match_id)
        else:
            # ---- Step 2: OCR 模式扫描并点击 ----
            matched, _ = _ocr_scan_find_texts(["不出", "不叫", "不抢"])

            found = False
            for candidate in ["不出", "不叫", "不抢"]:
                results = matched.get(candidate, [])
                if results:
                    if _ocr_find_and_click(candidate, device_id=device_id, match_id=match_id):
                        btn_text = candidate
                        found = True
                        break

            if not found:
                _screenshot_url = _take_error_screenshot("pass_turn", device_id=device_id, match_id=match_id)
                return _error_response(8101, "未找到 '不出'/'不叫'/'不抢' 按钮",
                                       {"step": "find_pass_button", "error_screenshot": _screenshot_url})

        # ---- Step 3: 点击后截图验证（与出牌一致的感知截图） ----
        time.sleep(0.03)
        screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)

        # 获取实际使用的坐标
        click_x, click_y = memo_x, memo_y
        if not use_memorized and device_id:
            try:
                from rpa_service_app.card_game.card_counter_module import CardDeckManager
                deck = CardDeckManager.get_or_create(device_id)
                saved = deck.get_pass_button_coords()
                if saved:
                    click_x = saved.get("x")
                    click_y = saved.get("y")
            except Exception:
                pass

        logger.info("[不出] 点击 '%s' 成功", btn_text or "不出")
        return _success_response({
            "action": ACTION_PASS,
            "screenshot_url": screenshot_url,
            "button_text": btn_text or "不出",
            "coords": {"x": click_x, "y": click_y} if click_x and click_y else None,
        }, "不出成功")

    except Exception as e:
        logger.error("[不出] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("pass_turn", device_id=device_id, match_id=match_id)
        return _error_response(8199, "执行异常: %s" % str(e),
                               {"error_screenshot": _screenshot_url})


# ============================================================
# 核心业务函数: 出牌
# ============================================================
# 方案P3：批量点击配置（从 rpa_service_config.json 读取，便于实测调整）
#   play_cards_batch_threshold: 牌数超过该值走 W3C Actions 批量点击，<=该值走串行 click
#   play_cards_batch_pause_ms:  批量点击每次 down/up 后停留毫秒（给牌面选中动画）
#                               0=不停留；漏选时逐步调大（10ms 起）找最小可用值
_PLAY_CARDS_BATCH_THRESHOLD_DEFAULT = 2
_PLAY_CARDS_BATCH_PAUSE_MS_DEFAULT = 0


def _load_play_cards_batch_config() -> tuple:
    """读取出牌批量点击配置，返回 (threshold, pause_ms)"""
    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return _PLAY_CARDS_BATCH_THRESHOLD_DEFAULT, _PLAY_CARDS_BATCH_PAUSE_MS_DEFAULT
    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        threshold = int(data.get("play_cards_batch_threshold", _PLAY_CARDS_BATCH_THRESHOLD_DEFAULT))
        pause_ms = int(data.get("play_cards_batch_pause_ms", _PLAY_CARDS_BATCH_PAUSE_MS_DEFAULT))
        return threshold, pause_ms
    except Exception:
        return _PLAY_CARDS_BATCH_THRESHOLD_DEFAULT, _PLAY_CARDS_BATCH_PAUSE_MS_DEFAULT


def _play_cards(cards_str: str, device_id: str = "", match_id: str = "") -> str:
    """出牌 — 点击牌面 → 点击出牌按钮 → 验证出牌结果

    执行流程:
      1. 解析牌面列表 → 调用 get_my_hand_coords 获取坐标映射
      2. 逐张点击要出的牌（Appium 坐标点击）
      3. OCR 检测并点击 "出牌" 按钮
      4. 等待 1 秒 → OCR 再次检测 "出牌" 按钮
      5. 如果还有 "出牌" → 出牌失败，截图反馈
      6. 如果没有 → 截图+识别接口验证：
         a. 截图并发送给识别接口
         b. 识别返回 objects → 用 DoudizhuCardClassifier 分类
         c. 提取 "自己打出的牌" 区域的牌面列表
         d. 与意图出的牌对比
         e. 一致 → 记录记牌器，反馈成功
         f. 不一致 → 反馈出牌失败

    Args:
        cards_str: 逗号分隔的牌面，如 '3,3,4'（X=10, L=小王, B=大王）
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        JSON 字符串
    """
    _set_device_id(device_id)
    try:
        logger.info("[出牌] 开始执行 cards=%s device_id=%s match_id=%s",
                    cards_str, device_id, match_id)

        if not cards_str:
            return _error_response(8201, "出牌动作缺少 cards 参数")

        # ---- Step 1: 获取牌面坐标映射 ----
        # 优先使用识别接口存储的坐标（真实坐标），定位器推算作为兜底
        from rpa_service_app.card_game.card_counter_module import (
            get_my_hand_coords, _parse_card_list, CardDeckManager,
        )

        target_cards = _parse_card_list(cards_str)
        logger.info("[出牌] 解析目标牌面: %s", target_cards)

        card_coords = []
        use_recognized = False

        # 优先：从识别接口存储的手牌坐标中获取
        try:
            deck = CardDeckManager.get_or_create(device_id)
            recognized = deck.get_recognized_hand_cards()
            if recognized:
                # 按牌面匹配，支持重复牌面（每次匹配后移除已使用的）
                remaining = list(recognized)
                for card_label in target_cards:
                    for i, rc in enumerate(remaining):
                        if rc.get("label") == card_label:
                            card_coords.append({
                                "card": card_label,
                                "x": rc.get("x", 0),
                                "y": rc.get("y", 0),
                            })
                            remaining.pop(i)
                            break
                if len(card_coords) == len(target_cards):
                    use_recognized = True
                    logger.info("[出牌] 使用识别坐标，共 %d 张", len(card_coords))
                else:
                    logger.info("[出牌] 识别坐标不完整（需 %d 张，匹配 %d 张），回退到定位器推算",
                                len(target_cards), len(card_coords))
                    card_coords = []
        except Exception as e:
            logger.warning("[出牌] 获取识别坐标异常（回退到定位器推算）: %s", e)

        # 兜底：使用定位器推算坐标
        if not use_recognized:
            coords_result = get_my_hand_coords(device_id, cards_str)
            coords_data = json.loads(coords_result)

            if coords_data.get("code") != 0:
                logger.error("[出牌] 获取手牌坐标失败: %s", coords_data.get("message"))
                return coords_result  # 直接返回错误

            card_coords = coords_data.get("data", {}).get("cards", [])
            if not card_coords:
                return _error_response(8202, "手牌坐标为空，请先设置手牌或定位器参数")
            logger.info("[出牌] 使用定位器推算坐标，共 %d 张", len(card_coords))

        # ---- Step 2: 点击要出的牌（多张走批量，少量走串行）----
        logger.info("[出牌] Step 2: 点击牌面（共 %d 张）", len(card_coords))
        try:
            from auto_engine_client.api.appium.automator import click, click_batch
        except ImportError:
            logger.error("[出牌] auto_engine_client.api.appium.automator 未安装")
            return _error_response(8203, "Appium driver 未安装，无法执行坐标点击")

        clicked_count = 0
        batch_threshold, batch_pause_ms = _load_play_cards_batch_config()
        coords_list = [(int(c.get("x", 0)), int(c.get("y", 0))) for c in card_coords]

        # 方案P3：超过阈值的牌走 W3C Actions 批量点击（一次 HTTP），失败回退逐张
        if len(coords_list) > batch_threshold:
            logger.info("[出牌] 批量点击 %d 张 (threshold=%d, pause=%dms)",
                        len(coords_list), batch_threshold, batch_pause_ms)
            try:
                if click_batch(coords_list, pause_ms=batch_pause_ms):
                    clicked_count = len(coords_list)
                else:
                    logger.warning("[出牌] 批量点击返回失败，回退逐张点击")
            except Exception as e:
                logger.warning("[出牌] 批量点击异常: %s，回退逐张点击", e)

        # 串行点击兜底：少量牌（<=阈值）或批量点击失败
        if clicked_count == 0:
            for card_info in card_coords:
                cx = card_info.get("x", 0)
                cy = card_info.get("y", 0)
                card_name = card_info.get("card", "")
                logger.info("[出牌] 点击牌 '%s' at (%s, %s)", card_name, cx, cy)
                if click(int(cx), int(cy)):
                    clicked_count += 1

        logger.info("[出牌] 点击完成，成功 %d 张", clicked_count)

        # ---- Step 3: OCR 检测并点击 "出牌" 按钮 ----
        logger.info("[出牌] Step 3: OCR 点击 '出牌' 按钮")
        if not _ocr_find_and_click("出牌", device_id=device_id, match_id=match_id):
            _screenshot_url = _take_error_screenshot("click_play_button", device_id=device_id, match_id=match_id)
            return _error_response(8204, "未找到 '出牌' 按钮",
                                   {"step": "click_play_button", "error_screenshot": _screenshot_url})

        # ---- Step 4: 截图 + 识别接口验证出牌结果 ----
        time.sleep(0.03)
        logger.info("[出牌] Step 4: 截图 + 识别接口验证出牌结果")
        screenshot_url = _take_and_upload_perception_screenshot(device_id=device_id, match_id=match_id)

        # 调用识别接口
        recognition_result = call_card_recognition_api(screenshot_url, device_id=device_id)
        if not recognition_result.get("ok"):
            error_msg = recognition_result.get("error", "unknown")
            logger.error("[出牌] 识别接口异常: %s", error_msg)
            return _error_response(8205, "识别接口异常: %s" % error_msg,
                                   {"step": "verify_play", "cards": cards_str,
                                    "screenshot_url": screenshot_url})

        # 按区域分类
        objects = recognition_result.get("objects", [])
        try:
            from rpa_service_app.card_game.card_counter_module import (
                CardDeckManager, DoudizhuCardClassifier, get_classifier_config_for_device,
            )
            deck = CardDeckManager.get_or_create(device_id)
            if not deck.classifier:
                config = get_classifier_config_for_device(device_id)
                if config:
                    deck.classifier = DoudizhuCardClassifier(
                        screen_width=config.get("screen_width", 2080),
                        screen_height=config.get("screen_height", 960),
                        bottom_cards_y_end=config.get("bottom_cards_y_end"),
                        player_play_y_end=config.get("player_play_y_end"),
                        self_play_y_end=config.get("self_play_y_end"),
                        center_x=config.get("center_x"),
                    )
                else:
                    deck.classifier = DoudizhuCardClassifier(screen_width=2080, screen_height=960)
            classified = deck.classifier.classify_cards_by_region(objects)
        except Exception as e:
            logger.error("[出牌] 分类器异常: %s", e, exc_info=True)
            return _error_response(8206, "牌面分类异常: %s" % str(e),
                                   {"step": "classify_cards", "cards": cards_str,
                                    "screenshot_url": screenshot_url})

        self_played_cards = classified.get("自己打出的牌", [])
        actual_labels = [card.get("label", "") for card in self_played_cards]

        # 出牌区域牌为 0 → 出牌失败（牌未打出，可能牌型不合理或点击失败）
        if len(actual_labels) == 0:
            logger.error("[出牌] 验证失败（出牌区域为空，牌未打出）: cards=%s", cards_str)
            return _error_response(8207, "出牌失败：出牌区域为空，牌未打出",
                                   {"step": "verify_play", "cards": cards_str,
                                    "screenshot_url": screenshot_url})

        # 出牌区域有牌 → 对比是否与意图一致
        from rpa_service_app.card_game.card_counter_module import _parse_card_list
        intent_cards = _parse_card_list(cards_str)
        actual_sorted = sorted(actual_labels)
        intent_sorted = sorted(intent_cards)

        if actual_sorted == intent_sorted:
            logger.info("[出牌] 验证通过（出牌区域牌与意图一致）: cards=%s actual=%s", cards_str, actual_labels)
            from rpa_service_app.card_game.card_counter_module import calc_remaining_cards
            calc_remaining_cards(device_id, cards_str)
            return _success_response({
                "action": ACTION_PLAY,
                "cards": cards_str,
                "screenshot_url": screenshot_url,
                "verify": {"match": True, "actual_cards": actual_labels, "intent_cards": intent_cards},
            }, "出牌成功")
        else:
            logger.error("[出牌] 验证失败: intent=%s actual=%s", intent_sorted, actual_sorted)
            return _error_response(8207, "出牌验证失败: 意图=%s 实际=%s" % (intent_sorted, actual_sorted),
                                   {"step": "verify_play_result",
                                    "cards": cards_str,
                                    "screenshot_url": screenshot_url,
                                    "actual_cards": actual_labels})

    except Exception as e:
        logger.error("[出牌] 执行异常: %s", e, exc_info=True)
        _screenshot_url = _take_error_screenshot("play_cards", device_id=device_id, match_id=match_id)
        return _error_response(8299, "执行异常: %s" % str(e),
                               {"error_screenshot": _screenshot_url})


# ============================================================
# 辅助函数: 验证出牌结果
# ============================================================
def _verify_play_result(cards_str: str, screenshot_url: str,
                        device_id: str = "", match_id: str = "") -> dict:
    """验证出牌结果 — 通过识别接口 + 区域分类对比

    流程:
      1. 调用识别接口获取 objects
      2. 用 DoudizhuCardClassifier 将 objects 按区域分类
      3. 提取 "自己打出的牌" 区域的牌面列表
      4. 与意图出的牌对比
      5. 返回验证结果 dict

    Args:
        cards_str: 意图出的牌面（逗号分隔）
        screenshot_url: 截图 URL
        device_id: 设备 ID
        match_id: 对局 ID（可选）

    Returns:
        dict: {"match": True/False, "intent_cards": [...], "actual_cards": [...],
               "reason": "...", "screenshot_url": "...", "recognition_error": None/str}
    """
    from rpa_service_app.card_game.card_counter_module import (
        _parse_card_list, CardDeckManager, DoudizhuCardClassifier,
    )

    # 解析意图牌面
    intent_cards = _parse_card_list(cards_str)
    intent_sorted = sorted(intent_cards)

    result = {
        "match": False,
        "intent_cards": intent_cards,
        "actual_cards": [],
        "reason": "",
        "screenshot_url": screenshot_url or "",
        "recognition_error": None,
    }

    # 调用识别接口
    recognition_result = call_card_recognition_api(screenshot_url, device_id=device_id)

    if not recognition_result.get("ok"):
        error_msg = recognition_result.get("error", "unknown")
        logger.error("[出牌验证] 识别接口异常: %s", error_msg)
        result["recognition_error"] = error_msg
        result["reason"] = "识别接口异常: %s" % error_msg
        return result

    objects = recognition_result.get("objects", [])

    # 获取分类器（优先从 deck 获取，未配置则按 device_id 自动创建）
    deck = CardDeckManager.get_or_create(device_id)
    if not deck.classifier:
        # 分类器未配置，根据 device_id 自动创建
        try:
            from rpa_service_app.card_game.card_counter_module import (
                get_classifier_config_for_device,
            )
            config = get_classifier_config_for_device(device_id)
            if config:
                deck.classifier = DoudizhuCardClassifier(
                    screen_width=config.get("screen_width", 2080),
                    screen_height=config.get("screen_height", 960),
                    bottom_cards_y_end=config.get("bottom_cards_y_end"),
                    player_play_y_end=config.get("player_play_y_end"),
                    self_play_y_end=config.get("self_play_y_end"),
                    center_x=config.get("center_x"),
                )
                logger.info("[出牌验证] 分类器未配置，已根据 device_id=%s 自动创建", device_id)
            else:
                # 无设备配置，返回错误
                logger.error("[出牌验证] 分类器未配置且无设备默认配置")
                result["reason"] = "分类器未配置，请先调用 set_card_classifier_params"
                return result
        except Exception as e:
            logger.error("[出牌验证] 自动创建分类器异常: %s", e)
            result["reason"] = "分类器未配置，自动创建失败: %s" % str(e)
            return result

    # 按 5 区域分类
    classified = deck.classifier.classify_cards_by_region(objects)
    self_played_cards = classified.get("自己打出的牌", [])

    # 提取牌面
    actual_labels = [card.get("label", "") for card in self_played_cards]
    actual_sorted = sorted(actual_labels)

    result["actual_cards"] = actual_labels
    result["classified_regions"] = {k: len(v) for k, v in classified.items()}

    if actual_sorted == intent_sorted:
        result["match"] = True
        result["reason"] = "出牌验证通过: 识别结果与意图一致"
    else:
        result["match"] = False
        result["reason"] = "出牌验证失败: intent=%s actual=%s" % (intent_sorted, actual_sorted)

    return result


# ============================================================
# 核心业务函数: 触发远端注册接口
# ============================================================
def register_device(data: str = "") -> str:
    """触发远端注册接口 — 引擎启动后、云端链接初始化时调用

    从 rpa_service_config.json 读取注册配置，向客户端的注册接口 POST 设备信息。
    支持重试（register_max_retries / register_retry_interval）。

    配置项（rpa_service_config.json）:
      register_client_host    — 客户端服务 IP（默认 127.0.0.1）
      register_client_port    — 客户端服务端口（默认 8000）
      register_api_path       — 注册接口路径（默认 /api/v1/devices/register）
      register_max_retries    — 最大重试次数（默认 5）
      register_retry_interval — 重试间隔秒数（默认 2）

    环境变量可覆盖:
      RPA_REGISTER_CLIENT_HOST / RPA_REGISTER_CLIENT_PORT / RPA_REGISTER_API_PATH

    Args:
        data: JSON 字符串，可选字段:
            - device_id: 设备 ID（优先取 data 中的值，缺失则从配置文件读取）
            - ws_port: WebSocket 端口（优先取 data 中的值，缺失则从配置文件读取）
            - target_id: engine_core 的 targetId（可选）
            - role: 角色 mobile/pc（默认 mobile）

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"register_url": "...", "status": 200}}
                    或 {"code": 非0, "message": "错误说明", "data": null}

    远程调用示例:
      invoke_native_method(
          className='rpa_service_app.game_hall.game_entry_module',
          methodName='register_device',
          parameterTypes=['str'],
          params=['{"device_id": "10AD952G9H000G2", "ws_port": 8766}']
      )
    """
    # 解析参数
    device_id = ""
    ws_port = 0
    target_id = ""
    role = "mobile"
    if data and isinstance(data, str):
        data_stripped = data.strip()
        if data_stripped.startswith("{"):
            try:
                parsed = json.loads(data_stripped)
                device_id = parsed.get("device_id", "")
                ws_port = int(parsed.get("ws_port", 0))
                target_id = parsed.get("target_id", "")
                role = parsed.get("role", "mobile")
            except (json.JSONDecodeError, TypeError, ValueError):
                device_id = data_stripped
        else:
            device_id = data_stripped

    _set_device_id(device_id)
    try:
        import requests
    except ImportError:
        logger.error("[远程注册] requests 未安装，无法调用注册接口: pip install requests")
        return _error_response(7001, "requests 库未安装，无法调用注册接口")

    # 从配置文件加载注册配置
    reg_cfg = _load_register_config()
    client_host = str(reg_cfg.get("register_client_host", "127.0.0.1"))
    client_port = int(reg_cfg.get("register_client_port", 8000))
    api_path = str(reg_cfg.get("register_api_path", "/api/v1/devices/register"))
    max_retries = int(reg_cfg.get("register_max_retries", 5))
    retry_interval = int(reg_cfg.get("register_retry_interval", 2))

    # 环境变量覆盖
    env_host = os.environ.get("RPA_REGISTER_CLIENT_HOST", "").strip()
    if env_host:
        client_host = env_host
    env_port = os.environ.get("RPA_REGISTER_CLIENT_PORT", "").strip()
    if env_port:
        try:
            client_port = int(env_port)
        except ValueError:
            pass
    env_path = os.environ.get("RPA_REGISTER_API_PATH", "").strip()
    if env_path:
        api_path = env_path

    # device_id / ws_port 优先取参数，缺失则从配置文件读取
    if not device_id:
        device_id = str(reg_cfg.get("device_id", ""))
    if not ws_port:
        try:
            ws_port = int(reg_cfg.get("ws_port", 8766))
        except (ValueError, TypeError):
            ws_port = 8766

    register_url = "http://{}:{}{}".format(client_host, client_port, api_path)

    # 获取本机局域网 IP
    import socket as _socket
    local_ip = "127.0.0.1"
    try:
        s = _socket.socket(_socket.AF_INET, _socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = "127.0.0.1"
    finally:
        try:
            s.close()
        except Exception:
            pass

    payload = {
        "device_id": device_id,
        "ip": local_ip,
        "port": ws_port,
        "ws_url": "ws://{}:{}".format(local_ip, ws_port),
        "target_id": target_id,
        "device_name": "{}-{}".format(role, device_id),
        "extra": {
            "role": role,
            "platform": "android" if role == "mobile" else "pc",
        },
    }

    logger.info("[远程注册] 向 %s 注册设备信息: device_id=%s ip=%s port=%d target_id=%s",
                register_url, device_id, local_ip, ws_port, target_id)

    # 带重试的注册请求
    for attempt in range(max_retries):
        try:
            resp = requests.post(register_url, json=payload, timeout=10)
            logger.info("[远程注册] 注册响应: status=%d body=%s", resp.status_code, resp.text[:500])
            if resp.status_code == 200:
                resp_data = resp.json()
                logger.info("[远程注册] 注册成功: %s, ws_connected=%s",
                            resp_data.get("message"), resp_data.get("ws_connected"))
                return _success_response({
                    "register_url": register_url,
                    "status": resp.status_code,
                    "response": resp_data,
                })
            else:
                logger.warning("[远程注册] 注册返回非 200: status=%d body=%s",
                               resp.status_code, resp.text[:200])
                if attempt < max_retries - 1:
                    time.sleep(retry_interval)
                    continue
                return _error_response(7002,
                                       "注册失败: HTTP %d" % resp.status_code,
                                       {"register_url": register_url, "status": resp.status_code,
                                        "body": resp.text[:300]})
        except requests.exceptions.ConnectionError:
            if attempt < max_retries - 1:
                logger.info("[远程注册] 客户端服务尚未就绪，%ds后重试 (attempt=%d/%d)",
                            retry_interval, attempt + 1, max_retries)
                time.sleep(retry_interval)
            else:
                logger.warning("[远程注册] 客户端服务连接失败，已重试 %d 次", max_retries)
                return _error_response(7003,
                                       "客户端服务连接失败，已重试 %d 次" % max_retries,
                                       {"register_url": register_url})
        except Exception as e:
            logger.error("[远程注册] 注册异常: %s", e)
            return _error_response(7099, "注册异常: %s" % str(e))

    return _error_response(7004, "注册失败，已耗尽重试次数")


# ============================================================
# 核心业务函数: 触发远端注销接口
# ============================================================
def unregister_device(data: str = "") -> str:
    """触发远端注销接口 — 引擎退出或设备离线时调用

    从 rpa_service_config.json 读取注销配置，向客户端的注销接口 DELETE 设备信息。
    RESTful 风格: DELETE {unregister_api_path}/{device_id}

    配置项（rpa_service_config.json）:
      register_client_host    — 客户端服务 IP（默认 127.0.0.1）
      register_client_port    — 客户端服务端口（默认 8000）
      unregister_api_path     — 注销接口基路径（默认 /api/v1/devices）

    环境变量可覆盖:
      RPA_REGISTER_CLIENT_HOST / RPA_REGISTER_CLIENT_PORT / RPA_UNREGISTER_API_PATH

    Args:
        data: JSON 字符串或纯字符串:
            - JSON: '{"device_id": "10AD952G9H000G2"}'
            - 纯字符串: "10AD952G9H000G2"（直接作为 device_id）
            - 空字符串: 从配置文件读取 device_id

    Returns:
        JSON 字符串: {"code": 0, "message": "ok", "data": {"unregister_url": "...", "status": 200}}
                    或 {"code": 非0, "message": "错误说明", "data": null}

    远程调用示例:
      invoke_native_method(
          className='rpa_service_app.game_hall.game_entry_module',
          methodName='unregister_device',
          parameterTypes=['str'],
          params=['{"device_id": "10AD952G9H000G2"}']
      )
    """
    # 解析参数
    device_id = ""
    if data and isinstance(data, str):
        data_stripped = data.strip()
        if data_stripped.startswith("{"):
            try:
                parsed = json.loads(data_stripped)
                device_id = parsed.get("device_id", "")
            except (json.JSONDecodeError, TypeError):
                device_id = data_stripped
        else:
            device_id = data_stripped

    # device_id 优先取参数，缺失则从配置文件读取
    if not device_id:
        reg_cfg = _load_register_config()
        device_id = str(reg_cfg.get("device_id", ""))

    if not device_id:
        return _error_response(7101, "device_id 为空，无法注销")

    _set_device_id(device_id)
    try:
        import requests
    except ImportError:
        logger.error("[远程注销] requests 未安装，无法调用注销接口: pip install requests")
        return _error_response(7102, "requests 库未安装，无法调用注销接口")

    # 从配置文件加载注销配置
    reg_cfg = _load_register_config()
    client_host = str(reg_cfg.get("register_client_host", "127.0.0.1"))
    client_port = int(reg_cfg.get("register_client_port", 8000))
    api_path = str(reg_cfg.get("unregister_api_path", "/api/v1/devices")).strip().rstrip("/")

    # 环境变量覆盖
    env_host = os.environ.get("RPA_REGISTER_CLIENT_HOST", "").strip()
    if env_host:
        client_host = env_host
    env_port = os.environ.get("RPA_REGISTER_CLIENT_PORT", "").strip()
    if env_port:
        try:
            client_port = int(env_port)
        except ValueError:
            pass
    env_unreg_path = os.environ.get("RPA_UNREGISTER_API_PATH", "").strip()
    if env_unreg_path:
        api_path = env_unreg_path.strip().rstrip("/")

    # 兼容旧配置：末尾若带 /unregister，剥掉后按 RESTful 拼路径
    if api_path.endswith("/unregister"):
        api_path = api_path[: -len("/unregister")]
    if not api_path:
        api_path = "/api/v1/devices"

    # URL 安全拼接基路径与 device_id
    unregister_url = "http://{}:{}{}/{}".format(client_host, client_port, api_path, device_id)

    logger.info("[远程注销] DELETE %s", unregister_url)

    try:
        resp = requests.delete(unregister_url, timeout=5)
        if 200 <= resp.status_code < 300:
            logger.info("[远程注销] 成功: status=%d body=%s", resp.status_code, resp.text[:300])
            return _success_response({
                "unregister_url": unregister_url,
                "status": resp.status_code,
            })
        else:
            # 404 表示云端本就没该设备记录（可能已注销），按成功处理
            if resp.status_code == 404:
                logger.info("[远程注销] 404 设备不存在（可能已注销），视为成功: %s", unregister_url)
                return _success_response({
                    "unregister_url": unregister_url,
                    "status": resp.status_code,
                    "note": "device not found, treated as success",
                })
            logger.warning("[远程注销] 业务失败: status=%d body=%s", resp.status_code, resp.text[:300])
            return _error_response(7103,
                                   "注销失败: HTTP %d" % resp.status_code,
                                   {"unregister_url": unregister_url, "status": resp.status_code,
                                    "body": resp.text[:300]})
    except requests.exceptions.ConnectionError:
        logger.warning("[远程注销] 连接失败，云端服务可能不可达: %s", unregister_url)
        return _error_response(7104,
                               "云端服务连接失败",
                               {"unregister_url": unregister_url})
    except Exception as e:
        logger.error("[远程注销] 注销异常: %s", e)
        return _error_response(7199, "注销异常: %s" % str(e))


# ============================================================
# 辅助函数: 加载注册配置（从 rpa_service_config.json）
# ============================================================
def _load_register_config() -> dict:
    """从 rpa_service_config.json 加载注册相关配置，缺失字段用默认值兜底

    Returns:
        配置字典
    """
    defaults = {
        "device_id": "",
        "register_client_host": "127.0.0.1",
        "register_client_port": 8000,
        "register_api_path": "/api/v1/devices/register",
        "unregister_api_path": "/api/v1/devices",
        "register_max_retries": 5,
        "register_retry_interval": 2,
        "ws_port": 8766,
    }

    if not os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        return defaults

    try:
        with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k, v in data.items():
                if v is not None and k in defaults:
                    defaults[k] = v
    except Exception as e:
        logger.error("[配置] 读取注册配置失败: %s", e)

    return defaults


__all__ = [
    "enter_game_hall",
    "enable_hosting",
    "bid_landlord",
    "start_next_round",
    "ready_game",
    "into_room",
    "detect_game_perception",
    "detect_hosted_perception",
    "call_card_recognition_api",
    "execute_scene_action",
    "cancel_event_wait",
    "register_device",
    "unregister_device",
    "ACTION_PLAY",
    "ACTION_PASS",
    "EVENT_GAME_TURN_START",
    "EVENT_GAME_RECOGNITION_ERROR",
    "EVENT_GAME_OVER",
    "EVENT_GAME_HOSTED",
    "_start_app_with_screenshot",
    "_close_app_with_screenshot",
    "_ocr_find_and_click",
    "_ocr_find_only",
    "_click_all_results",
]