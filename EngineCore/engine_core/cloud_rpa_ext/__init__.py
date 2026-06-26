# -*- coding:utf-8 -*-
# Time:2023/5/31 14:13
# Author:秋田
# FileName:base_utills.py
# SoftWare:PyCharm

from engine_core.cloud_rpa_ext import *
from engine_core.cloud_rpa_ext.cloud_rpa_touch import *
from engine_core.cloud_rpa_ext.cloud_rpa_exists_obj import *
from engine_core.cloud_rpa_ext.cloud_rpa_utils import *

import base64
import io
import os
import json
import tempfile
import oss2

from engine_core.cloud_rpa_ext.rect import Rect
from engine_core.engine_impl.beans.response_type import Response

from engine_core.utils import parse_dump_json_zip


def parse_xml_json(pyCmd: Response) -> dict:
    if pyCmd.data.value is None or pyCmd.data.value == "" or pyCmd.data.value == "null" or len(pyCmd.data.value) == 0:
        return {}
    zip_data = base64.b64decode(pyCmd.data.value)
    memory_file = io.BytesIO(zip_data)
    from engine_core.utils import parse_dump_xml_zip
    return parse_dump_xml_zip(memory_file)


def parse_zip_json(pyCmd: Response) -> dict:
    if pyCmd.data.value is None or pyCmd.data.value == "" or pyCmd.data.value == "null" or len(pyCmd.data.value) == 0:
        return {}
    zip_data = base64.b64decode(pyCmd.data.value)
    memory_file = io.BytesIO(zip_data)
    return parse_dump_json_zip(memory_file)


def oss_to_file(pyCmd: Response) -> str:
    # 阿里云账号AccessKey拥有所有API的访问权限，风险很高。强烈建议您创建并使用RAM账号进行API访问或日常运维，请登录RAM控制台创建RAM账号。
    # todo OSS Config add
    import app_configs as config_key
    auth = oss2.Auth(config_key.oss_ak, config_key.oss_sk)
    # Endpoint以杭州为例，其它Region请按实际情况填写。
    # 填写Bucket名称，例如examplebucket。
    data = pyCmd.data.value
    bucket_name = data.split("/")[2]
    file_key = "/".join(data.split("/")[3:])
    # oss://aligreen-misc-shanghai/outer_upload/1254635336776624/images/5832a478-c148-4456-976f-bea82ebd6fc1
    # url oss://aligreen-misc-shanghai/outer_upload/1254635336776624/images/f1bbbb4c-005f-11ee-a32b-caa4e545b492.jpg
    # oss://engine_android_bridge-chatrpa.oss-cn-shanghai.aliyuncs.com/KSu45sRzfB/ec934723-eb66-4ce4-8006-e6c9f8f959f1
    bucket = oss2.Bucket(auth, 'http://oss-cn-shanghai.aliyuncs.com', bucket_name)

    # 填写Object完整路径，完整路径中不包含Bucket名称，例如testfolder/exampleobject.txt。
    # 下载Object到本地文件，并保存到指定的本地路径D:\\localpath\\examplefile.txt。如果指定的本地文件存在会覆盖，不存在则新建。

    file_path = tempfile.mkdtemp() + "." + data.split(".")[-1]
    bucket.get_object_to_file(file_key, file_path)
    return file_path


def remote_file_to_local(pyCmd: Response) -> str:
    """
    统一远端文件落地：
    1) 若返回值是 ws_file_transfer 描述符(JSON)，则通过 WebSocket 拉取并保存本地；
    2) 若返回值是 file_transfer 描述符(JSON)，且 encoding 为 base64，则解 base64 并保存为本地文件；
    3) 若返回值是 oss://，则回退使用 oss_to_file；
    4) 其他字符串原样返回（兼容历史行为）。
    """
    data = getattr(getattr(pyCmd, "data", None), "value", None)
    if data is None:
        return ""
    if not isinstance(data, str):
        return str(data)
    text = data.strip()
    if not text:
        return ""
    # websocket 描述符优先
    try:
        descriptor = json.loads(text)
        if isinstance(descriptor, dict) and descriptor.get("type") == "ws_file_transfer":
            try:
                from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
                local_path = WebSocketCommunicationAdapter.get_instance().rev_file_from_servers(descriptor)
                if local_path:
                    return local_path
            except Exception:
                # 失败后继续走兼容逻辑
                pass
        # base64 直传落地（无需 websocket/oss）
        if isinstance(descriptor, dict) and descriptor.get("type") == "file_transfer":
            try:
                encoding = str(descriptor.get("encoding", "")).lower()
                file_b64 = descriptor.get("data", "") or ""
                file_name = os.path.basename(descriptor.get("file_name") or "") or "file.bin"

                if encoding == "base64":
                    raw = base64.b64decode(file_b64)
                else:
                    # 兼容：未知编码时直接把 data 当作字节内容写入
                    raw = file_b64.encode("utf-8")

                dir_path = tempfile.mkdtemp()
                local_path = os.path.join(dir_path, file_name)
                with open(local_path, "wb") as f:
                    f.write(raw)
                return local_path
            except Exception:
                # 失败后继续走兼容逻辑
                pass
    except Exception:
        pass
    # OSS 兼容逻辑
    if text.startswith("oss://"):
        return oss_to_file(pyCmd)
    return text


def is_view_in_parent(child_rect: Rect, parent_rect: Rect):
    '''
    矩阵算法，是在某个区域以内
    '''
    from engine_core import is_view_in_parent_impl
    return is_view_in_parent_impl(child_rect, parent_rect)


def get_bounds_to_rects(selector):
    '''
    bounds rect normal rects
    '''
    from engine_core import get_bounds_to_rects_impl

    return get_bounds_to_rects_impl(selector)


def dump_with_times(max_times: int = 3, path="temp.xml"):
    from engine_core import engine_dump_impl
    return engine_dump_impl(max_times, path)


def dump_with_keywords(keywords, path="", time_out: int = 3, ):
    from engine_core import engine_dump_with_keyword_impl
    return engine_dump_with_keyword_impl(keywords, path, time_out)


def find_dict_in_app(dump_dict=None, app_pkgs="", key_text=''):
    if dump_dict is None:
        dump_dict = {}
    from engine_core import find_dict_in_app_impl
    return find_dict_in_app_impl(dump_dict, app_pkgs, key_text)


def find_selector_dict_by_child_has_key(dump_dict: dict = None, text: str = ''):
    '''
    找到子标签包含某个字段的对象
    @dump_dict: dump
    @text : 需要查找的文字
    '''
    from engine_core import search_dict_by_child_has_key_impl
    is_add, result = search_dict_by_child_has_key_impl(dump_dict, text)
    return result


def find_selector_dict_by_key(dump_dict: dict = None, text: str = ''):
    '''
    找到标签包含某个字段的对象
    @dump_dict: dump
    @text : 需要查找的文字
    '''
    if isinstance(dump_dict, dict):
        from engine_core import find_dict_by_key_impl
        return find_dict_by_key_impl(dump_dict, text)
    else:
        from engine_core import find_dict_by_key_impl
        return find_dict_by_key_impl(dump_dict, text)



