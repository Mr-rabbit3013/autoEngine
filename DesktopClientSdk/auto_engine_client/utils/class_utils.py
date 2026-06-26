# -*- coding:utf-8 -*-
# Time:2/8/25 PM4:35
# Author:秋田
# FileName:class_utils.py
# SoftWare:PyCharm

def get_module_and_classname(qualified_name):
    """
    从完全限定的类名中提取模块名和类名。

    参数:
        qualified_name (str): 完全限定的类名，例如 'auto_engine_client.api.by.By'。

    返回:
        tuple: 包含模块名和类名的元组。
    """
    # 检查输入是否为空或无效
    if not qualified_name or '.' not in qualified_name:
        raise ValueError("Invalid qualified name. It should be in the format 'module.submodule.ClassName'.")

    # 分割模块名和类名
    parts = qualified_name.rsplit('.', 1)

    if len(parts) != 2:
        raise ValueError("Invalid qualified name. It should be in the format 'module.submodule.ClassName'.")

    module_name, class_name = parts
    return module_name, class_name
