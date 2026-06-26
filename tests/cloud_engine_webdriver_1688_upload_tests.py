# -*- coding:utf-8 -*-
# Time:2025/1/07
# Author:秋田
# FileName:cloud_engine_webdriver_1688_upload_tests.py
# SoftWare:PyCharm
"""
1688图搜产品并采集页面数据测试用例

功能说明：
1. 打开1688网站
2. 点击图片搜索控件
3. 上传图片文件进行图搜
4. 等待搜索结果加载
5. 采集完整的页面数据信息
6. 将数据转换为CSV格式并保存到远端

使用方法：
1. 准备要上传的图片文件（jpg或png格式）
2. 将图片文件放在以下位置之一：
   - test目录下，命名为test_image.jpg或test_image.png
   - ~/Downloads目录下，命名为test_image.jpg或test_image.png
3. 或者修改main()函数调用，传入图片文件路径：
   main(image_file_path="/path/to/your/image.jpg")

输出文件：
- CSV文件：保存到~/Downloads（Linux系统保存到/tmp），文件名格式：1688_product_data_YYYYMMDD_HHMMSS.csv
- JSON文件：保存原始dump数据，文件名格式：1688_dump_data_YYYYMMDD_HHMMSS.json
"""
import json
import time
import os
import csv
import tempfile
import platform
from datetime import datetime

import app_configs
from app_configs import *
from engine_api.selector.by import By
from engine_api.automator.uiautomation import *
from engine_core import finish_script, cloud_rpa_context, dump_with_times
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager
from engine_core.logger import logger

# WebSocket 配置：需先启动 tests/src/wy_robot_websocket.py
WS_URL = "ws://127.0.0.1:8765"

def switch_web_robot():
    """切换到WebDriver机器人"""
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("Webdriver"):
            client_device_manager.switch_controller_robot(robot_type)
            break

import json
from engine_api.automator.uiautomation import upload_files
from engine_api.selector import selector_dict_to_selector
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
from autoAi.api import *

from engine_api.selector.by import By
from autoAi.api.vars import get_var_with_runtime
from typing import Dict, Tuple

selector_input = {'id': 'img-search-upload'}

file_paths_input = ['/Users/lingzhi/Downloads/ScreenShot_2026-01-06_205544_926.png']

timeout = 10.0


def parse_selector(selector_params: Dict) -> Tuple:
    """
    解析选择器参数。

    :param selector_params: 选择器参数字典
    :return: 选择器对象
    """
    selector_dict = {param: get_var_with_runtime(value) for param, value in selector_params.items()}
    selector_obj = selector_dict_to_selector(selector_dict)
    return selector_obj


def main():
    #
    try:
        # 1. 打开1688网站
        logger.info("正在打开1688网站...")
        open_url("https://www.1688.com")
        time.sleep(3)

        # 处理选择器参数
        selector_obj = None
        if isinstance(selector_input, str):
            # 如果是字符串，从运行时环境获取值，然后转换为选择器
            selector_text = get_var_with_runtime(selector_input)
            selector_obj = By.text(f'{selector_text}')
        elif isinstance(selector_input, dict):
            # 如果是字典，使用 parse_selector 解析（内部会处理值的交换）
            selector_obj = parse_selector(selector_input)
        else:
            raise ValueError("selector 参数格式异常，应为字符串或字典")

        # 处理文件路径参数
        file_paths = None
        if isinstance(file_paths_input, str):
            # 如果是字符串，从运行时环境获取值
            file_paths = get_var_with_runtime(file_paths_input)
        elif isinstance(file_paths_input, list):
            # 如果是列表，遍历每个元素，如果是字符串则从运行时环境获取值
            file_paths = []
            for path in file_paths_input:
                if isinstance(path, str):
                    file_paths.append(get_var_with_runtime(path))
                else:
                    file_paths.append(path)
        else:
            raise ValueError("filePaths 参数格式异常，应为字符串或列表")

        # 调用文件上传 API（在 WebDriver 引擎下支持多文件上传）
        result = upload_files(selector_obj, file_paths, timeout)

        if result is False:
            raise BaseException(f"文件上传失败: {file_paths}")

        touch_by_selector(By.text('搜索图片'))


        find_node_by_key('offer-list')


        print(f"文件上传成功: {file_paths}")
        return True
    except BaseException as e:
        print(f"文件上传异常: {e}")
        raise e


if __name__ == '__main__':
    try:
        async_main_with_websocket(targetId=app_configs.targetId, ws_url=WS_URL)
        switch_web_robot()
        main()

        finish_script(json.dumps(
            {
                'SIRIUS': {
                    'completionProgress': 100,
                    'msg': '1688图搜产品数据采集完成',
                    'taskStatus': True
                },
            }
        ))
    except BaseException as e:
        logger.error(f"执行失败: {e}")
        import traceback

        traceback.print_exc()
        finish_script(json.dumps(
            {
                'SIRIUS': {
                    'completionProgress': 0,
                    'msg': f'执行失败: {str(e)}',
                    'taskStatus': False
                },
            }
        ))
