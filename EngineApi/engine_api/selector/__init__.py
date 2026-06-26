# -*- coding:utf-8 -*-
# Time:2/5/25 PM1:54
# Author:秋田
# FileName:message_subject_manager.py
# SoftWare:PyCharm
from engine_api.selector.selector import BySelector


def selector_dict_to_selector(keys: dict):
    if not isinstance(keys, dict):
        raise TypeError("The 'keys' parameter must be a dictionary.")

    selector_temp = BySelector()
    func_map = {
        'id': 'res',
        'text': 'text',
        'desc': 'desc',
        'class': 'clazz',
        'xpath': 'xpath',
        'tag': 'tag',
        'index': 'index',
        'tagContains': 'tag_contains',
        'tagStartsWith': 'tag_starts_with',
        'tagEndsWith': 'text_ends_with',
        'descContains': 'desc_contains',
        'descStartsWith': 'desc_starts_with',
        'descEndsWith': 'desc_ends_with',
        'textContains': 'text_contains',
        'textStartsWith': 'text_starts_with',
        'textEndsWith': 'text_ends_with',
    }
    if not keys:
        print("Empty dictionary provided. No selectors will be applied.")
        return selector_temp
    for key, value in keys.items():
        try:
            if key in func_map:
                method_name = func_map[key]
            else:
                method_name = key
            if hasattr(selector_temp, method_name):
                selector_temp = getattr(selector_temp, method_name)(value)
            else:
                print(f"Invalid selector method '{key}'. Skipping.")
        except Exception as e:
            print(f"Error applying selector for key '{key}': {e}")
            continue

    return selector_temp
