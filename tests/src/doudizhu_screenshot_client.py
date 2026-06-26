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
ROUND_DURATION = 100  # 两分钟

# 截图间隔（秒）
SHOT_INTERVAL = 3  # 每三秒截一次

# 图片前缀
IMAGE_PREFIX = "doudizhu"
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
    my_ganme_ocr = find_selector_by_ocr("快速开始")
    if my_ganme_ocr:
        print(my_ganme_ocr)
        game_1 = my_ganme_ocr[0]
        click((int(game_1["rect"][2]), int(game_1["rect"][3]) - 20))
    else:
        my_ganme_ocr = find_selector_by_ocr("准备")
        if my_ganme_ocr:
            print(my_ganme_ocr)
            game_1 = my_ganme_ocr[0]
            click((int(game_1["rect"][2]), int(game_1["rect"][3]) - 20))
    time.sleep(6)
    # my_ganme_ocr = find_selector_by_ocr("叫地主")
    # if my_ganme_ocr:
    #     game_1 = my_ganme_ocr[0]
    #     click((int(game_1["rect"][2]), int(game_1["rect"][3]) - 20))
    # else:
    #     my_ganme_ocr = find_selector_by_ocr("抢地主")
    #     if my_ganme_ocr:
    #         game_1 = my_ganme_ocr[0]
    #         click((int(game_1["rect"][2]), int(game_1["rect"][3]) - 20))


def run_screenshot_loop():
    """
    主循环：每两分钟为一个对局轮次，轮次内每隔 3 秒截图一次。
    每轮结束后暂停，等待用户按 Enter 继续。
    """
    # 确保截图目录存在
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    print("📁 截图保存目录: {}".format(SCREENSHOT_DIR))

    round_num = 66  # 对局数，从 1 开始


    while True:
        print()
        print("=" * 60)
        print("🎮 对局 {} 开始 — 截图采集（每 {} 秒一次，持续 {} 秒）".format(
            round_num, SHOT_INTERVAL, ROUND_DURATION))
        print("=" * 60)

        shot_num = 1  # 两分钟内的第几次截图，从 1 开始
        start_()


        start_time = time.time()
        round_end_time = start_time + ROUND_DURATION

        # 首次截图（立即执行）
        filename = "{}_{}_{}.jpg".format(IMAGE_PREFIX, round_num, shot_num)
        save_path = os.path.join(SCREENSHOT_DIR, filename)
        print("  📸 [{:>3}s] 截图 #{} → {}".format(0, shot_num, filename))
        success = _take_screenshot(save_path)
        if not success:
            print("  ⚠️  尝试备用截图方式...")
            success = _take_screenshot_via_driver(save_path)
        if success:
            print("  ✅ 截图已保存")
        else:
            print("  ❌ 截图保存失败，跳过此帧")

        shot_num += 1

        # 循环截图直到两分钟结束
        while time.time() < round_end_time:
            # 计算下一次截图的时间点
            next_shot_time = start_time + (shot_num - 1) * SHOT_INTERVAL
            now = time.time()

            if next_shot_time > round_end_time:
                # 超出两分钟范围，不再截图
                break

            if now < next_shot_time:
                # 还没到下次截图时间，等待
                wait_time = next_shot_time - now
                time.sleep(wait_time)

            elapsed = int(time.time() - start_time)
            filename = "{}_{}_{}.jpg".format(IMAGE_PREFIX, round_num, shot_num)
            save_path = os.path.join(SCREENSHOT_DIR, filename)
            print("  📸 [{:>3}s] 截图 #{} → {}".format(elapsed, shot_num, filename))
            success = _take_screenshot(save_path)
            if not success:
                print("  ⚠️  尝试备用截图方式...")
                success = _take_screenshot_via_driver(save_path)
            if success:
                print("  ✅ 截图已保存")
            else:
                print("  ❌ 截图保存失败，跳过此帧")

            shot_num += 1

        total_shots = shot_num - 1
        print()
        print("=" * 60)
        print("🎮 对局 {} 结束 — 共截图 {} 张".format(round_num, total_shots))
        print("=" * 60)

        # 等待用户输入继续下一轮
        print()
        user_input = input("按 Enter 继续下一轮截图，输入 q 退出: ").strip().lower()
        if user_input == "q" or user_input == "quit" or user_input == "exit":
            print("👋 用户选择退出")
            break

        round_num += 1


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