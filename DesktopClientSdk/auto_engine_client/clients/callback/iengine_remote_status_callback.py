# -*- coding:utf-8 -*-
# Time:1/24/25 AM10:58
# Author:秋田
# FileName:iengine_remote_status_callback.py
# SoftWare:PyCharm
from abc import ABC, abstractmethod

from auto_engine_client.models.robot_client_model import RobotClientModel


class EngineRemoteStatusCallback(ABC):
    @abstractmethod
    def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
        """
        注册 Cloud RPA 完成时调用
        :param robot_client_model: RobotClientModel 对象
        """
        pass

    @abstractmethod
    def register_cloud_rpa_failed(self):
        """
        注册 Cloud RPA 失败时调用
        """
        pass

    @abstractmethod
    def on_cloud_process_destroy(self):
        """
        Cloud 进程销毁时调用
        """
        pass


# 示例使用
if __name__ == "__main__":
    class MyCloudRpaCallback(EngineRemoteStatusCallback):
        def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
            print(f"Register Cloud RPA Complete: {robot_client_model}")

        def register_cloud_rpa_failed(self):
            print("Register Cloud RPA Failed")

        def on_cloud_process_destroy(self):
            print("On Cloud Process Destroy")


    # 创建一个 RobotClientModel 实例
    robot_client_model = RobotClientModel()
    robot_client_model.actionId= '1123113额211'

    # 创建一个 MyCloudRpaCallback 实例
    callback = MyCloudRpaCallback()

    # 调用回调方法
    callback.register_cloud_rpa_complete(robot_client_model)
    callback.register_cloud_rpa_failed()
    callback.on_cloud_process_destroy()
