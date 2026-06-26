# -*- coding:utf-8 -*-
# Time:1/24/25 AM10:43
# Author:秋田
# FileName:client_callback.py
# SoftWare:PyCharm
from auto_engine_client.clients.callback.iengine_remote_status_callback import EngineRemoteStatusCallback
from auto_engine_client.cloud_engine_context import CloudEngineContext
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_execute_listener import RobotExecuteListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.robot_client_model import RobotClientModel


class ClientCallback(object):

    def __init__(self):
        self.robot_channel_status_listener: RobotConnectionStatusListener = None
        self.robot_execute_listener: RobotExecuteListener = None
        self.robot_task_status_listener: RpaTaskStatusCallback = None
        self.engine_remote_status_callback: EngineRemoteStatusCallback = None

    def connect(self, context: CloudEngineContext):
        """
        链接状态变化，与Cloud RPA运行时
        :param context: CloudRpaContext 对象
        """
        pass

    def disconnected(self):
        """
        与服务断开连接，长连接
        """
        pass

    def connect_failed(self, exception: str):
        """
        连接失败
        :param exception: 异常信息
        """
        pass

    def on_show_user_message(self, message: str):

        pass

    def will_done_action(self, proto_json: str):
        """
        需要执行某个动作
        :param proto_json: 动作的 JSON 字符串
        """
        pass

    def on_robot_self_check(self):
        """
        开始自检
        """
        pass

    def on_execute_error(self, error_code: int, error_msg: str):
        """
        执行错误
        :param error_code: 错误码
        :param error_msg: 错误信息
        """
        pass

    def on_finish_task(self, result: str):
        """
        任务完成时调用
        :param result: 任务结果
        """
        pass

    def on_start_task(self):
        """
        任务开始时调用
        """
        pass

    def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
        """
        注册 Cloud RPA 完成时调用
        :param robot_client_model: RobotClientModel 对象
        """
        pass

    def register_cloud_rpa_failed(self):
        """
        注册 Cloud RPA 失败时调用
        """
        pass

    def on_cloud_process_destroy(self):
        """
        Cloud 进程销毁时调用
        """
        pass


if __name__ == '__main__':
    pass
