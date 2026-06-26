# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:37
# Author:秋田
# FileName:cloud_engine_config.py
# SoftWare:PyCharm

import pickle
from typing import List, Optional


class CloudEngineConfig:
    def __init__(self):
        # serverUri
        self.server_uri: Optional[str] = None
        # instanceId
        self.instance_id: Optional[str] = None
        # 访问的endpoint地址
        self.oss_endpoint: Optional[str] = None
        # oss bucket
        self.bucket_name: str = "rpa_bucket"
        # accessKeyId
        self.access_key_id: Optional[str] = None
        # accessKeySecret
        self.access_key_secret: Optional[str] = None
        self.access_token: Optional[str] = None
        # oss key
        self.oss_access_key_secret: Optional[str] = None
        self.oss_access_token: Optional[str] = None

        self.sts_server_url: Optional[str] = None
        self.region_id: Optional[str] = None
        self.device_token: Optional[str] = None
        self.user_token: Optional[str] = None
        self.rpc_share_key: Optional[str] = None
        self.verify_sign_enable: bool = False
        self.run_mode: Optional[str] = None
        self.is_self_check_off: bool = False
        self.function_invoker_cls_list: List[str] = []
        self.plugin_loader_path: List[str] = []

    def to_bytes(self) -> bytes:
        """将对象序列化为字节流"""
        return pickle.dumps(self)

    @staticmethod
    def from_bytes(data: bytes) -> 'CloudEngineConfig':
        """从字节流反序列化为对象"""
        return pickle.loads(data)

    def is_verify_sign_enable(self) -> bool:
        return self.verify_sign_enable

    def set_verify_sign_enable(self, verify_sign_enable: bool):
        self.verify_sign_enable = verify_sign_enable


# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineConfig 实例
    config = CloudEngineConfig()

    # 设置一些属性
    config.server_uri = "http://example.com"
    config.instance_id = "instance123"
    config.oss_endpoint = "http://oss.example.com"
    config.access_key_id = "accessKey123"
    config.access_key_secret = "secretKey123"
    config.access_token = "token123"
    config.sts_server_url = "http://sts.example.com"
    config.region_id = "region123"
    config.device_token = "deviceToken123"
    config.rpc_share_key = "rpcShareKey123"
    config.verify_sign_enable = True
    config.run_mode = "production"
    config.is_self_check_off = True
    config.function_invoker_cls_list = ["ClassA", "ClassB"]

    # 序列化对象
    serialized_data = config.to_bytes()
    print(f"Serialized Data: {serialized_data}")

    # 反序列化对象
    deserialized_config = CloudEngineConfig.from_bytes(serialized_data)
    print(f"Deserialized Config: {deserialized_config.__dict__}")
