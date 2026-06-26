# -*- coding:utf-8 -*-
# Time:2026/3/16
# Author:自动生成
# FileName:appium_taobao_native_test.py
# SoftWare:PyCharm
"""
Appium 官方原始 API 示例：
1. 连接当前 adb 设备（通过 Appium Server）
2. 启动淘宝 App

使用前准备：
- 启动 Appium Server，例如：
    appium --address 127.0.0.1 --port 4723
- 确保 adb 能识别到设备：adb devices
- 根据你的真实设备信息调整 desired_caps（系统版本 / 设备名 / 包名 / Activity）
"""

from appium import webdriver
from appium.options.android import UiAutomator2Options


def main():
    # 根据你当前 adb 设备 R28M701VJTJ 调整后的配置
    desired_caps = {
        "platformName": "Android",
        # 如需更精确，可改成手机实际 Android 版本，例如 "13"
        "platformVersion": "12",
        # 设备 ID：必须与 adb devices 输出一致
        "deviceName": "R28M701VJTJ",
        "automationName": "UiAutomator2",
        # 淘宝 App 的包名与启动 Activity，按你设备上实际安装情况调整
        "appPackage": "com.taobao.taobao",
        "appActivity": "com.taobao.tao.welcome.Welcome",
        # 不每次重装 / 不清数据，方便调试
        "noReset": True,
        "newCommandTimeout": 300,
    }

    # 连接本地 Appium Server（Appium Python Client 2.x 推荐用 options，而不是 desired_capabilities）
    options = UiAutomator2Options().load_capabilities(desired_caps)
    driver = webdriver.Remote("http://127.0.0.1:4723/wd/hub", options=options)

    # 简单等待几秒，让淘宝首页加载
    import time

    time.sleep(10)

    # 这里暂时不做额外操作，仅确认能成功启动 App
    print("已通过 Appium 启动淘宝 App（请在手机上确认）")

    # 结束会话
    driver.quit()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Appium 原始 API 测试失败:", e)

