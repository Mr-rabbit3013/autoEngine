# -*- coding:utf-8 -*-
# Time:1/24/25 AM9:50
# Author:秋田
# FileName:robot_task_status_listener.py
# SoftWare:PyCharm


from abc import ABC, abstractmethod


class RpaTaskStatusCallback(ABC):
    @abstractmethod
    def on_finish_task(self, result: str):
        """
        任务完成时调用
        :param result: 任务结果
        """
        pass

    @abstractmethod
    def on_start_task(self):
        """
        任务开始时调用
        """
        pass


# 示例使用
if __name__ == "__main__":
    class MyRpaTaskStatusCallback(RpaTaskStatusCallback):
        def on_finish_task(self, result: str):
            print(f"Task finished with result: {result}")

        def on_start_task(self):
            print("Task started")


    # 创建一个 MyRpaTaskStatusCallback 实例
    callback = MyRpaTaskStatusCallback()

    # 调用回调方法
    callback.on_start_task()
    callback.on_finish_task("Task completed successfully")
