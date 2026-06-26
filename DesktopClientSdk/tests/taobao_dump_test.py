# -*- coding:utf-8 -*-
# Time:1/22/25 AM11:07
# Author:秋田
# FileName:taobao_dump_test.py
# SoftWare:PyCharm
import time

from playwright.sync_api import sync_playwright

def get_dom_tree(page):
    dom_tree = page.evaluate('''() => {
           function serializeElement(element) {
               const obj = {
                   tagName: element.tagName.toLowerCase(),
                   nodeType: element.nodeType,  // 节点类型
                   attributes: {},
                   children: []
               };
               // 获取元素的所有属性
               for (const attr of element.attributes) {
                   obj.attributes[attr.name] = attr.value;
               }
               // 递归处理子元素
               for (const child of element.children) {
                   obj.children.push(serializeElement(child));
               }
               return obj;
           }
           // 从根元素开始序列化
           return serializeElement(document.documentElement);
       }''')
    return dom_tree


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto('https://www.taobao.com')

    # 获取页面中所有 CSS 规则
    css_rules = get_dom_tree(page)

    print(css_rules)
    # for rule in css_rules:
    #     print(rule)

    time.sleep(1000)
    browser.close()
