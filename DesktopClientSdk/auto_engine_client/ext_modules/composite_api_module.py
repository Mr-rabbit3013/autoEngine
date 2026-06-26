# -*- coding:utf-8 -*-
# Time:1/25/25
# Author:秋田
# FileName:composite_api_module.py
# SoftWare:PyCharm
"""
复合类 API 实现模块
提供复合操作的 API 接口，基于当前引擎实现
"""
from auto_engine_client.api.engine_proxy import send_keyboard


def send_text_by_characters(text: str) -> bool:
    """
    将字符串以字符的形式逐个输出
    
    :param text: 要输出的字符串，例如 "HZD"
    :return: 是否全部发送成功
    """
    if not text:
        return False
    
    success = True
    for char in text:
        result = send_keyboard(char)
        if not result:
            success = False
    
    return success

