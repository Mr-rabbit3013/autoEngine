# -*- coding:utf-8 -*-
# Time:4/29/25 PM4:52
# Author:秋田
# FileName:agent_plugin_event_manager.py
# SoftWare:PyCharm
class AgentNotifyManager:
    DEF_NOTIFY_EVENT_PLUGIN = 'AgentPlugin'

    def __init__(self):
        """
        初始化事件管理器。
        使用一个字典来存储事件名称与回调函数的映射。
        """
        self._listeners = {}

    def register_listener(self, event_name, callback):
        """
        注册事件监听器。

        :param event_name: 事件名称（字符串）。
        :param callback: 回调函数，当事件触发时会被调用。
        """
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        self._listeners[event_name].append(callback)

    def unregister_listener(self, event_name, callback):
        """
        注销事件监听器。

        :param event_name: 事件名称（字符串）。
        :param callback: 要移除的回调函数。
        """
        if event_name in self._listeners:
            self._listeners[event_name] = [
                cb for cb in self._listeners[event_name] if cb != callback
            ]
            # 如果事件没有监听器了，清理该事件
            if not self._listeners[event_name]:
                del self._listeners[event_name]

    def notify(self, event_name, *args, **kwargs):
        """
        触发事件并通知所有注册的监听器。

        :param event_name: 事件名称（字符串）。
        :param args: 传递给回调函数的位置参数。
        :param kwargs: 传递给回调函数的关键字参数。
        """
        if event_name in self._listeners:
            for callback in self._listeners[event_name]:
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    print(f"Error in callback for event '{event_name}': {e}")

    def notify_agent_plugin(self, *args, **kwargs):
        self.notify(self.DEF_NOTIFY_EVENT_PLUGIN, *args, **kwargs)

    def clear_all_listeners(self):
        """
        清除所有事件监听器。
        """
        self._listeners.clear()


agent_notify_manager = AgentNotifyManager()

# 示例：如何使用 AgentNotifyManager 类
if __name__ == "__main__":
    # 创建事件管理器实例

    class NotifyManager(object):
        # 定义一些回调函数
        def on_task_completed(Self, result, result_dict):
            print(f"Task completed with result: {result},{result_dict}")

        def on_error_occurred(Self, error_message):
            print(f"Error occurred: {error_message}")


    notify_manager = NotifyManager()
    # 注册事件监听器
    agent_notify_manager.register_listener("task_completed", notify_manager.on_task_completed)
    agent_notify_manager.register_listener("error_occurred", notify_manager.on_error_occurred)

    # 模拟任务执行过程
    try:
        # 假设任务成功完成
        task_result = "Success"
        agent_notify_manager.notify("task_completed", result_dict='dce', result='abc')

        # 假设任务失败
        raise ValueError("Something went wrong!")
    except Exception as e:
        agent_notify_manager.notify("error_occurred", str(e))

    # 注销某个监听器
    agent_notify_manager.unregister_listener("task_completed", notify_manager.on_task_completed)

    # 再次触发事件，验证监听器是否被移除
    agent_notify_manager.notify("task_completed", "This should not be printed")
