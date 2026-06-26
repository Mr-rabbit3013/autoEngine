# -*- coding:utf-8 -*-
"""
ReversalControlRemoteObject — @called_remote_function 远程对象

遵循 CardCounterRemoteObject 模式，所有方法可被 @called_remote_function 调用。

远程调用示例 (Client 端):
  class MyReversalControl(RemoteObject):
      def __init__(self):
          self.cls_name = 'ReversalControlRemoteObject'
          self.package_name = 'rpa_service_app.reversal_control.reversal_remote_object'
          super().__init__(self.package_name, self.cls_name)

      @called_remote_function
      def get_status(self): return

      @called_remote_function
      def list_res_ids(self): return

  obj = MyReversalControl()
  obj.get_status()
  obj.list_res_ids()
"""
import json
from typing import Any


class ReversalControlRemoteObject:
    """反控远程业务对象

    __init__ 签名兼容 RemoteObject:
      ReversalControlRemoteObject(package_name, cls_name, is_new_obj, init_func)
    """

    def __init__(self, package_name: str = '', cls_name: str = '', is_new_obj: bool = True, init_func: str = ''):
        self._package_name = package_name
        self._cls_name = cls_name

    # ------------------------------------------------------------------
    # 状态查询
    # ------------------------------------------------------------------
    def get_status(self) -> str:
        """获取当前反控处理器状态"""
        from rpa_service_app.reversal_control.reversal_module import get_reversal_status
        return get_reversal_status()

    def list_res_ids(self) -> str:
        """列出所有已知 resId 及其含义"""
        from rpa_service_app.reversal_control.reversal_module import list_known_res_ids
        return list_known_res_ids()

    # ------------------------------------------------------------------
    # Handler 注册查询
    # ------------------------------------------------------------------
    def get_sys_handler(self, res_id: str) -> str:
        """查看系统级已注册的 handler 信息"""
        from rpa_service_app.reversal_control.reversal_module import register_sys_handler
        return register_sys_handler(res_id)

    def get_user_handler(self, res_id: str) -> str:
        """查看用户级已注册的 handler 信息"""
        from rpa_service_app.reversal_control.reversal_module import register_user_handler
        return register_user_handler(res_id)


__all__ = ["ReversalControlRemoteObject"]