#!/usr/bin/env python
# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright


def get_latest_parent_class(page, text):
    """
    🔥 万能无缓存：获取【文本所在父元素】的最新 CLASS
    完全绕过Playwright缓存，浏览器原生实时查询
    """
    return page.evaluate(f"""() => {{
        // 1. 找到包含指定文本的元素
        const elements = document.getElementsByTagName('*');
        let targetEl = null;

        for(let el of elements) {{
            if(el.innerText && el.innerText.trim() === '{text}') {{
                targetEl = el;
                break;
            }}
        }}

        // 2. 拿 父元素（这就是你要的！）
        const parent = targetEl ? targetEl.parentElement : null;

        // 3. 返回最新的父元素 class
        return parent ? parent.className : '';
    }}""")


def get_latest_parent_dom(page, text):
    """ 拿最新父元素完整DOM """
    return page.evaluate(f"""() => {{
        const elements = document.getElementsByTagName('*');
        let targetEl = null;

        for(let el of elements) {{
            if(el.innerText && el.innerText.trim() === '{text}') {{
                targetEl = el;
                break;
            }}
        }}

        const parent = targetEl ? targetEl.parentElement : null;
        return parent ? parent.outerHTML : '';
    }}""")


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=200)
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        url = "https://item.taobao.com/item.htm?id=761233016191&mi_id=00004oinmjncQxwwYuBu3_J8C1cc5i9NK732_z-5ovbAlsA&spm=a21xtw.29178619.0.0&xxc=shop&skuId=5250285928589"
        page.goto(url)
        page.wait_for_load_state("networkidle")

        sku_text = "单人豪华海鲜自助"

        # =========================
        # 点击SKU
        # =========================
        page.get_by_text(sku_text, exact=True).click()
        page.wait_for_timeout(800)  # 等待DOM重绘

        # =========================
        # 🔥 核心：获取【最新父元素CLASS】
        # 永远不会缓存！和浏览器DevTools完全一致！
        # =========================
        latest_parent_class = get_latest_parent_class(page, sku_text)
        latest_parent_dom = get_latest_parent_dom(page, sku_text)

        print("=" * 70)
        print("✅ 点击后【父元素】最新 CLASS：", latest_parent_class)
        print("=" * 70)
        print("✅ 点击后【父元素】最新 DOM：\n", latest_parent_dom)

        browser.close()


if __name__ == "__main__":
    run()