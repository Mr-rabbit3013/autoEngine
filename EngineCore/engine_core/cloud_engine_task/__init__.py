# -*- coding:utf-8 -*-
# Time:3/17/25 PM3:44
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm


def get_payload():
    """
    获取payload
    """
    from engine_core.engine_impl.bridge_client_core import get_payload
    return get_payload()


def finish_script(data: str) -> str:
    from engine_core.engine_impl.bridge_client_core import finish_script
    return finish_script(data)
