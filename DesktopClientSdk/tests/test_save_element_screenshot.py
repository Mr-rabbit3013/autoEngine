# -*- coding:utf-8 -*-
# Time:1/25/25
# Author:秋田
# FileName:test_save_element_screenshot.py
# SoftWare:PyCharm
"""
测试 save_element_screenshot API
测试场景：打开淘宝，在搜索框输入文本，然后保存logo控件的截图
"""
import time
import os

from auto_engine_client.api.web.automator import (
    open_url,
    text,
    touch_by_selector,
    save_element_screenshot
)
from auto_engine_client.api.by import By
from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.ext_modules.composite_api_module import send_text_by_characters


def test_save_element_screenshot():
    """
    测试 save_element_screenshot API
    1. 打开淘宝网站
    2. 在id为q的搜索框输入'ABCD'
    3. 保存logo控件的截图到文件
    """
    try:
        # 初始化浏览器
        logger.info("正在初始化浏览器...")
        engine_webdriver.init_webdriver()
        time.sleep(2)

        # 1. 打开淘宝网站
        logger.info("正在打开淘宝网站...")
        open_url("https://www.taobao.com/")
        time.sleep(3)  # 等待页面加载

        # 2. 在id为q的搜索框输入'ABCD'
        logger.info("正在搜索框中输入'ABCD'...")
        search_selector = By.res('q')  # 通过id选择器定位搜索框

        touch_by_selector(search_selector)
        send_text_by_characters('ABCD')
        time.sleep(1)  # 等待输入完成

        logger.info("成功在搜索框输入'ABCD'")

        # 3. 保存logo控件的截图
        # logo元素：<a href="https://www.taobao.com/" role="img" class="logo-bd clearfix">
        logger.info("正在定位logo控件...")
        logo_selector = By.clazz('logo-bd')  # 通过class选择器定位logo

        # 保存截图到当前目录（tests目录）
        save_path = os.path.join(os.path.dirname(__file__), 'taobao_logo_screenshot.png')
        logger.info(f"正在保存logo截图到: {save_path}")

        result = save_element_screenshot(logo_selector, save_path, timeout=10.0)

        if result:
            logger.info(f"✅ 成功保存logo截图到: {save_path}")
            print(f"✅ 截图已保存到: {save_path}")
        else:
            logger.error("❌ 保存logo截图失败")
            print("❌ 保存logo截图失败")

        # 等待一下，方便观察结果
        time.sleep(2)

        return result

    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 可选：关闭浏览器（如果需要）
        # engine_webdriver.stop_webdriver()
        pass


if __name__ == '__main__':
    """
    运行测试用例
    """
    print("=" * 60)
    print("开始测试 save_element_screenshot API")
    print("=" * 60)

    success = test_save_element_screenshot()

    print("=" * 60)
    if success:
        print("✅ 测试完成！")
    else:
        print("❌ 测试失败！")
    print("=" * 60)
