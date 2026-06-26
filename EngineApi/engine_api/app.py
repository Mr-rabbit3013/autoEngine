# -*- coding:utf-8 -*-
# Time:2/5/25 PM1:55
# Author:秋田
# FileName:app.py
# SoftWare:PyCharm
from app_configs import *


def connect_robot(target_id='', connect_way='mqtt'):
    """
        连接到指定的机器人设备。

        参数:
            target_id (str, optional): 目标机器人的唯一标识符。默认为空字符串。
            connect_way (str, optional): 连接方式，支持 'mqtt' 和其他可能的方式。默认为 'mqtt'。

        返回:
            engine_context

        异常:
            ValueError: 如果 `target_id` 为空或 `connect_way` 不支持时抛出。

        示例:
            >>> connect_robot(target_id='robot123', connect_way='mqtt')
            >>> connect_robot(target_id='robot456', connect_way='tcp')

        备注:
            - 当 `target_id` 为空时，函数会尝试连接到默认的机器人设备。
            - 目前支持的连接方式包括 'mqtt'，未来可能会增加更多方式。
        """
    # todo: 实现连接逻辑
    if not target_id:
        raise ValueError("Target ID cannot be empty")
    if connect_way not in ['mqtt']:
        raise ValueError(f"Unsupported connection way: {connect_way}")
    from engine_core.app import async_main_with_mqtt
    async_main_with_mqtt(targetId=target_id, ak=access_key_id, sk=access_key_secret, instance_id=instance_id,
                         rpc_signed=rpc_share_key)
    return
