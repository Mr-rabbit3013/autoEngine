# -*- coding:utf-8 -*-
# Time:4/17/25 PM3:01
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from typing import Any, Dict, List, Literal, Optional, Union

from engine_core.engine_impl.bridge_client_core import remote_func_decorator


@remote_func_decorator()
def new_tab(url: str) -> bool:
    """
    新建浏览器标签页并打开指定 URL（多 tab 场景请用此接口，而非仅在当前页 open_url）。
    """
    return True


@remote_func_decorator()
def get_cookies() -> List[Dict[str, Any]]:
    return []


@remote_func_decorator()
def request(method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
            url: str,
            data: Optional[Union[Dict[str, Any], str]] = None,
            params: Optional[Dict[str, Any]] = None,
            headers: Optional[Dict[str, str]] = None,
            timeout: Optional[float] = None) -> Dict[str, Any]:
    return {}
