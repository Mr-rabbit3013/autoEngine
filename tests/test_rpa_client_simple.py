# -*- coding:utf-8 -*-
"""
RPA Engine Client 测试 - 简化版

直接测试 invoke_native_method 和 TestRemoteObject 两种调用方式。
会自动连接引擎服务器。

使用方式:
  1. 先启动引擎服务: python rpa_service.py --no-agent
  2. 再运行本测试: python tests/test_rpa_client_simple.py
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

from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager
from engine_core import cloud_rpa_context


# ==========================
# 连接引擎
# ==========================
def connect_to_engine(ws_url="ws://127.0.0.1:8765", target_id="robot_target_id"):
    """连接到引擎服务器"""
    print(f"\n连接引擎服务器: {ws_url}")
    print(f"目标设备 ID: {target_id}")

    # async_main_with_websocket 是同步函数，启动 WebSocket 线程后返回
    async_main_with_websocket(
        targetId=target_id,
        ws_url=ws_url
    )

    # 等待连接建立
    time.sleep(2)

    # 检查连接状态
    if hasattr(cloud_rpa_context, 'current_devices_id') and cloud_rpa_context.current_devices_id:
        print(f"✅ 已连接，设备 ID: {cloud_rpa_context.current_devices_id}")
    else:
        print("❌ 连接失败")

    # 尝试切换到 WebDriver 机器人
    try:
        if hasattr(cloud_rpa_context, 'current_devices_id'):
            robot_clients = client_device_manager.engine_robot_clients.get(
                cloud_rpa_context.current_devices_id, {})
            for robot_type in robot_clients.keys():
                if "Webdriver" in robot_type or "Automation" in robot_type or "Appium" in robot_type:
                    client_device_manager.switch_controller_robot(robot_type)
                    print(f"✅ 切换到机器人: {robot_type}")
                    break
    except Exception as e:
        print(f"⚠ 切换机器人类型失败: {e}")


# ==========================
# 测试 1: invoke_native_method
# ==========================
def test_native_method():
    """直接调用业务函数"""
    print("\n" + "=" * 50)
    print("测试 1: invoke_native_method")
    print("=" * 50)

    # 1. 提交任务
    print("\n[1] 提交 Agent 任务")
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='submit_agent_task',
        parameterTypes=['str'],
        params=['帮我打开淘宝'],
    )
    print(f"    结果: {result}")

    # 2. 获取引擎状态
    print("\n[2] 获取引擎状态")
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='get_engine_status',
        parameterTypes=[],
        params=[],
    )
    print(f"    结果: {result}")

    # 3. 列出任务
    print("\n[3] 列出最近任务")
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='list_agent_tasks',
        parameterTypes=['str'],
        params=['3'],
    )
    print(f"    结果: {result}")

    # 4. 触发系统反控
    print("\n[4] 触发系统反控")
    result = invoke_native_method(
        className='agent_client.agent_module',
        methodName='trigger_sys_reversal',
        parameterTypes=['str', 'str'],
        params=['BUSY', '测试系统反控'],
    )
    print(f"    结果: {result}")

    print("\n✅ invoke_native_method 测试完成")
    return True


# ==========================
# 测试 2: TestRemoteObject
# ==========================
class AgentRemoteObject(RemoteObject):
    """Agent 远程对象"""

    def __init__(self):
        self.cls_name = 'AgentRemoteObject'
        self.package_name = 'agent_client.agent_remote_object'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def submit_task(self, instruction):
        return

    @called_remote_function
    def get_task_status(self, task_id):
        return

    @called_remote_function
    def trigger_reversal(self, res_id, text):
        return

    @called_remote_function
    def get_engine_status(self):
        return


def test_remote_object():
    """远程对象方法调用"""
    print("\n" + "=" * 50)
    print("测试 2: TestRemoteObject")
    print("=" * 50)

    # 创建远程对象
    print("\n[1] 创建远程对象")
    agent = AgentRemoteObject()
    print(f"    package: {agent.package_name}")
    print(f"    class: {agent.cls_name}")
    print(f"    remote_obj_point: {agent.remote_obj_point}")

    # 调用 submit_task
    print("\n[2] 调用 submit_task 方法")
    task_id = agent.submit_task("测试任务：打开百度")
    print(f"    task_id: {task_id}")
    time.sleep(0.3)

    # 调用 get_task_status
    if task_id:
        print("\n[3] 调用 get_task_status 方法")
        status = agent.get_task_status(task_id)
        print(f"    status: {status}")

    # 调用 trigger_reversal
    print("\n[4] 调用 trigger_reversal 方法")
    result = agent.trigger_reversal("BUSY", "测试反控")
    print(f"    result: {result}")

    # 调用 get_engine_status
    print("\n[5] 调用 get_engine_status 方法")
    status = agent.get_engine_status()
    print(f"    status: {status}")

    print("\n✅ TestRemoteObject 测试完成")
    return True


# ==========================
# 主函数
# ==========================
def main():
    print("\n" + "=" * 60)
    print("RPA Engine Client 测试 (简化版)")
    print("=" * 60)
    print("前置条件: 引擎服务已启动 (python rpa_service.py --no-agent)")
    print("WebSocket: ws://127.0.0.1:8765")
    print("=" * 60)

    # 可通过环境变量配置
    ws_url = os.environ.get("WS_URL", "ws://127.0.0.1:8765")
    target_id = os.environ.get("TARGET_ID", "robot_target_id")

    try:
        # 先连接引擎
        connect_to_engine(ws_url, target_id)

        # 测试 1
        test_native_method()

        # 测试 2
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
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())