# -*- coding:utf-8 -*-
"""
AgentRemoteObject — @called_remote_function 远程对象

远程调用示例 (Client 端):
  class MyAgentObject(RemoteObject):
      def __init__(self):
          self.cls_name = 'AgentRemoteObject'
          self.package_name = 'agent_client.agent_remote_object'
          super().__init__(self.package_name, self.cls_name)

      @called_remote_function
      def submit_task(self, instruction):
          return

  obj = MyAgentObject()
  obj.submit_task("帮我打开淘宝")
"""
import json
from typing import Any, Dict, Optional


class AgentRemoteObject:
    """
    Agent 远程业务对象。

    在引擎端通过 importlib 加载（className='agent_client.agent_remote_object'），
    被 @called_remote_function 装饰的方法由远程 Client 调用。

    __init__ 签名必须兼容 RemoteObject 的 create_new_remote_object / get_remote_instance 调用:
      AgentRemoteObject(package_name, cls_name, is_new_obj, init_func)
    """

    def __init__(self, package_name='', cls_name='', is_new_obj=True, init_func=''):
        self._package_name = package_name
        self._cls_name = cls_name
        self._task_history = []

    # ------------------------------------------------------------------
    # 任务管理
    # ------------------------------------------------------------------
    def submit_task(self, instruction: str) -> str:
        """提交 Agent 任务"""
        from agent_client.agent_module import submit_agent_task
        task_id = submit_agent_task(instruction)
        self._task_history.append({"task_id": task_id, "instruction": instruction})
        return task_id

    def get_task_status(self, task_id: str) -> str:
        """查询任务状态"""
        from agent_client.agent_module import get_task_status
        result = get_task_status(task_id)
        return json.dumps(result, ensure_ascii=False)

    def list_tasks(self, limit: str = "20") -> str:
        """列出最近任务"""
        from agent_client.agent_module import list_agent_tasks
        result = list_agent_tasks(int(limit))
        return json.dumps(result, ensure_ascii=False)

    # ------------------------------------------------------------------
    # 反控操作
    # ------------------------------------------------------------------
    def trigger_sys_reversal(self, res_id: str, text: str) -> str:
        """触发系统级反控回调"""
        from agent_client.agent_module import trigger_sys_reversal
        result = trigger_sys_reversal(res_id, text)
        return json.dumps(result, ensure_ascii=False)

    def trigger_user_reversal(self, res_id: str, text: str) -> str:
        """触发用户级反控事件"""
        from agent_client.agent_module import trigger_user_reversal
        result = trigger_user_reversal(res_id, text)
        return json.dumps(result, ensure_ascii=False)

    def wait_user_reversal(self, timeout_seconds: str = "30.0") -> str:
        """等待用户级反控指令"""
        from agent_client.agent_module import wait_user_reversal
        result = wait_user_reversal(float(timeout_seconds))
        return json.dumps(result, ensure_ascii=False) if result else "null"

    # ------------------------------------------------------------------
    # 状态查询
    # ------------------------------------------------------------------
    def get_engine_status(self) -> str:
        """获取引擎连接状态"""
        from agent_client.agent_module import get_engine_status
        result = get_engine_status()
        return json.dumps(result, ensure_ascii=False)

    # ------------------------------------------------------------------
    # 综合操作: 提交任务并等待反控确认
    # ------------------------------------------------------------------
    def submit_and_wait(self, instruction: str, timeout_seconds: str = "60.0") -> str:
        """提交任务并等待用户反控确认"""
        from agent_client.agent_module import (
            submit_agent_task,
            wait_user_reversal,
            RES_PLANNING_ENSURE,
            RES_PLANNING_REPLAY,
        )
        task_id = submit_agent_task(instruction)
        reversal = wait_user_reversal(float(timeout_seconds))
        result = {
            "task_id": task_id,
            "instruction": instruction,
            "reversal": reversal,
            "confirmed": (
                reversal is not None
                and reversal.get("resId") == RES_PLANNING_ENSURE
            ) if reversal else False,
        }
        return json.dumps(result, ensure_ascii=False)


__all__ = ["AgentRemoteObject"]