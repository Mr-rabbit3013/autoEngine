# -*- coding:utf-8 -*-
# Time:6/4/26
# Author:秋田
# FileName:doudizhu_screenshot_client.py
# SoftWare:PyCharm
"""
斗地主截图客户端测试：

连接 Appium Server 后，循环截图采集手机画面。
每两分钟为一个对局轮次（round），轮次内每隔 3 秒截一张图；
一轮结束后暂停，等待用户按 Enter 继续下一轮。

图片命名规则：doudizhu_{round}_{shot}.jpg
  - round：对局数，从 1 开始，每完成一个两分钟循环加 1
  - shot：两分钟内的第几次截图（从 1 开始）

使用方式：
  1. 确保已启动 Appium Server（默认 http://127.0.0.1:4723/wd/hub）
  2. 设置环境变量或修改下方配置：设备 UDID、Appium 地址、desired_caps
  3. 运行：python tests/src/doudizhu_screenshot_client.py
"""
import base64
import os
import sys, json
import time
import random
import threading

from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
from engine_api.selector.by import By
from engine_api.automator.uiautomation import *
from engine_core import finish_script, cloud_rpa_context, get_bounds_to_rects
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager

from engine_core.logger import logger

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")

if _sdk_dir not in sys.path:
    sys.path.insert(0, _sdk_dir)

# ── 配置区 ──────────────────────────────────────────────────
# Appium Server 地址（可通过环境变量 AUTOENGINE_APPIUM_SERVER_URL 覆盖）
APPIUM_SERVER_URL = os.environ.get("AUTOENGINE_APPIUM_SERVER_URL", "http://127.0.0.1:4723/wd/hub")

# 设备 UDID（可通过环境变量覆盖）
DEVICE_UDID = os.environ.get("DOUDIZHU_DEVICE_UDID", "")

# Desired Capabilities（可通过环境变量 AUTOENGINE_APPIUM_CAPS_JSON 覆盖）
DEFAULT_CAPS = {
    "platformName": "Android",
    "automationName": "UiAutomator2",
    "udid": DEVICE_UDID,
    "noReset": True,
    "newCommandTimeout": 600,  # 长时间截图需要较长的超时
}

# 截图保存目录（默认当前目录下的 doudizhu_screenshots）
SCREENSHOT_DIR = os.environ.get(
    "DOUDIZHU_SCREENSHOT_DIR",
    os.path.join(_script_dir, "doudizhu_screenshots"),
)

# 每轮截图时长（秒）
ROUND_DURATION = 120  # 两分钟

# 截图间隔（秒）
SHOT_INTERVAL = 3  # 每三秒截一次

# 图片前缀
IMAGE_PREFIX = "doudizhu"

# ── 固定点击坐标（按钮中心点） ──────────────────────────────────
# 形态1（有"不出"）：提示 (1184,559,1334,621) → 中心 (1259,590)
# 形态2（无"不出"）：提示 (794,559,944,622)  → 中心 (869,590)
BTN_HINT_X_WITH_PASS, BTN_HINT_Y = 1259, 590    # 形态1: 有"不出"时提示坐标
BTN_HINT_X_NO_PASS, _ = 869, 590                 # 形态2: 无"不出"时提示坐标
# "出牌"按钮中心（两种形态不变）: rect (1547,564,1693,629) → 中心 (1620,596)
BTN_PLAY_X, BTN_PLAY_Y = 1620, 596

# ── 远程 OCR 配置 ──────────────────────────────────────────────
# 远程 GPU OCR 接口（POST，请求 {"uuid": str, "img": "<图片URL>"}）
REMOTE_OCR_URL = os.environ.get("REMOTE_OCR_URL", "http://192.168.102.144:9001/ocr/rapidocr")
# 截图文件服务器 URL 前缀（截图本地路径 → HTTP URL 映射）
SCREENSHOT_FILE_SERVER_URL = os.environ.get(
    "SCREENSHOT_FILE_SERVER_URL", "http://192.168.58.27:8000")
# ── 配置区结束 ──────────────────────────────────────────────


def _init_appium_driver():
    """使用引擎 Appium API 初始化 driver（遵循 auto_engine_client.api.appium.automator 规范）"""
    from auto_engine_client.api.appium import automator as appium_api

    caps_json = os.environ.get("AUTOENGINE_APPIUM_CAPS_JSON", "")
    if caps_json:
        # 环境变量优先：直接走 init_webdriver（内部会读取 AUTOENGINE_APPIUM_CAPS_JSON）
        print("📋 使用环境变量 AUTOENGINE_APPIUM_CAPS_JSON 初始化 Appium driver")
        ok = appium_api.init_webdriver()
    else:
        # 使用本文件配置的 DEFAULT_CAPS
        caps = DEFAULT_CAPS.copy()
        if not caps.get("udid"):
            caps["udid"] = DEVICE_UDID
        if not caps.get("udid"):
            print("⚠️  未指定设备 UDID，请设置环境变量 DOUDIZHU_DEVICE_UDID 或修改脚本中的 DEVICE_UDID")
            print("   可通过 adb devices 查看已连接设备序列号")
            return False
        print("📋 使用脚本配置初始化 Appium driver")
        print("   server_url = {}".format(APPIUM_SERVER_URL))
        print("   udid = {}".format(caps["udid"]))
        ok = appium_api.init_appium(APPIUM_SERVER_URL, caps)

    if not ok:
        print("❌ Appium driver 初始化失败")
        return False

    print("✅ Appium driver 初始化成功")
    return True


def _cleanup_appium_driver():
    """释放 Appium driver 资源"""
    from auto_engine_client.api.appium import automator as appium_api
    try:
        appium_api.stop_webdriver()
        print("✅ Appium driver 已释放")
    except Exception as e:
        print("⚠️  释放 Appium driver 时出错: {}".format(e))


def _take_screenshot(save_path: str) -> bool:
    """
    使用引擎 Appium API 截图并保存到指定路径。

    返回：截图是否成功
    """
    try:
        snapshot(save_path)  # 保存屏幕截图到指定文件
        if os.path.isfile(save_path):
            return True
        print("  ❌ snapshot 返回但文件不存在")
        return False
    except Exception as e:
        print("  ❌ 截图失败: {}".format(e))
        return False


def _take_screenshot_via_driver(save_path: str) -> bool:
    """
    备用截图方式：通过 engine_appium 单例直接调用 snapshot 保存到指定文件。
    当主截图方式失败时使用。
    """
    from auto_engine_client.api.appium.automator import engine_appium
    if engine_appium.driver is None:
        print("  ❌ driver 为空，无法截图")
        return False
    try:
        engine_appium.snapshot(save_path)  # 保存屏幕截图到指定文件
        if os.path.isfile(save_path):
            return True
        print("  ❌ snapshot 返回但文件不存在")
        return False
    except Exception as e:
        print("  ❌ 截图失败: {}".format(e))
        return False


def add_silver(linkid,credent):
    headers = {"Content-Type": "application/json"}
    url = "http://silversvcb.uc108.org:1505/api/Silver/DoDeposit"
    data = {
        "OpType": 2,  # 1是保险箱，2是游戏，3是后备箱
        "OperationID": 590301,  # 发放：590301。
        # "OperationID": 1590701  #扣除
        "UserID": 1174945,
        "GameID": 53,  # 设置游戏内的银子需要填写gameid。川麻:283;苏麻：40
        "IP": "192.168.1.1",
        "Description": "string",
        "Deposit": 0,
        "ExDeposit": 0,
        "ClientType": 0,
        "PayPwd": "",
        "ExtInfo": "",
        "LinkId": "string",
        "PlatformID": 59,  # 159是扣除，59是增加
        "SignDate": "20200319",
        "Credential": credent
        # "Credential": "22140475D1375A014618D3666E84AA64"  #扣除银子
    }



def start_():
    """点击"快速开始"或"准备"进入对局，使用远程 OCR + 中心点点击，带重试"""
    for attempt in range(5):
        if _ocr_find_and_click("快速开始"):
            return True
        if _ocr_find_and_click("准备"):
            return True
        print("  ⚠️ 未找到 '快速开始'/'准备'，2秒后重试 ({}/5)".format(attempt + 1, 5))
        time.sleep(2)

    print("  ❌ 5次重试后仍未找到 '快速开始'/'准备'")
    return False


def _local_path_to_url(local_path: str) -> str:
    """将截图本地路径转换为文件服务器 HTTP URL

    例: C:\\...\\doudizhu_screenshots\\doudizhu_1_3.jpg
        → http://192.168.58.27:8000/doudizhu_screenshots/doudizhu_1_3.jpg
    """
    if not local_path or not SCREENSHOT_FILE_SERVER_URL:
        return ""
    # 统一用 / 分隔
    normalized = local_path.replace("\\", "/")
    # 截取截图目录之后的相对路径
    base = SCREENSHOT_DIR.replace("\\", "/").rstrip("/")
    if normalized.startswith(base + "/"):
        relative = normalized[len(base) + 1:]
        return SCREENSHOT_FILE_SERVER_URL.rstrip("/") + "/" + relative
    # 兜底：直接拼接文件名
    filename = os.path.basename(local_path)
    return SCREENSHOT_FILE_SERVER_URL.rstrip("/") + "/" + filename


def _call_remote_ocr(img_url: str, timeout: float = 30.0) -> list:
    """调用远程 GPU OCR 接口，返回归一化后的识别结果 list [{"text", "rect"}]

    请求: POST REMOTE_OCR_URL, {"uuid": str, "img": img_url}
    响应: {"uuid": str, "result": list[{"text", "rect": ...}]}
    """
    import uuid as _uuid
    try:
        import requests
    except ImportError:
        print("  ❌ requests 未安装，无法调用远程 OCR: pip install requests")
        return []

    if not img_url:
        return []

    payload = {"uuid": _uuid.uuid4().hex[:16], "img": img_url}
    try:
        resp = requests.post(REMOTE_OCR_URL, json=payload,
                             headers={"Content-Type": "application/json"},
                             timeout=timeout)
        if resp.status_code != 200:
            print("  ⚠️ 远程 OCR 状态码 {}: {}".format(resp.status_code, resp.text[:200]))
            return []

        data = resp.json()
        result = data.get("result")
        if not isinstance(result, list):
            return []

        # 归一化 rect 格式为 (left, top, right, bottom)
        norm = []
        for item in result:
            if not isinstance(item, dict):
                continue
            text = item.get("text") or item.get("txt") or ""
            text = str(text).strip()
            rect_raw = item.get("rect") or item.get("box") or item.get("bbox")
            rect = _normalize_rect(rect_raw)
            norm.append({"text": text, "rect": rect})
        return norm

    except Exception as e:
        print("  ⚠️ 远程 OCR 调用异常: {}".format(e))
        return []


def _normalize_rect(rect_raw) -> tuple:
    """归一化远程 OCR 返回的 rect 为 (left, top, right, bottom)"""
    if not rect_raw:
        return ()
    try:
        # dict 形式
        if isinstance(rect_raw, dict):
            if all(k in rect_raw for k in ("left", "top", "right", "bottom")):
                return (rect_raw["left"], rect_raw["top"],
                        rect_raw["right"], rect_raw["bottom"])
            return ()
        # 四点多边形 [[x,y]*4]
        if isinstance(rect_raw, (list, tuple)) and len(rect_raw) >= 4 and isinstance(rect_raw[0], (list, tuple)):
            xs = [p[0] for p in rect_raw if isinstance(p, (list, tuple)) and len(p) >= 2]
            ys = [p[1] for p in rect_raw if isinstance(p, (list, tuple)) and len(p) >= 2]
            if xs and ys:
                return (min(xs), min(ys), max(xs), max(ys))
            return ()
        # 四元组：远程 OCR 与本地 RapidOCR 同源，统一返回 (x, y, w, h)
        if isinstance(rect_raw, (list, tuple)) and len(rect_raw) == 4:
            a, b, c, d = rect_raw
            return (a, b, a + c, b + d)
    except Exception:
        pass
    return ()


def _ocr_scan(target_texts=None) -> list:
    """截图 + 远程 OCR 识别，返回匹配结果列表

    流程：截图到 SCREENSHOT_DIR → 转 HTTP URL → POST 远程 OCR → 匹配目标文本
    截图必须保存到 SCREENSHOT_DIR，因为文件服务器只服务该目录下的文件。

    Args:
        target_texts: 要匹配的文本列表，为 None 时返回全部识别结果

    Returns:
        匹配的 OCR 结果列表 [{"text": str, "rect": (l,t,r,b)}]
    """
    # 截图保存到 SCREENSHOT_DIR（文件服务器只映射该目录）
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    screenshot_path = os.path.join(SCREENSHOT_DIR, "ocr_{}.png".format(int(time.time() * 1000)))

    success = _take_screenshot(screenshot_path)
    if not success:
        success = _take_screenshot_via_driver(screenshot_path)
    if not success:
        print("  ⚠️ OCR 截图失败")
        return []

    # 转为 HTTP URL
    img_url = _local_path_to_url(screenshot_path)

    # 调远程 OCR
    all_results = _call_remote_ocr(img_url) if img_url else []
    # 清理临时截图
    try:
        os.remove(screenshot_path)
    except Exception:
        pass

    if not all_results:
        return []

    # 匹配目标文本
    if target_texts is None:
        return all_results

    matched = []
    for item in all_results:
        item_text = item.get("text", "")
        for target in target_texts:
            if target in item_text:
                matched.append(item)
                break
    return matched


def _ocr_find_and_click(text: str, ocr_results: list = None, click_offset_y: int = -20) -> bool:
    """远程 OCR 查找文本并点击，返回是否成功

    可传入已有的 OCR 结果列表避免重复截图+请求；
    若不传则单独截图+OCR。
    """
    if ocr_results is None:
        ocr_results = _ocr_scan([text])
    else:
        # 从已有结果中过滤匹配项
        ocr_results = [item for item in ocr_results if text in item.get("text", "")]
    if not ocr_results:
        return False
    target = ocr_results[0]
    rect = target.get("rect")
    if not rect or not isinstance(rect, (tuple, list)) or len(rect) < 4:
        print("  ⚠️ OCR 结果 rect 格式异常: {}".format(target))
        return False
    x = (int(rect[0]) + int(rect[2])) // 2
    y = (int(rect[1]) + int(rect[3])) // 2 + click_offset_y
    click((x, y))
    print("  👆 点击 '{}' 中心点 at ({}, {})".format(text, x, y))
    return True


def _screenshot_thread(round_num: int, stop_event: threading.Event):
    """截图线程：每 SHOT_INTERVAL 秒截图一次，直到收到 stop_event 通知

    Args:
        round_num: 当前对局轮次
        stop_event: 主线程发送的结束通知
    """
    shot_num = 1
    while not stop_event.is_set():
        filename = "{}_{}_{}.jpg".format(IMAGE_PREFIX, round_num, shot_num)
        save_path = os.path.join(SCREENSHOT_DIR, filename)
        print("  📸 截图 #{} → {}".format(shot_num, filename))
        success = _take_screenshot(save_path)
        if not success:
            print("  ⚠️  尝试备用截图方式...")
            success = _take_screenshot_via_driver(save_path)
        if success:
            print("  ✅ 截图已保存")
        else:
            print("  ❌ 截图保存失败，跳过此帧")

        shot_num += 1
        # 等待 SHOT_INTERVAL 秒，但随时可被 stop_event 唤醒
        stop_event.wait(timeout=SHOT_INTERVAL)

    print("  🛑 截图线程收到结束通知，本轮共截图 {} 张".format(shot_num - 1))


def run_screenshot_loop():
    """
    主循环：
      1. 开启截图线程（每3秒截图一次）
      2. 主进程循环检测：
         - 检测到"提示"或"出牌" → 点击"提示" → 点击"出牌"
         - 检测到"继续游戏" → 通知截图线程结束 → 点击"继续游戏" → 开始下一轮
      3. round_num 到 105 时进程退出
    """
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    print("📁 截图保存目录: {}".format(SCREENSHOT_DIR))

    MAX_ROUNDS = 305
    round_num = 202

    while round_num <= MAX_ROUNDS:
        print()
        print("=" * 60)
        print("🎮 对局 {}/{} 开始".format(round_num, MAX_ROUNDS))
        print("=" * 60)

        # 点击"快速开始"或"准备"进入对局
        start_()

        # 启动截图线程
        stop_event = threading.Event()
        t_screenshot = threading.Thread(
            target=_screenshot_thread,
            args=(round_num, stop_event),
            name="screenshot-round-{}".format(round_num),
            daemon=True,
        )
        t_screenshot.start()

        # 主进程：循环检测出牌/继续游戏
        round_over = False
        while not round_over:
            try:
                # 一次 OCR 扫描同时检测所有目标文本（仅判断存在性）
                all_ocr = _ocr_scan(["继续游戏", "不出", "提示", "出牌", "要不起", "不加倍"])

                # 检测"继续游戏" — 本轮结束
                has_continue = any("继续游戏" in item.get("text", "") for item in all_ocr)
                if has_continue:
                    print("  🏁 检测到 '继续游戏'，本轮结束")
                    # 通知截图线程结束
                    stop_event.set()
                    t_screenshot.join(timeout=10)
                    # 点击"继续游戏"（用 OCR 坐标，因为位置不固定）
                    _ocr_find_and_click("继续游戏", ocr_results=all_ocr)
                    time.sleep(1)
                    round_over = True
                    continue

                # 检测"要不起" — 叫牌阶段点不起
                if _ocr_find_and_click("要不起", ocr_results=all_ocr):
                    time.sleep(1)
                    continue

                # 检测"不加倍" — 加倍阶段点不加倍
                if _ocr_find_and_click("不加倍", ocr_results=all_ocr):
                    time.sleep(1)
                    continue

                # 检测"提示"或"出牌" — 轮到我出牌
                has_hint = any("提示" in item.get("text", "") for item in all_ocr)
                has_play = any("出牌" in item.get("text", "") for item in all_ocr)
                if has_hint or has_play:
                    # 区分两种形态：有"不出" → 提示在右；无"不出" → 提示在左
                    has_pass = any("不出" in item.get("text", "") for item in all_ocr)
                    hint_x = BTN_HINT_X_WITH_PASS if has_pass else BTN_HINT_X_NO_PASS
                    print("  🎯 检测到 '提示'/'出牌'，轮到我出牌 (形态{})".format(
                        "1:有不出" if has_pass else "2:无不出"))
                    # 点击"提示"（固定坐标，按形态选择）
                    click((hint_x, BTN_HINT_Y))
                    print("  👆 点击 '提示' at ({}, {})".format(hint_x, BTN_HINT_Y))
                    time.sleep(0.5)
                    # 点击"出牌"（固定坐标）
                    click((BTN_PLAY_X, BTN_PLAY_Y))
                    print("  👆 点击 '出牌' at ({}, {})".format(BTN_PLAY_X, BTN_PLAY_Y))
                    time.sleep(1)

            except Exception as e:
                print("  ❌ 检测异常: {}".format(e))
                time.sleep(1)

            # 短暂间隔避免 CPU 空转
            time.sleep(0.5)

        print()
        print("=" * 60)
        print("🎮 对局 {}/{} 结束".format(round_num, MAX_ROUNDS))
        print("=" * 60)

        round_num += 1

    print()
    print("🏁 已完成 {} 轮对局，进程退出".format(MAX_ROUNDS))


def main():
    """主入口：初始化 → 等待用户确认 → 截图循环 → 清理"""
    print("=" * 60)
    print("🎲 斗地主截图客户端")
    print("=" * 60)
    print()
    print("配置信息:")
    print("  Appium Server: {}".format(APPIUM_SERVER_URL))
    print("  设备 UDID: {}".format(DEVICE_UDID or "(未设置，请通过环境变量指定)"))
    print("  截图目录: {}".format(SCREENSHOT_DIR))
    print("  每轮时长: {}秒 ({}分钟)".format(ROUND_DURATION, ROUND_DURATION // 60))
    print("  截图间隔: {}秒".format(SHOT_INTERVAL))
    print("  每轮截图数: 约 {} 张".format(ROUND_DURATION // SHOT_INTERVAL))
    print("  图片命名: {}_<对局数>_<帧号>.jpg".format(IMAGE_PREFIX))
    print()

    user_input = input("按 Enter 开始截图采集，输入 q 退出: ").strip().lower()
    if user_input == "q" or user_input == "quit" or user_input == "exit":
        return

    # ── 步骤 3：截图循环 ──
    try:
        run_screenshot_loop()
    except KeyboardInterrupt:
        print()
        print("⚠️  用户中断截图循环 (Ctrl+C)")
    except Exception as e:
        print("❌ 截图循环异常: {}".format(e))
        import traceback
        traceback.print_exc()

    # ── 步骤 4：清理 ──
    print("👋 斗地主截图客户端已退出")


def switch_automator_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("automation"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break


if __name__ == "__main__":
    # WS_URL = "ws://127.0.0.1:8766"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
    WS_URL = "ws://192.168.58.27:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
    TARGET_ID = "10AD952G9H000G2"  # 机器人目标 ID
    try:
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL, logger_switch=True, role='robot')
        switch_automator_robot()
        main()

    except BaseException as e:
        print(e)
    finally:
        finish_script(json.dumps(
            {
                'SIRIUS': {
                    'completionProgress': 0,
                    'msg': '败了',
                    'taskStatus': False
                },
            }
        ))