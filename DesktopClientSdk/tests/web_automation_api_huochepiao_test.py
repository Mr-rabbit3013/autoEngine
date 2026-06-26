# -*- coding:utf-8 -*-
# Time:1/21/25 PM7:15
# Author:秋田
# FileName:web_automation_api_test.py
# SoftWare:PyCharm
import json
import random
import time

from auto_engine_client.drivers.webdriver_impl.playwright_impl import playwright_context

from auto_engine_client.api.web.automator import *
from auto_engine_client.api.by import By
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.ext_modules.automator_ext_module import find_dict_by_child_has_key, find_dict_by_key


def test():

    open_url("https://www.12306.cn/index/index.html")
    exists(By.text('车票'))
    hover_by_selector(By.res("J-chepiao"))
    time.sleep(4)
    touch_by_selector(By.text('单程'))

    json.dumps(dump(),ensure_ascii=False)

    touch_by_selector(By.res('fromStationText'))
    text(By.res('fromStationText'), '杭州')
    send_keyboard('杭州')
    touch(388, 8174)
    touch_by_selector(By.desc_contains('预订C3072'))

    '预订C3072次车13:52从杭州西出发，15:11到上海南,当日到达历时01:19的车票'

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
    engine_webdriver.init_webdriver()

    test()
