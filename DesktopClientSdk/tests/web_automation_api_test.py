# -*- coding:utf-8 -*-
# Time:1/21/25 PM7:15
# Author:秋田
# FileName:web_automation_api_test.py
# SoftWare:PyCharm
import json
import random
import time


from auto_engine_client.api.web.automator import *
from auto_engine_client.api.by import By
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver
from auto_engine_client.ext_modules.automator_ext_module import find_dict_by_child_has_key, find_dict_by_key


def test_switch_view_and_get_view_hierarchy():
    """
    Web 端冒烟：验证 get_view_hierarchy、switch_view、new_tab 是否可用。

    说明：与 api/app/automator.py（Win32）里同名方法语义对应，但本文件只跑浏览器自动化。
    第二个页面必须用 new_tab：open_url 会在当前 tab 内跳转，不会产生多标签，switch_view 无法切换。

    使用 example.com / example.org 两个轻量页面。
    """
    engine_webdriver.init_webdriver()
    try:
        # case 1：单 tab 时 get_view_hierarchy 应返回非空列表（优先为 URL）
        open_url("https://example.com/")
        time.sleep(1)
        h1 = get_view_hierarchy()
        logger.info("case1 get_view_hierarchy(single tab): %s", h1)
        assert isinstance(h1, list)
        assert len(h1) >= 1

        # case 2：新建标签页打开第二个 URL（不可再用 open_url，否则仍只有一个 tab）
        assert new_tab("https://example.org/") is True
        time.sleep(1.5)
        h2 = get_view_hierarchy()
        logger.info("case2 get_view_hierarchy(two tabs): %s", h2)
        assert len(h2) >= 2

        # case 3：按 URL 子串切回 example.com（当前活动 tab 可能仍是最后一个，switch 后 get_page 应对齐）
        ok = switch_view("example.com", {})
        page_after = get_page()
        logger.info("case3 switch_view(example.com): ok=%s get_page=%s", ok, page_after)
        assert ok is True
        assert "example.com" in (page_after or "")

        # case 4：切到 example.org
        ok2 = switch_view("example.org", {})
        page_after2 = get_page()
        logger.info("case4 switch_view(example.org): ok=%s get_page=%s", ok2, page_after2)
        assert ok2 is True
        assert "example.org" in (page_after2 or "")

        # case 5：按 tab 序号 0 切换（0-based，对应第一个 tab 一般为 example.com）
        ok3 = switch_view("0", {})
        page_idx0 = get_page()
        logger.info("case5 switch_view(index 0): ok=%s get_page=%s", ok3, page_idx0)
        assert ok3 is True
        assert "example.com" in (page_idx0 or "")
    finally:
        engine_webdriver.stop_webdriver()


def test():
    open_url("https://web.m.taobao.com/app/tbpc-trade/tbpc-pay-success/home?biz_order_ids=4502209899029007308")

    close("https://www.taobao.com/")

    get_page()

    open_url('https://buyertrade.taobao.com/trade/itemlist/list_bought_items.htm?spm=a21bo.jianhua/a.bought.1.5af92a89JlLebP')
    touch_by_selector(By.text('Same外设'))

    touch_by_selector(By.text('客服'))

    print(json.dumps(dump_tree(),ensure_ascii=False))
    get_selector_count(By.text('提交订单￥185'))

    exists(By.text('提交订单￥185'))

    open_url('https://market.m.taobao.com/app/im/chat/index.html?&uid=cntaobao%E4%BC%98%E5%8B%A4%E5%AE%98%E6%96%B9%E6%97%97%E8%88%B0%E5%BA%97&gid=&type=web#/')

    find_selector_by_ocr('登录')
    send_keyboard('iphone')
    touch_by_selector(By.text_contains("登录"))

    parent = get_parents(By.res('q'))

    print(json.dumps(dump_tree(), ensure_ascii=False))
    open_url(
        'https://mybank.icbc.com.cn/icbc/newperbank/perbank3/frame/frame_index.jsp')

    touch_by_selector(By.text('密码登录'))

    time.sleep(5)

    send_keyboard('12311123')
    # 打开淘宝
    open_url("https://www.taobao.com/")
    # open_url('https://excalidraw.com/')

    text(By.res('q'), 'Iphone15')

    touch_by_selector(By.text('搜索'))
    with open(dump(), 'r', encoding='utf-8') as fp:
        print(json.load(fp))

    open_url(
        'https://s.taobao.com/search?commend=all&ie=utf8&initiative_id=tbindexz_20170306&page=1&preLoadOrigin=https%3A%2F%2Fwww.taobao.com&q=iPhone14&search_type=item&sourceId=tb.index&spm=a21bo.jianhua%2Fa.201856.d13&ssid=s5-e&tab=all')

    # selector = By.xpath('//*[@id="q"]')
    # text(selector, '输入字段')
    logger.info('find objects')

    print(dump_tree())

    print(find_dict_by_child_has_key('付款'))

    print(find_dict_by_key('search-content-col'))

    open_url(
        'https://s.taobao.com/search?commend=all&ie=utf8&initiative_id=tbindexz_20170306&page=1&preLoadOrigin=https%3A%2F%2Fwww.taobao.com&q=iPhone14&search_type=item&sourceId=tb.index&spm=a21bo.jianhua%2Fa.201856.d13&ssid=s5-e&tab=all')

    print(find_selector_by_ocr(''))
    with open(dump(), 'r', encoding='utf-8') as fp:
        print(json.load(fp))
    point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径

    swipe_by_points(point_array, 200)

    print(f"snapsht : {snapshot()}")

    time.sleep(2)

    swipe((300, 100, 300, 1500), 200)

    selector = By.text_contains('启航数码')
    rect = get_property(selector, 'visibleBounds')
    print(get_property(selector, 'visibleBounds'))

    center_x = (rect['left'] + rect['right']) / 2
    center_y = (rect['top'] + rect['bottom']) / 2
    # touch_by_selector(selector)

    touch(x=center_x, y=center_y)

    time.sleep(2)

    random_number = random.randint(1, 2)

    # 判断随机数
    if random_number == 1:
        selector = By.text_contains('登录')
        touch_by_selector(selector)
        logger.info('find objects by text_contains')
    else:
        print("执行 B")  # 否则执行 B
        selector = By.text('立即登录')
        touch_by_selector(selector)
        logger.info('find objects by text')

    time.sleep(2)

    selector = By.desc('账号名/邮箱/手机号')
    text(selector, '123552342')

    time.sleep(2)
    open_url(
        'https://csdhts.tmall.com/category-1503736549.htm?spm=a1z10.1-b.w5001-22369603665.3.6ff15206rGq0P4&search=y&parentCatId=1503736546&parentCatName=%D0%A1%D1%A7%C0%E0&catName=%D0%A1%D1%A7%B4%C7%CA%E9&scene=taobao_shop')

    time.sleep(2)

    selector = By.clazz('item')
    count = get_selector_count(selector, 10)
    for index in range(0, count):
        selector = By.clazz('item').index(index)
        logger.info(get_text(selector))

    open_url('https://excalidraw.com/')

    touch_by_selector(By.xpath("//input[@aria-label='自由书写']"))

    point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
    steps = 20  # 总步数
    drag_by_points(point_array, steps)

    logger.info(f"width:{get_display_width()} height :{get_display_height()}")

    open_url('https://excalidraw.com/')
    time.sleep(2)
    touch_by_selector(By.xpath("//input[@aria-label='自由书写']"))
    time.sleep(2)
    point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
    steps = 20  # 总步数
    drag_by_points(point_array, steps)
    time.sleep(2)
    engine_webdriver.stop_webdriver()

    engine_webdriver.init_webdriver()
    open_url('https://excalidraw.com/')
    time.sleep(2)
    touch_by_selector(By.xpath("//input[@aria-label='自由书写']"))
    time.sleep(2)
    point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
    steps = 20  # 总步数
    drag_by_points(point_array, steps)
    time.sleep(2)
    engine_webdriver.stop_webdriver()
    time.sleep(10)


if __name__ == '__main__':
    import sys

    test_switch_view_and_get_view_hierarchy()

    if len(sys.argv) > 1 and sys.argv[1] in ("switch", "switch_view", "view_hierarchy"):
        test_switch_view_and_get_view_hierarchy()
    else:
        engine_webdriver.init_webdriver()
        test()
