# -*- coding:utf-8 -*-
# Time:3/20/25 PM3:19
# Author:秋田
# FileName:login_test.py
# SoftWare:PyCharm
from playwright.sync_api import sync_playwright
from playwright.sync_api import sync_playwright

def find_and_fill_input_in_iframes(page, xpath, input_value):
    """
    遍历页面中的所有 iframe，并对符合条件的元素进行输入操作。
    :param page: Playwright 的 Page 对象
    :param xpath: 要查找的 XPath 表达式
    :param input_value: 要输入的值
    """
    # 获取所有 iframe，包括主文档
    frames = page.frames

    for frame in frames:
        try:
            # 在当前 iframe 中查找目标元素
            elements = frame.query_selector_all(f"xpath={xpath}")
            if elements:
                print(f"在 iframe 中找到 {len(elements)} 个匹配的元素: {frame.name or 'Main Frame'}")
                for element in elements:
                    # 对每个匹配的元素输入值
                    element.fill(input_value)
                    print(f"已成功输入值 '{input_value}' 到元素中")
        except Exception as e:
            # 如果 iframe 不可访问或出现其他错误，跳过
            print(f"无法访问 iframe: {frame.name or 'Main Frame'}, 错误: {e}")

def main():
    with sync_playwright() as p:
        # 启动浏览器
        browser = p.chromium.launch(headless=False)  # 设置 headless=False 以便观察操作
        page = browser.new_page()

        # 打开目标网页
        page.goto("https://etencip.mybank.cn/")  # 替换为目标网页 URL

        # 等待页面加载完成（根据需要调整超时时间）
        page.wait_for_load_state("networkidle")

        # 定义要查找的 XPath 和输入值
        target_xpath = '//*[@id="domain"]/div[2]/div[2]/input'
        input_value = "1234121"

        # 遍历所有 iframe 并查找目标元素
        find_and_fill_input_in_iframes(page, target_xpath, input_value)

        # 关闭浏览器
        browser.close()

if __name__ == "__main__":
    main()



