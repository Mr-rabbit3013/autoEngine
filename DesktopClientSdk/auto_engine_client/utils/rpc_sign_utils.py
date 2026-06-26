# -*- coding:utf-8 -*-
# Time:1/22/25 PM3:45
# Author:秋田
# FileName:rpc_sign_utils.py
# SoftWare:PyCharm

import json
from collections import OrderedDict
import hashlib
import hmac
import base64


# 假设 SignUtil.get_sign 的实现
def get_sign(key, value_map):
    # 这里只是一个示例实现，你需要根据实际情况替换
    message = json.dumps(value_map, separators=(',', ':'), sort_keys=True)
    signature = hmac.new(key.encode('utf-8'), msg=message.encode('utf-8'), digestmod=hashlib.sha256).digest()
    return base64.b64encode(signature).decode('utf-8')


def replace_json(json_str):
    # 这里只是一个示例实现，你需要根据实际情况替换
    return json_str.replace(" ", "").replace("\n", "")


def sign(key, message_bytes):
    payload = message_bytes.decode('utf-8')
    json_object = json.loads(payload)

    data_json = OrderedDict()
    data = json_object.get("data", {})
    for k, v in sorted(data.items()):
        data_json[k] = str(v)

    value_map = {
        "data": replace_json(json.dumps(data_json)),
        "action": json_object.get("action", "")
    }

    sign = get_sign(key, value_map)
    json_object["sign"] = sign

    return json.dumps(json_object).encode('utf-8')


if __name__ == '__main__':
    # 示例使用
    key = "your_secret_key"
    payload_bytes = b'{"action": "some_action", "data": {"param1": "value1", "param2": "value2"}}'
    signed_payload = sign(key, payload_bytes)
    print(signed_payload)
