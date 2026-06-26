# -*- coding:utf-8 -*-
# Time:3/3/25
# Author:秋田
# FileName:cloud_engine_webdriver_tests_robot_websocket.py
# SoftWare:PyCharm
"""
WebSocket 版机器人测试用例（参考 cloud_engine_webdriver_tests_robot.py）

使用方式：
  1. 先启动 WebSocket 服务端：python src/wy_robot_websocket.py
  2. 再运行本测试：python tests/cloud_engine_webdriver_tests_robot_websocket.py

配置需与 wy_robot_websocket.py 中的 WyRobotWebSocketConfig 保持一致。
"""
import json
import random
import time

from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
from engine_api.selector.by import By
from engine_api.automator.uiautomation import *
from engine_core import finish_script, cloud_rpa_context, get_bounds_to_rects
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager

from engine_core.logger import logger

# WebSocket 配置（与 wy_robot_websocket.py 的 WyRobotWebSocketConfig 保持一致）
# WS_URL = "ws://0.0.0.0:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
WS_URL = "ws://127.0.0.1:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
# WS_URL = "ws://127.0.0.1:8766"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
# TARGET_ID = "R28M701VJTJ"  # 机器人目标 ID
# TARGET_ID = "robot_target_id"  # 机器人目标 ID
TARGET_ID = "RFCX60B0LBN"  # 机器人目标 ID

APP_PKG = "com.autobee.engine.app"
APP_ACTIVITY = "com.cloud.engine.app.MainActivity"

def test_native_function(test_code):
    result = invoke_native_method(className='auto_engine_client.llm_tests.test_remote_api',
                                  methodName='get_dom_tree',
                                  parameterTypes=['str', 'str'],
                                  params=[test_code, "hello from cloud"])
    return result


def test_pyclip_function():
    result = invoke_native_method(
        packageName='auto_engine_client.ext_modules.pyperclip_model',
        className='ClipboardHandler',
        methodName='getClipboardText',
        parameterTypes=[],
        params=[])
    return result


class TestRemoteObject(RemoteObject):

    def __init__(self):
        self.cls_name = 'TestRemoteObject'
        self.package_name = 'auto_engine_client.llm_tests.test_remote_api'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def print_obj(self, world):
        return

    @called_remote_function
    def get_native_string(self):
        return


def test_remote_object():
    result = TestRemoteObject()
    result.print_obj("this is message from cloud")
    print(result.get_native_string())



def smoking_test():
    """
    冒烟测试：验证 Android Appium 侧 UIA 能力。
    """

    def require_exists(selector, timeout: float, msg: str):
        if not exists(selector, timeout=timeout):
            raise RuntimeError(msg)

    time.sleep(1.5)

    # Step 1: 手势验证
    w = get_display_width()
    h = get_display_height()
    points = [
        (int(w * 0.2), int(h * 0.35)),
        (int(w * 0.8), int(h * 0.35)),
        (int(w * 0.8), int(h * 0.7)),
    ]
    drag_by_points(points, 50.0)
    swipe_by_points(points, 50.0)
    logger.info("ocr_result=%s", find_selector_by_ocr(""))

    # Step 2: 上下滑动
    x = int(w * 0.5)
    swipe((x, int(h * 0.8), x, int(h * 0.3)), 100)
    time.sleep(1)
    swipe((x, int(h * 0.3), x, int(h * 0.8)), 50)
    swipe((x, int(h * 0.8), x, int(h * 0.3)), 10)

    # Step 3: 清空日志 + 进入测试页
    touch_by_selector(By.text("清空日志"))
    require_exists(By.text_contains("UI自动化测试"), timeout=3.0, msg="Cannot find entry: UI自动化测试")
    touch_by_selector(By.text("打开测试页"))

    # Step 4: 点击测试按钮
    touch_by_selector(By.text("测试按钮"))

    # Step 5: 输入覆盖校验
    input_sel = By.res("com.autobee.engine.app:id/input")
    require_exists(input_sel, timeout=2.0, msg="Cannot find input(EditText id=input) on TestActivity")
    touch_by_selector(input_sel)
    first = f"uia_first_{int(time.time() * 1000)}"
    second = f"uia_second_{int(time.time() * 1000)}"

    text(input_sel, first, timeout=2.0)
    read1 = get_text(input_sel, timeout=2.0)
    logger.info("input_write_1 first=%s read1=%s", first, read1)

    text(input_sel, second, timeout=2.0)
    read2 = get_text(input_sel, timeout=2.0)
    logger.info("input_write_2 second=%s read2=%s", second, read2)
    if second is not None and read2 is not None and second != read2:
        logger.warning("input overwrite mismatch (second!=read2), second=%s read2=%s", second, read2)

    # Step 6: 序列按钮
    require_exists(By.text("测试序列0"), timeout=2.0, msg="Cannot find text: 测试序列0")
    touch_by_selector(By.text("测试序列0"))
    wait(By.text("测试序列1"), timeout=2.0)
    touch_by_selector(By.text("测试序列1"))

    # Step 7: 属性读取
    bounds_obj = get_property(input_sel, "bounds", timeout=2.0)
    logger.info("visibleBounds=%s", bounds_obj)

    # Step 8: 应用切换
    start_app("com.taobao.taobao", "")
    start_app("com.uc108.mobile.hagd.samsung", "")
    time.sleep(1.0)
    start_app(APP_PKG, APP_ACTIVITY)

    # Step 9: 回溯产物
    dump("android_app_smoke_dump.xml")
    snapshot("C:/zyc_work/android_app_smoke_snapshot.png")

    # Step 10: API 覆盖 - 树结构查询
    parents = get_parents(input_sel, timeout=2.0)
    logger.info("parents_count=%s", len(parents) if parents else 0)
    logger.info("children_count(测试按钮)=%s", get_children_count(By.text("测试按钮"), timeout=2.0))
    _ = get_child(By.text("测试按钮"), 0, timeout=2.0)
    tree_data = dump()
    logger.info("dump_tree_type=%s", type(tree_data).__name__)

    # Step 11: API 覆盖 - shell/键盘/元素截图
    if not execute_shell_command("input keyevent 3"):
        home()
    time.sleep(0.5)
    start_app(APP_PKG, APP_ACTIVITY)
    require_exists(input_sel, timeout=3.0, msg="Cannot find input after home-resume")
    touch_by_selector(input_sel)
    send_keyboard("api_keyboard_test")
    save_element_screenshot(input_sel, "android_input_element.png", timeout=2.0)


def switch_web_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("appium"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break


if __name__ == '__main__':
    try:
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL, logger_switch=True, role='robot')
        switch_web_robot()
        smoking_test()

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
