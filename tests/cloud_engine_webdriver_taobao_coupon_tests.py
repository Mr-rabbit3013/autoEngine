# -*- coding:utf-8 -*-
# Time:2026/3/12
# Author:自动生成
# FileName:cloud_engine_webdriver_taobao_coupon_tests.py
# SoftWare:PyCharm
"""
使用 EngineApi 客户端，通过 WebDriver 打开指定淘宝商品链接，
然后依次点击：
  1. 文本为“35元券1张❤自助充值/有效期长”的控件
  2. 文本为“立即购买”的控件
  3. 文本包含“提交订单”的控件

使用方式：
  1. 先启动 WebSocket 服务端：python tests/src/wy_robot_websocket.py
  2. 再运行本测试：python tests/cloud_engine_webdriver_taobao_coupon_tests.py
"""

import json
import time

from engine_api.selector.by import By
from engine_api.automator.uiautomation import *
from engine_core import finish_script, cloud_rpa_context
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager
from engine_core.logger import logger

# WebSocket 配置（与 wy_robot_websocket.py 的 WyRobotWebSocketConfig 保持一致）
WS_URL = "ws://127.0.0.1:8765"  # 客户端连接地址（服务端在 0.0.0.0:8765 监听）
TARGET_ID = "robot_target_id"  # 机器人目标 ID

TAOBAO_ITEM_URL = (
    "https://item.taobao.com/item.htm?"
    "abbucket=18&id=600254519991&skuId=5484330231527"
)


def switch_web_robot():
    """切到 WebDriver 引擎（与其它 webdriver 测试保持一致）"""
    robot_list = list(
        client_device_manager.engine_robot_clients.get(
            cloud_rpa_context.current_devices_id
        ).keys()
    )
    for robot_type in robot_list:
        if robot_type.lower().endswith("webdriver"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break


def main():
    logger.info("步骤1：打开指定淘宝商品链接")
    open_url(TAOBAO_ITEM_URL)
    time.sleep(3)

    logger.info("步骤2：点击“35元券1张❤自助充值/有效期长”")
    coupon_selector = By.text("35元券1张❤自助充值/有效期长")
    touch_by_selector(coupon_selector, timeout=15.0)
    time.sleep(2)

    logger.info("步骤3：点击“立即购买”")
    buy_selector = By.text("立即购买")
    touch_by_selector(buy_selector, timeout=15.0)
    time.sleep(3)

    logger.info("步骤4：点击包含“提交订单”的控件")
    submit_selector = By.text_contains("提交订单")
    touch_by_selector(submit_selector, timeout=20.0)
    time.sleep(3)


if __name__ == "__main__":
    try:
        # 连接 WebSocket 通道并启动 webdriver 机器人
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL)
        switch_web_robot()
        main()
        # 成功结束
        finish_script(
            json.dumps(
                {
                    "SIRIUS": {
                        "completionProgress": 100,
                        "msg": "淘宝优惠券下单流程执行完成",
                        "taskStatus": True,
                    },
                }
            )
        )
    except BaseException as e:
        logger.error(f"执行失败: {e}")
        import traceback

        traceback.print_exc()
    finish_script(
        json.dumps(
            {
                "SIRIUS": {
                    "completionProgress": 0,
                    "msg": f"执行失败: {str(e)}",
                    "taskStatus": False,
                },
            }
        )
    )
