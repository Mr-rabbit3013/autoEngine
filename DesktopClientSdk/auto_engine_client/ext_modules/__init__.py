# -*- coding:utf-8 -*-
# Time:2/25/25 AM10:12
# Author:秋田
# FileName:__init__.py
# SoftWare:PyCharm

from auto_engine_client.ext_modules import (
    app_utils_model,
    automator_ext_module,
    automator_model,
    composite_api_module,
    data_collector_module,
    pyperclip_model,
    request_model,
    text_utils_module,
)
from auto_engine_client.ext_modules.app_utils_model import AppUtils
from auto_engine_client.ext_modules.automator_ext_module import (
    find_auto_dict_by_child_has_key,
    find_auto_dict_by_key,
    find_dict_by_child_has_key,
    find_dict_by_key,
)
from auto_engine_client.ext_modules.automator_model import DumpTools
from auto_engine_client.ext_modules.composite_api_module import send_text_by_characters
from auto_engine_client.ext_modules.data_collector_module import (
    collect_multiple_fields_to_csv,
    collect_node_data_to_csv,
    collect_node_data_to_dict,
)
from auto_engine_client.ext_modules.pyperclip_model import ClipboardHandler
from auto_engine_client.ext_modules.request_model import send_get_request, send_post_request
from auto_engine_client.ext_modules.text_utils_module import (
    compress_text_files_to_tar,
    get_default_save_folder,
    save_dump_and_ocr_text,
)

__all__ = [
    # submodules
    "app_utils_model",
    "automator_ext_module",
    "automator_model",
    "composite_api_module",
    "data_collector_module",
    "pyperclip_model",
    "request_model",
    "text_utils_module",
    # symbols
    "save_dump_and_ocr_text",
    "compress_text_files_to_tar",
    "get_default_save_folder",
    "send_text_by_characters",
    "collect_node_data_to_csv",
    "collect_node_data_to_dict",
    "collect_multiple_fields_to_csv",
    "find_dict_by_child_has_key",
    "find_dict_by_key",
    "find_auto_dict_by_child_has_key",
    "find_auto_dict_by_key",
    "send_get_request",
    "send_post_request",
    "DumpTools",
    "ClipboardHandler",
    "AppUtils",
]
