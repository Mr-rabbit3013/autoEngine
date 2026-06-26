# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
import hashlib


def generate_plugin_code_hash(plugin_code):
    """
    生成插件代码的哈希值（只保留字母部分）

    Args:
        plugin_code (str): 插件代码

    Returns:
        str: 哈希值的字母部分
    """
    # 计算MD5哈希
    hash_object = hashlib.md5(plugin_code.encode())
    hash_hex = hash_object.hexdigest()

    # 只保留字母部分
    alpha_hash = ''.join(char for char in hash_hex if char.isalpha())

    return alpha_hash[:16]  # 返回前16个字母字符
