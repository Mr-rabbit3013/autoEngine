# -*- coding:utf-8 -*-
"""
RPA Engine Client 测试脚本

测试两种远程调用方式:
1. invoke_native_method: 直接调用业务函数
2. TestRemoteObject: 远程对象 + @called_remote_function 装饰器方法

使用方式:
  1. 先启动引擎服务: python rpa_service.py
  2. 再运行本测试: python tests/test_rpa_client_calls.py

WebSocket 连接: ws://127.0.0.1:8765
"""
import json
import sys
import os
import time

# 添加项目路径
_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
_engine_api_dir = os.path.join(_repo_root, "EngineApi")
_engine_core_dir = os.path.join(_repo_root, "EngineCore")
for _p in (_sdk_dir, _engine_api_dir, _engine_core_dir, _repo_root):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

# 导入引擎 API
from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager
from engine_core import finish_script, cloud_rpa_context


# ==========================
# 测试 1: invoke_native_method
# ==========================
def test_invoke_native_method():
    """
    测试 invoke_native_method 直接调用业务函数。

    调用链:
      invoke_native_method ->
      EngineApi facade -> __get_selector() ->
      engine_modules.remote.remote_controller ->
      engine_core remote impl ->
      WebSocket RPC -> 引擎端执行 -> 返回结果
    """
    print("\n" + "=" * 50)
    print("测试 1: invoke_native_method")
    print("=" * 50)

    # 测试调用 agent_module 的业务函数
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='submit_agent_task',
        parameterTypes=['str'],
        params=['帮我打开淘宝'],
    )
    print("submit_agent_task 返回:", result)

    # 测试获取引擎状态
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='get_engine_status',
        parameterTypes=[],
        params=[],
    )
    print("get_engine_status 返回:", result)

    # 测试触发系统反控
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='trigger_sys_reversal',
        parameterTypes=['str', 'str'],
        params=['BUSY', '测试系统反控'],
    )
    print("trigger_sys_reversal 返回:", result)

    # 测试列出任务
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='list_agent_tasks',
        parameterTypes=['str'],
        params=['5'],
    )
    print("list_agent_tasks 返回:", result)

    print("\n✅ invoke_native_method 测试完成")


# ==========================
# 测试 2: TestRemoteObject
# ==========================
class AgentTaskRemoteObject(RemoteObject):
    """
    Agent 任务远程对象。

    对应引擎端的 auto_engine_client.ext_modules.agent_remote_object.AgentRemoteObject
    """

    def __init__(self):
        self.cls_name = 'AgentRemoteObject'
        self.package_name = 'agent_client.agent_remote_object'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def submit_task(self, instruction):
        """提交 Agent 任务"""
        return

    @called_remote_function
    def get_task_status(self, task_id):
        """查询任务状态"""
        return

    @called_remote_function
    def trigger_reversal(self, res_id, text):
        """触发反控"""
        return

    @called_remote_function
    def get_engine_status(self):
        """获取引擎状态"""
        return


def test_remote_object():
    """
    测试 TestRemoteObject (远程对象方法调用)。

    调用链:
      AgentTaskRemoteObject() -> 创建远程对象 ->
      obj.submit_task() -> @called_remote_function 装饰器 ->
      engine_modules.RemoteObject.called_remote_function ->
      WebSocket RPC -> 引擎端执行 -> 返回结果
    """
    print("\n" + "=" * 50)
    print("测试 2: TestRemoteObject")
    print("=" * 50)

    # 创建远程对象实例
    agent_obj = AgentTaskRemoteObject()
    print("创建远程对象成功:", agent_obj.package_name, agent_obj.cls_name)

    # 调用 submit_task 方法
    task_id = agent_obj.submit_task("测试任务：打开百度")
    print("submit_task 返回:", task_id)

    # 短暂等待
    time.sleep(0.5)

    # 调用 get_task_status 方法
    if task_id:
        status = agent_obj.get_task_status(task_id)
        print("get_task_status 返回:", status)

    # 调用 trigger_reversal 方法
    result = agent_obj.trigger_reversal("BUSY", "测试反控")
    print("trigger_reversal 返回:", result)

    # 调用 get_engine_status 方法
    status = agent_obj.get_engine_status()
    print("get_engine_status 返回:", status)

    print("\n✅ TestRemoteObject 测试完成")


# ==========================
# 主函数
# ==========================
def main():
    """主测试流程"""
    print("\n" + "=" * 60)
    print("RPA Engine Client 测试")
    print("=" * 60)
    print("WebSocket: ws://127.0.0.1:8765")
    print("目标设备: robot_target_id")
    print("=" * 60)

    # 启动 WebSocket 连接
    ws_url = os.environ.get("WS_URL", "ws://127.0.0.1:8765")
    target_id = os.environ.get("TARGET_ID", "robot_target_id")

    print(f"\n连接到引擎服务器: {ws_url}")
    print(f"目标设备 ID: {target_id}")

    try:
        # 同步启动引擎客户端（内部启动 WebSocket 线程）
        async_main_with_websocket(
            targetId=target_id,
            ws_url=ws_url
        )

        # 切换到 WebDriver 机器人
        if hasattr(cloud_rpa_context, 'current_devices_id'):
            robot_list = list(client_device_manager.engine_robot_clients.get(
                cloud_rpa_context.current_devices_id, {}).keys())
            for robot_type in robot_list:
                if robot_type.endswith("Webdriver"):
                    client_device_manager.switch_controller_robot(robot_type)
                    print(f"切换到机器人: {robot_type}")
                    break

        # 执行测试
        test_invoke_native_method()
        test_remote_object()

        print("\n" + "=" * 60)
        print("🎉 所有测试完成!")
        print("=" * 60)

    except KeyboardInterrupt:
        print("\n测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 结束脚本（安全调用，失败不影响测试结果）
        try:
            finish_script(json.dumps({
                'SIRIUS': {
                    'completionProgress': 100,
                    'msg': '测试完成',
                    'taskStatus': True
                },
            }))
        except Exception:
            pass


if __name__ == '__main__':
    main()