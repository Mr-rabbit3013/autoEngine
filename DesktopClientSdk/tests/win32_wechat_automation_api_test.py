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


def test_send_message():
    start_app('微信', "")

    search_selector = By.text("搜索")

    touch_by_selector(search_selector, 1, 10)

    text(By.text('搜索'), 'AutoEngine小头目')

    time.sleep(2)

    dumps_page = json.dumps(dump_tree(), ensure_ascii=False)

    touch_by_selector(By.text_contains('AutoEngine小头目').index(0))

    touch_by_selector(By.res('chat_input_field'))

    text(By.res('chat_input_field'), '你好AutoEngine')

    touch_by_selector(By.text('发送(S)'))

    time.sleep(2)


def test_add_friends():
    touch_by_selector(By.text('快捷操作'))

    touch_by_selector(By.text('添加朋友'))

    text(By.text_contains('搜索'),
         '188123412333')

    touch_by_selector(By.text('搜索').index(1))

    touch_by_selector(By.text('添加到通讯录'))

    text(By.text_contains('发送添加朋友申请'), '你好我是AutoEngine小蜜蜂')

    text(By.text('修改备注'), 'AutoEngine小头目')

    touch_by_selector(By.text('确定'))

    touch_by_selector(By.text('关闭'))


def test_publish_pyq():
    time.sleep(1)

    touch_by_selector(By.text('朋友圈'))

    touch_by_selector(By.text('发表'))

    touch_by_selector(By.text('图片'))

    touch_by_selector(By.text_contains('.png'))

    touch_by_selector(By.text('打开(O)'))

    text(By.clazz('EditControl'), '测试AutoEngine')

    touch_by_selector(By.text('取消'))

    touch_by_selector(By.text('不保留'))

    touch_by_selector(By.text('关闭'))


if __name__ == '__main__':
    engine_automator.init_automator()

    test_send_message()

    test_add_friends()

    test_publish_pyq()

    engine_automator.stop_automator()
