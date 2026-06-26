# -*- coding:utf-8 -*-
# Time:3/18/25 PM3:26
# Author:秋田
# FileName:automator_ext_impl.py
# SoftWare:PyCharm
from auto_engine_client.api.app.automator import dump_tree


def find_dict_by_key_impl(dump_dict: dict, target_keyword):
    results = []
    if dump_dict is None:
        dump_dict = dump_tree()

    def search_recursive(node):
        if isinstance(node, dict):
            # 检查当前层级的value是否含关键词
            for key, value in node.items():
                if isinstance(value, str) and target_keyword in value.replace(" ", ""):
                    results.append(node)
                    break  # 避免重复添加同一节点
            # 递归处理子节点
            for key, value in node.items():
                search_recursive(value)

        elif isinstance(node, list):
            for item in node:
                search_recursive(item)

    search_recursive(dump_dict)
    return results


def search_dict_by_child_has_key_impl(dump_dict: dict, text: str = '', parent=None):
    """
    递归查找字典中子层级是否包含指定的文本。

    :param dump_dict: 输入的字典数据
    :param text: 要查找的文本
    :return: 包含 text 的第一个子节点（字典），或者 None 如果未找到
    """
    if dump_dict is None:
        dump_dict = dump_tree()
    result = []
    for key in dump_dict:
        if isinstance(dump_dict.get(key), str):
            if text in dump_dict.get(key).replace(' ', ''):
                print(dump_dict.get(key))
                result.append(parent)
        elif isinstance(dump_dict.get(key), dict):
            find_result = search_dict_by_child_has_key_impl(dump_dict.get(key), text, dump_dict)
            result.extend(find_result)
        elif isinstance(dump_dict.get(key), list):
            for child_key in dump_dict.get(key):
                find_result = search_dict_by_child_has_key_impl(child_key, text, dump_dict)
                result.extend(find_result)
        else:
            print('')
    return result
