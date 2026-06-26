# -*- coding:utf-8 -*-
# Time:1/24/25 AM11:08
# Author:秋田
# FileName:channel_health_listener.py
# SoftWare:PyCharm

from abc import ABC, abstractmethod


class ChannelHealthListener(ABC):
    @abstractmethod
    def on_channel_heartbeat_rec(self, message: str):
        """
        当通道心跳消息接收时调用
        :param message: 心跳消息
        """
        pass


# 示例使用
if __name__ == "__main__":
    class MyChannelHealthListener(ChannelHealthListener):
        def on_channel_heartbeat_rec(self, message: str):
            print(f"Received heartbeat message: {message}")


    # 创建一个 MyChannelHealthListener 实例
    listener = MyChannelHealthListener()

    # 调用监听器方法
    listener.on_channel_heartbeat_rec("Heartbeat received")
