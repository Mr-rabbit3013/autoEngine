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
# WS_URL = "ws://192.168.58.90:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
WS_URL = "ws://127.0.0.1:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
TARGET_ID = "robot_target_id"  # 机器人目标 ID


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


def main():
    # 打开淘宝
    open_url("https://www.baidu.com")
    close()
    open_url("https://www.taobao.com")

    # print(test_native_function("remote cloud api "))
    # test_remote_object()

    print(find_selector_by_ocr(""))

    selector = By.text_contains('搜索')
    print(get_property(selector, 'visibleBounds'))

    selector = By.xpath('//*[@id="q"]')
    text(selector, '输入字段')

    selector = By.res('q')
    text(selector, '输入字段2')
    logger.info('find objects')

    print(find_node_by_key('search-content-col'))
    print(find_node_by_child_has_key('付款'))

    time.sleep(2)

    swipe((300, 100, 300, 1500), 200)
    touch_by_selector(selector)

    time.sleep(2)

    random_number = random.randint(1, 2)
    if random_number == 1:
        selector = By.text_contains('登录')
        touch_by_selector(selector)
        logger.info('find objects by text_contains')
    else:
        print("执行 B")
        selector = By.text('立即登录')
        touch_by_selector(selector)
        logger.info('find objects by text')

    time.sleep(2)

    selector = By.desc('账号名/邮箱/手机号')
    text(selector, '123552342')

    time.sleep(2)
    open_url(
        'https://shop72944408.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.b9647dd6nS45qI')

    time.sleep(2)

    selector = By.clazz('cardContainer--CwazTl0O')
    count = get_selector_count(selector, 10.0)
    for index in range(0, count):
        selector = By.clazz('cardContainer--CwazTl0O').index(index)
        logger.info(get_text(selector))

    open_url('https://www.12306.cn/index/index.html')

    chepiao_rect = hover(get_bounds_to_rects(find_node_by_key('车票')[0]).get_touch_location())
    touch_by_selector(By.text('单程'))

    open_url('https://excalidraw.com/')
    touch_by_selector(By.xpath("//input[@aria-label='自由书写']"), timeout=15.0)

    point_array = [(300, 200), (300, 400), (500, 600)]
    steps = 20
    drag_by_points(point_array, steps)

    logger.info(f"width:{get_display_width()} height :{get_display_height()}")


def switch_web_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("webdriver"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break


if __name__ == '__main__':
    try:
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL, logger_switch=True, role='robot')
        switch_web_robot()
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
