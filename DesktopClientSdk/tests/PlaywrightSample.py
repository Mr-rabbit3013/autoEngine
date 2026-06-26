# -*- coding:utf-8 -*-
# Time:1/21/25 AM9:52
# Author:秋田
# FileName:PlaywrightSample.py
# SoftWare:PyCharm
import time

from playwright.sync_api import sync_playwright

def run(playwright):
    # 启动浏览器
    browser = playwright.chromium.launch(headless=False)  # 设置 headless=False 以便查看浏览器操作
    context = browser.new_context()

    # 定义一个变量来存储新页面
    new_page = None

    # 监听新页面的打开事件
    def handle_new_page(page):
        nonlocal new_page
        print(f'New page opened: {page.url}')
        new_page = page

    context.on("page", handle_new_page)

    # 打开初始页面
    page = context.new_page()
    page.goto("https://www.taobao.com/")  # 替换为实际网址

    # 假设点击某个按钮会打开一个新窗口或标签页
    # 替换为实际选择器

    page.locator(f':text("立即登录")').click()  # 替换为实际选择器

    # 获取新打开的页面
    # new_page = new_page_info.value
    #
    # # 等待新页面加载完成
    # if new_page:
    #     new_page.wait_for_load_state()
    #     print(f'New page URL: {new_page.url}')
    #     # 在新页面上进行操作
    #     new_page.click('//*[@id="q"]')  # 替换为新页面上的实际选择器

    time.sleep(1000)
    # 关闭浏览器
    browser.close()

with sync_playwright() as playwright:
    run(playwright)
