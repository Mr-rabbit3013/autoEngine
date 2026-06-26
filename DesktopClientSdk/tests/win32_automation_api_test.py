# -*- coding:utf-8 -*-
# Time:4/9/25 PM5:42
# Author:秋田
# FileName:win32_automation_api_test.py
# SoftWare:PyCharm
import json
import random
import time

from auto_engine_client.api.app.automator import *
from auto_engine_client.cloud_engine_context import logger

from auto_engine_client.api.by import By
from auto_engine_client.drivers.automation_impl.automator_client_impl import engine_automator


def test():
    start_app('Microsoft Edge', "https://www.taobao.com")

    login_selector = By.text('免费注册')
    touch_by_selector(login_selector, 1, 10)

    input_selector = By.desc('请输入你的手机号码')
    text(input_selector, '1235121', 10)

    input_selector = By.desc_contains('输入你的手机号码')
    text(input_selector, '1191919912', 10)

    start_app('FileZilla', "")

    host_selector = By.text_contains('主机')
    text(host_selector, '123112331', 10)

    user_name_selector = By.text_contains('用户名')
    text(user_name_selector, 'qiutian', 10)

    file_selector = By.text('文件(F)')
    touch_by_selector(file_selector, 1, 10)

    manager_selector = By.text_contains('站点管理器')
    touch_by_selector(manager_selector, 1, 10)

    connect_selector = By.text('连接(C)')
    touch_by_selector(connect_selector, 1, 10)

    if exists(By.text('确定(O)'), 4):
        touch_by_selector(By.text('确定(O)'), 1, 4)

    file_list_selector = By.desc_contains('文件名;文件大小').clazz('ListControl')
    scroll_rect = get_property(file_list_selector, 'visibleBounds', 10)
    print(scroll_rect)
    center_x = int((scroll_rect['left'] + scroll_rect['right']) / 2)
    center_y = int((scroll_rect['top'] + scroll_rect['bottom']) / 2)
    swipe(center_x, center_y, center_x, center_y - 500, 200)

    connect_selector = By.text_contains('mypddzzbz')
    touch_by_selector(connect_selector, 1, 10)

    connect_selector = By.text_contains('202503')
    click_by_selector(connect_selector, 1, 10, click_event=ClickEvent.DOUBLE_CLICK)

    connect_selector = By.text_ends_with('.zip')
    click_by_selector(connect_selector, 1, 10, click_event=ClickEvent.RIGHT_CLICK)

    send_keyboard('{Ctrl}V')

    print(snapshot('temp.jpg'))

    time.sleep(5)

    open_url('https://excalidraw.com/')
    time.sleep(2)
    touch_by_selector(By.desc_contains("自由书写"), 1, 10)
    time.sleep(2)
    point_array = [(500, 600), (500, 700), (700, 700)]  # 拖动路径
    steps = 20  # 总步数
    drag_by_points(point_array, steps)
    time.sleep(2)

    menu = By.tag_contains("dropdown")
    menu_rect = get_property(menu, 'visibleBounds', 10)
    center_x = int((menu_rect['left'] + menu_rect['right']) / 2)
    center_y = int((menu_rect['top'] + menu_rect['bottom']) / 2)
    touch(x=center_x, y=center_y)

    print(f"imageControl 数量：{get_selector_count(By.clazz('ImageControl'), 10)}")

    parent_item = get_parents(By.desc_contains('自由书写'), 10)
    children_count = get_children_count(parent_item, 10)
    print(f"parent_item 数量：{children_count}")

    for index in range(0, children_count):
        child_selector = get_child(parent_item, index, 10)
        print(get_text(child_selector, 10))

    print(dump())

    open_url('https://nper.cmbc.com.cn/pweb/static/login.html')

    time.sleep(4)

    user_selector = By.text_contains('登录名/卡号')
    text(user_selector, '12345678', 5)

    password_selector = By.clazz('DataItemControl')
    text(password_selector, '12312313', timeout=4)

    login_selector = By.res('loginButton')
    touch_by_selector(login_selector, 1, timeout=4)

    open_url('https://perbank.abchina.com/EbankSite/ebank/startup?lang=zh_CN&r=078F0A777414EA87181D')

    time.sleep(4)
    user_selector = By.desc_contains('用户名/卡号')
    text(user_selector, '12345678', 5)

    click_by_selector(By.text_contains('输入登录密码'), 1, 10)
    send_keyboard('123111221')

    check_selector = By.desc_contains('验证码')
    text(check_selector, '12312313', timeout=4)

    login_selector = By.text('登 录')
    touch_by_selector(login_selector, 1, timeout=4)

    open_url(
        'https://ebanking1.ccb.com.cn/CCBIS/V6/common/loginNew.jsp?UDC_CUSTOMER_ID=&UDC_CUSTOMER_NAME=&UDC_COOKIE=12cfbcd2d7c889b8d7t3lq8ZFEVAscHqlrbZ1744274027402fiCtbI32MVFHNx1MHICJ63340937178e15540fc9dd9616c63ae6&UDC_SESSION_ID=8YgxubSa2vwqkh376d7035fccb2-20250411134225&exp_id=undefined&random=undefined')

    touch_by_selector(By.tag_contains("login_way_tab"))

    click_by_selector(By.text_contains('用户名/证件号码'), 1, 10)
    send_keyboard('123111221')
    # text(By.text_contains('用户名/证件号码'),'1231211',10)
    click_by_selector(By.text_contains('登录密码'), 1, 10)
    send_keyboard('123111221')

    # text(By.text_contains('登录密码'),'1231211',10)

    touch_by_selector(By.text_contains('登 录'), 1, 10)

    open_url('https://ebsnew.boc.cn/boc15/login.html')

    click_by_selector(By.text_contains('用户名').clazz('EditControl'), 1, 10)
    send_keyboard('123111221')
    # text(By.text_contains('用户名/证件号码'),'1231211',10)
    click_by_selector(By.res("input_div_password_79445"), 1, 10)
    send_keyboard('123111221')

    time.sleep(2)
    time.sleep(10)


if __name__ == '__main__':
    engine_automator.init_automator()

    test()

    engine_automator.stop_automator()
