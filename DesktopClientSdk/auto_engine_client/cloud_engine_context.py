# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:50
# Author:秋田
# FileName:cloud_engine_context.py
# SoftWare:PyCharm
import pickle
import uuid

# 导入统一的 logger，避免重复初始化
from auto_engine_client.logger import logger


class CloudEngineContext:
    def __init__(self):
        # 链接标识（WebSocket）
        self.communication_type: str = "websocket"
        self.client_id: str = ""
        self.engine_version: str = "1.0.0"
        self.task_payload: str = ""
        self.is_connected: bool = False
        self.script_file_id: str = ""
        self.server_topic: str = ""
        self.client_topic: str = ""
        self.server_trace_id: str = ""
        self.device_token: str = ""
        self.device_id: str = ''
        self.engine_device: str = ""
        self.engine_role = 'robot'
        self.run_mode: str = ''
        self.session_id: str = str(uuid.uuid4()).replace("-", "")
        self.engine_type: str = ""
        self.support_engine_type_list: list = []
        # 可选：mobile / pc，由宿主或子进程在发起通信前写入，供 CloudEngineCore 解析要初始化的引擎
        self.worker_role: str = ""
        self.engine_connect_way: str = ''
        # 使用统一的 logger，不再重复初始化
        self.logger = logger

    def to_bytes(self) -> bytes:
        """将对象序列化为字节流"""
        return pickle.dumps(self)

    @staticmethod
    def from_bytes(data: bytes) -> 'CloudEngineContext':
        """从字节流反序列化为对象"""
        return pickle.loads(data)


cloud_engine_context = CloudEngineContext()
# 导出 logger，保持向后兼容（logger 已经在 auto_engine_client.logger 模块中统一初始化）
# 这样其他模块可以从 cloud_engine_context 导入 logger，但使用的是同一个实例
logger = logger  # 重新导出，确保向后兼容
# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineContext 实例
    context = CloudEngineContext()

    # 设置一些属性
    context.client_id = "client123"
    context.task_payload = "taskPayloadData"
    context.is_connected = True
    context.script_file_id = "scriptFile123"
    context.server_topic = "serverTopic123"
    context.client_topic = "clientTopic123"
    context.server_trace_id = "traceId123"
    context.device_token = "deviceToken123"

    # 序列化对象
    serialized_data = context.to_bytes()
    print(f"Serialized Data: {serialized_data}")

    # 反序列化对象
    deserialized_context = CloudEngineContext.from_bytes(serialized_data)
    print(f"Deserialized Context: {deserialized_context.__dict__}")
