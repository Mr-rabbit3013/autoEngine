# -*- coding:utf-8 -*-
# Time:3/18/25 PM2:57
# Author:秋田
# FileName:automator_ext_module.py
# SoftWare:PyCharm
import tempfile
from pathlib import Path

from auto_engine_client.utils.zip_utils import to_zip, base64_zip_file


def find_dict_by_child_has_key(text: str = ''):
    '''
    找到子标签包含某个字段的对象
    @dump_dict: dump
    @text : 需要查找的文字
    '''
    from auto_engine_client.drivers.webdriver_impl.automator_ext_impl import search_dict_by_child_has_key_impl
    from auto_engine_client.drivers.webdriver_impl.webdriver_impl import EngineWebdriverClient
    result = []
    for index in range(0, 3):
        result = search_dict_by_child_has_key_impl(dump_dict=None, text=text, parent=None)
        if result is None:
            result = []
        if len(result) > 0:
            break
    EngineWebdriverClient.save_dom_tree(result, 'temp.json')
    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip(['temp.json'], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件
    return base64_string


def find_dict_by_key(text: str):
    from auto_engine_client.drivers.webdriver_impl.automator_ext_impl import find_dict_by_key_impl
    from auto_engine_client.drivers.webdriver_impl.webdriver_impl import EngineWebdriverClient
    from auto_engine_client.api.web.automator import dump_tree
    dump_dict = dump_tree()
    result = []
    for index in range(0, 3):
        result = find_dict_by_key_impl(dump_dict, text)
        if result is None:
            result = []
        if len(result) > 0:
            break
    EngineWebdriverClient.save_dom_tree(result, 'temp.json')
    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip(['temp.json'], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件

    return base64_string


def find_auto_dict_by_child_has_key(text: str = ''):
    '''
    找到子标签包含某个字段的对象
    @dump_dict: dump
    @text : 需要查找的文字
    '''
    from auto_engine_client.drivers.automation_impl.automator_ext_impl import search_dict_by_child_has_key_impl
    from auto_engine_client.drivers.automation_impl.automator_client_impl import EngineAutomatorClient

    result = []
    for index in range(0, 3):
        result = search_dict_by_child_has_key_impl(dump_dict=None, text=text, parent=None)
        if result is None:
            result = []
        if len(result) > 0:
            break
    EngineAutomatorClient.save_dom_tree(result, 'temp.json')
    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip(['temp.json'], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件
    return base64_string


def find_auto_dict_by_key(text: str):
    from auto_engine_client.drivers.automation_impl.automator_ext_impl import find_dict_by_key_impl
    from auto_engine_client.drivers.automation_impl.automator_client_impl import EngineAutomatorClient
    from auto_engine_client.api.app.automator import dump_tree
    dump_dict = dump_tree()
    result = []
    for index in range(0, 3):
        result = find_dict_by_key_impl(dump_dict, text)
        if result is None:
            result = []
        if len(result) > 0:
            break
    EngineAutomatorClient.save_dom_tree(result, 'temp.json')
    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip(['temp.json'], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件

    return base64_string
