# -*- coding:utf-8 -*-
# Time:2/5/25 PM2:03
# Author:秋田
# FileName:cloud_engine_webdriver_tests.py
# SoftWare:PyCharm
import json
import random
import time

import app_configs
from app_configs import *
from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
from engine_api.selector.by import By
from engine_api.automator.uiautomation import *
from engine_core import finish_script, cloud_rpa_context, get_bounds_to_rects
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager

from engine_core.logger import logger

# WebSocket 配置：需先启动 tests/src/wy_robot_websocket.py
WS_URL = "ws://127.0.0.1:8765"

def test_native_function(test_code):
    result = invoke_native_method(className='desktop_client.llm_tests.test_remote_api',
                                  methodName='get_dom_tree',
                                  parameterTypes=['str', 'str'],
                                  params=[test_code, "hello from cloud"])
    return result


class TestRemoteObject(RemoteObject):

    def __init__(self):
        self.cls_name = 'TestRemoteObject'
        self.package_name = 'desktop_client.llm_tests.test_remote_api'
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
    open_url("https://kyfw.12306.cn/otn/leftTicket/init?linktypeid=dc")

    exists(By.desc('车票'))
    time.sleep(4)
    hover(get_bounds_to_rects(find_node_by_key('车票')[1]).get_touch_location())

    try:
        touch_by_selector(By.text('单程'))
    except Exception as e:
        print(e)

    touch_by_selector(By.res('fromStationText'))

    send_keyboard('H')
    send_keyboard('Z')
    send_keyboard('D')

    touch_by_selector(By.text('杭州东'))

    touch_by_selector(By.res('toStationText'))

    send_keyboard('S')
    send_keyboard('H')

    touch_by_selector(By.text('上海'))

    touch(get_bounds_to_rects(By.res('train_date')).get_touch_location())

    text(By.res('train_date'), '2025-12-08')

    touch_by_selector(By.text('查询'))

    exists(By.text('G1384'))

    bottom = get_bounds_to_rects(By.text('C3072')).bottom
    swipe((300, 100, 300, bottom), 200)

    touch_by_selector(By.desc_contains('预订C3072'))

    find_node_by_child_has_key()

    time.sleep(10)


def switch_web_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("Webdriver"):
            client_device_manager.switch_controller_robot(robot_type)
            break


if __name__ == '__main__':
    try:

        async_main_with_websocket(targetId=app_configs.targetId, ws_url=WS_URL)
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
