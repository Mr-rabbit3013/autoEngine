#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2026/3/31
# @Last Modified by:  sephyioth
# @Last Modified time: 2026/3/31
# @File: web_plugin_test.py
from playwright.sync_api import sync_playwright, Page
import json
from pathlib import Path

def get_extension_ui_tree(page: Page) -> dict:
    """递归获取页面（含iframe）完整可点击元素树"""
    def traverse_element(el, depth=0):
        if not el:
            return None
        # 只抓取可见、可交互元素（可按需过滤）
        try:
            is_visible = el.is_visible()
            is_enabled = el.is_enabled()
            if not is_visible or not is_enabled:
                return None
        except:
            return None

        # 提取元素关键信息
        tag = el.evaluate("el => el.tagName.toLowerCase()")
        text = el.inner_text().strip() or el.get_attribute("placeholder") or ""
        attrs = {
            "id": el.get_attribute("id"),
            "class": el.get_attribute("class"),
            "role": el.get_attribute("role"),
            "type": el.get_attribute("type")
        }
        attrs = {k: v for k, v in attrs.items() if v}

        node = {
            "depth": depth,
            "tag": tag,
            "text": text[:50],  # 截断长文本
            "attrs": attrs,
            "children": []
        }

        # 递归子元素
        children = el.query_selector_all("*")
        for child in children:
            child_node = traverse_element(child, depth + 1)
            if child_node:
                node["children"].append(child_node)

        # 处理iframe（穿透获取内部元素）
        if tag == "iframe":
            try:
                iframe = page.frame_locator(f"#{attrs.get('id')}") if attrs.get("id") else page.frame_locator(f"[src='{el.get_attribute('src')}']")
                iframe_el = iframe.locator("body")
                iframe_node = traverse_element(iframe_el, depth + 1)
                if iframe_node:
                    node["children"].append({"type": "iframe_content", **iframe_node})
            except:
                pass

        return node

    # 从body开始遍历
    root = page.query_selector("body")
    tree = traverse_element(root)
    return {
        "platform": "chromium",
        "extension_url": page.url,
        "ui_tree": tree,
        "total_elements": count_elements(tree)
    }

def count_elements(node: dict) -> int:
    """统计元素总数"""
    if not node:
        return 0
    count = 1
    for child in node.get("children", []):
        count += count_elements(child)
    return count

def main():
    # 1. 配置扩展路径（替换为你的扩展目录）
    EXTENSION_PATH = Path(__file__).parent / "my-chrome-extension"  # 包含manifest.json的目录
    USER_DATA_DIR = "./playwright_extension_profile"  # 持久化目录

    with sync_playwright() as p:
        # 2. 启动带扩展的浏览器上下文（关键）
        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,  # 必须关闭无头
            channel="chrome",  # 使用本地Chrome，而非Playwright内置Chromium
            args=[
                f"--disable-extensions-except={EXTENSION_PATH}",
                f"--load-extension={EXTENSION_PATH}",
                "--no-sandbox"
            ]
        )

        # 3. 获取扩展ID（Manifest V3用service_worker）
        service_worker = context.wait_for_event("serviceworker")
        extension_id = service_worker.url.split("/")[2]
        print(f"扩展ID: {extension_id}")

        # 4. 直接访问扩展Popup页面（替代点击图标）
        popup_url = f"chrome-extension://{extension_id}/popup.html"
        page = context.new_page()
        page.goto(popup_url, timeout=10000)
        page.wait_for_load_state("domcontentloaded")

        # 5. 抓取并打印完整元素树
        ui_tree = get_extension_ui_tree(page)
        print(json.dumps(ui_tree, indent=2, ensure_ascii=False))

        context.close()

if __name__ == "__main__":
    main()