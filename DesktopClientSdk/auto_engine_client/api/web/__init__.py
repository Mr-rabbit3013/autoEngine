# -*- coding:utf-8 -*-
# Time:4/3/25 PM4:26
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from typing import Literal, Dict, Any

from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver


def new_tab(url: str) -> bool:
    """
    新建浏览器标签页并打开指定 URL（多 tab 场景请用此接口，而非仅在当前页 open_url）。
    """
    return engine_webdriver.new_tab(url)


def get_cookies():
    return engine_webdriver.get_cookies()


def request(method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
            url: str,
            **kwargs) -> Dict[str, Any]:
    return engine_webdriver.request(method, url, **kwargs)
