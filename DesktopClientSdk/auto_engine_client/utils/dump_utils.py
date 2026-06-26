# -*- coding:utf-8 -*-
# Time:3/9/25 PM9:54
# Author:秋田
# FileName:dump_utils.py
# SoftWare:PyCharm


def extract_attributes(data, keys_to_keep=['text', 'desc', 'resourceID']):
    """
    递归地从字典中提取指定的属性，同时保持原有的层级结构，并去掉值为空字符的键。

    参数:
    data (dict or list): 要处理的字典或列表。
    keys_to_keep (list): 要保留的键名列表。

    返回:
    dict or list: 只包含指定属性的新字典或列表。
    """
    if isinstance(data, dict):
        # 创建一个新的字典来存储结果
        new_dict = {}
        for key, value in data.items():
            if key in keys_to_keep and value != "":
                new_dict[key] = value
            elif isinstance(value, (dict, list)):
                extracted_value = extract_attributes(value, keys_to_keep)
                if extracted_value:
                    new_dict[key] = extracted_value
        return new_dict
    elif isinstance(data, list):
        # 创建一个新的列表来存储结果
        new_list = []
        for item in data:
            extracted_item = extract_attributes(item, keys_to_keep)
            if extracted_item:
                new_list.append(extracted_item)
        return new_list
    else:
        # 如果数据不是字典也不是列表，直接返回
        return None
