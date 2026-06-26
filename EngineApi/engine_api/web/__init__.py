# -*- coding:utf-8 -*-
# Time:4/17/25 PM3:01
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from typing import Any, Dict, List, Literal, Optional, Union

from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


def __get_selector():
    if hasattr(cloud_rpa_context, 'engine_current_client') is False:
        raise ValueError('webdriver engine value error')
    if hasattr(cloud_rpa_context, 'current_devices_id') is False:
        raise ValueError('webdriver engine value error')
    if hasattr(cloud_rpa_context, 'engine_client') is False:
        raise ValueError('webdriver engine value error')

    from engine_core.client_devices_manager import client_device_manager
    engine_context = client_device_manager.get_current_engine_context()
    if engine_context == None:
        raise ValueError('webdriver engine value error')
    else:
        if hasattr(engine_context, 'engine_modules'):
            engine_modules = engine_context.engine_modules
            if hasattr(engine_modules, "web"):
                return engine_modules.web
            else:
                raise ValueError('webdriver engine value error')
        else:
            raise ValueError('webdriver engine value error')


def new_tab(url: str) -> bool:
    """
    新建浏览器标签页并打开指定 URL（多 tab 场景请用此接口，而非仅在当前页 open_url）。
    """
    return __get_selector().new_tab(url=url)


def get_cookies() -> List[Dict[str, Any]]:
    return __get_selector().get_cookies()


def request(method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
            url: str,
            data: Optional[Union[Dict[str, Any], str]] = None,
            params: Optional[Dict[str, Any]] = None,
            headers: Optional[Dict[str, str]] = None,
            timeout: Optional[float] = None) -> Dict[str, Any]:
    return __get_selector().request(
        method=method,
        url=url,
        data=data,
        params=params,
        headers=headers,
        timeout=timeout,
    )
