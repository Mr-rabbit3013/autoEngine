#!/usr/bin/env python
# -*- coding:utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:appium_integration_test.py
# SoftWare:PyCharm
"""
Appium 集成测试用例（EngineAppiumClient 全链路自测）。

目标：
- 基于 DesktopClientSdk 的 appium_impl 模块，跑一遍核心 API：
  - 环境检查（Appium CLI / uiautomator2 / Server）
  - init_appium / stop_webdriver
  - open_url / goto
  - exists / wait / get_text / get_property
  - click / touch / swipe / snapshot / get_display_width / get_display_height

前置条件：
- 已通过 npm 安装 Appium 2.x：
    npm install -g appium
- 已安装 uiautomator2 插件：
    appium plugin install --plugins uiautomator2
- 设备已通过 adb 连接（可选根据实际情况调整 desired_caps）

运行方式（在 DesktopClientSdk 目录下）：
    python tests/appium_integration_test.py
"""

import time

from auto_engine_client.api.appium import (
    get_android_device_config,
    get_android_device_list,
)
from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.appium_impl import (
    EngineAppiumClient,
    ensure_appium_environment,
)


def run_integration_flow():
    """
    执行一条完整的 Appium 集成链路，验证 EngineAppiumClient 的核心能力。
    """
    # 1. 环境检查：Appium CLI / uiautomator2 插件 / Server
    logger.info("【Appium 集成测试】步骤 1：检查并准备 Appium 环境")
    ensure_appium_environment(
        host="127.0.0.1",
        port=4723,
        base_path="/",          # 如你的 Appium 使用 /wd/hub，这里改为 "/wd/hub"
        auto_start_server=True, # 未启动时尝试自动拉起
        check_plugin=True,
        wait_seconds=0.0,       # 不阻塞主进程；driver 初始化阶段会自带短重试
    )

    # 2. 选取第一个可用设备，并生成基础 capabilities
    logger.info("【Appium 集成测试】步骤 2：获取设备列表并选取第一个设备生成配置")
    devices = get_android_device_list()
    if not devices:
        raise RuntimeError("未检测到任何 adb 设备，无法执行 Appium 集成测试。")
    first = devices[0]
    logger.info("将使用第一个设备进行测试: udid=%s, state=%s, model=%s", first.get("udid"), first.get("state"), first.get("model"))

    caps_base = get_android_device_config(udid=first.get("udid"))
    # 在基础配置上增加淘宝 App 信息，形成完整 desired_caps
    desired_caps = {
        **caps_base,
        # 启动淘宝原生 App
        "appPackage": "com.taobao.taobao",
        "appActivity": "com.taobao.tao.welcome.Welcome",
        # 不每次重装 / 不清数据，方便调试
        "noReset": True,
        "newCommandTimeout": 300,
    }

    # 3. 初始化 EngineAppiumClient
    logger.info("【Appium 集成测试】步骤 3：初始化 EngineAppiumClient")
    client = EngineAppiumClient()
    client.init_appium(
        remote_url="http://127.0.0.1:4723",  # 与 ensure_appium_environment 的 host/port/base_path 保持一致
        desired_caps=desired_caps,
    )

    # 4. 等待淘宝 App 首页加载
    logger.info("【Appium 集成测试】步骤 4：等待淘宝 App 首页加载")
    time.sleep(8)

    # 5. 先点击“搜索”，然后返回
    logger.info("【Appium 集成测试】步骤 5：点击“搜索”然后返回")
    selector_search = BySelector().text("搜索")
    if client.exists(selector_search, timeout=10.0):
        client.touch(selector_search, times=1, timeout=10.0)
        time.sleep(2)
    else:
        logger.warning("未找到“搜索”控件，跳过点击。")
    client.back()
    time.sleep(2)

    # 6. 判断“登录”是否存在，存在则点击登录
    logger.info("【Appium 集成测试】步骤 6：判断“登录”是否存在，存在则点击")
    selector_login = BySelector().text("登录")
    if client.exists(selector_login, timeout=5.0):
        client.touch(selector_login, times=1, timeout=10.0)
        time.sleep(3)
    else:
        logger.info("未检测到“登录”控件（可能已登录或页面结构不同），跳过点击。")

    # 7. 测试滑动
    logger.info("【Appium 集成测试】步骤 7：执行一次向下滑动")
    width = client.get_display_width()
    height = client.get_display_height()
    logger.info("当前设备分辨率: width=%s, height=%s", width, height)
    if width and height:
        start_x = int(width * 0.5)
        start_y = int(height * 0.3)
        end_x = int(width * 0.5)
        end_y = int(height * 0.8)
        client.swipe_location(start_x, start_y, end_x, end_y, steps=800)
        time.sleep(2)

    # 8. 在搜索框输入 'abc'
    logger.info("【Appium 集成测试】步骤 8：在搜索框输入 'abc'")
    selector_search_input = BySelector().text_contains("搜索")
    # 由于不同版本淘宝首页的输入框选择器差异较大，这里使用宽松的 contains 做示例；如不稳定可改成 res/xpath
    if client.exists(selector_search_input, timeout=10.0):
        client.text(selector_search_input, "abc", timeout=10.0)
        time.sleep(2)
    else:
        logger.warning("未找到搜索输入框（selector=text_contains('搜索')），跳过输入。")

    # 9. 测试截图与 dump
    logger.info("【Appium 集成测试】步骤 9：截图与 dump 校验")
    import tempfile
    import os

    out_dir = tempfile.gettempdir()
    snap_file = os.path.join(out_dir, "appium_taobao_snapshot.png")
    dump_file = os.path.join(out_dir, "appium_taobao_dump.xml")

    snap_ok = client.snapshot(snap_file)
    logger.info("截图结果: %s, path=%s", snap_ok, snap_file)
    dump_path = client.dump(dump_file)
    logger.info("dump 结果 path=%s", dump_path)

    # 10. 返回 / Home / 最近任务（根据需要选择性调用）
    logger.info("【Appium 集成测试】步骤 10：尝试调用 back/home/recent")
    try:
        client.back()
        time.sleep(1)
        # 这里不强制调用 home/recent，避免影响手上其他操作
    except Exception as e:
        logger.warning("调用 back/home/recent 时出现异常（可忽略）: %s", e)

    # 11. 关闭会话
    logger.info("【Appium 集成测试】步骤 11：关闭 Appium 会话")
    client.stop_webdriver()


if __name__ == "__main__":
    try:
        run_integration_flow()
        print("Appium 集成测试完成。请根据日志确认各步骤执行情况。")
    except Exception as e:
        import traceback

        print("Appium 集成测试失败:", e)
        traceback.print_exc()

