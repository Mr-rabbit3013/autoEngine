# -*- coding:utf-8 -*-
# Time:3/31/25 AM10:05
# Author:秋田
# FileName:wy_robot_websocket.py
# SoftWare:PyCharm
"""
WebSocket 服务端版机器人启动脚本（配置写死在代码中，参考 wy_robot_mq.py）
"""
import os
import sys

# 确保能从项目根或 DesktopClientSdk 目录找到 desktop_client
_script_dir = os.path.dirname(os.path.abspath(__file__))
_sdk_dir = os.path.join(_script_dir, "DesktopClientSdk")
if os.path.isdir(_sdk_dir) and _sdk_dir not in sys.path:
    sys.path.insert(0, _sdk_dir)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

import gc
import time

from auto_engine_client.logger import _initialize_logger

_initialize_logger(encrypt_enabled=True)

from auto_engine_client.clients.callback.iengine_remote_status_callback import EngineRemoteStatusCallback
from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_context import CloudEngineContext, logger
from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.activity_robot_model import ActivityRobotModel
from auto_engine_client.models.robot_client_model import RobotClientModel

MSG_WATCH_DOG = 9100012
DEF_WATCH_DOG_MAX_TIME = 100000
MAX_MEMORY_MB = 2048
MEMORY_MONITOR_ENABLED = True


def _get_memory_usage_mb():
    """获取当前进程内存使用量（MB）"""
    try:
        if sys.platform == "linux":
            with open("/proc/self/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1]) / 1024
        elif sys.platform == "darwin":
            import resource

            usage = resource.getrusage(resource.RUSAGE_SELF)
            return usage.ru_maxrss / 1024
        else:
            try:
                import psutil

                process = psutil.Process(os.getpid())
                return process.memory_info().rss / 1024 / 1024
            except ImportError:
                return 0
    except Exception:
        return 0


def _force_gc():
    try:
        collected = gc.collect()
        if collected > 0:
            logger.debug(f"垃圾回收释放了 {collected} 个对象")
    except Exception as e:
        logger.warning(f"垃圾回收失败: {e}")


def _check_memory_usage(stage: str):
    if not MEMORY_MONITOR_ENABLED:
        return
    try:
        mem_usage = _get_memory_usage_mb()
        logger.info(
            f"💾 [{stage}] 当前内存使用: {mem_usage:.1f}MB / {MAX_MEMORY_MB}MB ({mem_usage/MAX_MEMORY_MB*100:.1f}%)"
        )
        if mem_usage > MAX_MEMORY_MB * 0.8:
            logger.warning("⚠️  内存使用率超过80%，触发垃圾回收")
            _force_gc()
            time.sleep(0.2)
        if mem_usage > MAX_MEMORY_MB * 0.95:
            logger.error(f"🚨 内存使用率超过95%！当前: {mem_usage:.1f}MB，可能面临 OOM 风险")
    except Exception as e:
        logger.debug(f"内存检查失败: {e}")


class WyRobotWebSocketConfig(object):
    """WebSocket 服务端配置（写死，参考 wy_robot_mq.py 的 WyRobotConfig）"""
    server_uri = "ws://0.0.0.0:8765"  # 监听地址
    robot_target_id = "robot_target_id"  # 机器人目标 ID
    user_client_id = "user_baec8512_user"  # 用户客户端 ID
    auto_mm_target_id = "AutoMM_0a3100a700ea63a138a4"  # AutoMM 目标 ID
    config_id = "97ab99413570e0887b8474f3aeb6c587"  # 配置 ID
    rpc_share_key = ""  # RPC 共享密钥（可选）


wy_robot_ws_config = WyRobotWebSocketConfig()


if __name__ == "__main__":
    try:
        _check_memory_usage("启动前")

        logger.info("📋 阶段1: 初始化云引擎配置（WebSocket）...")
        cloud_engine_cfg = CloudEngineConfig()
        cloud_engine_cfg.access_key_id = ""
        cloud_engine_cfg.access_key_secret = ""
        cloud_engine_cfg.access_token = ""
        cloud_engine_cfg.bucket_name = ""
        cloud_engine_cfg.device_token = wy_robot_ws_config.robot_target_id
        cloud_engine_cfg.user_token = wy_robot_ws_config.user_client_id
        cloud_engine_cfg.function_invoker_cls_list = []
        cloud_engine_cfg.instance_id = ""
        cloud_engine_cfg.is_self_check_off = False
        cloud_engine_cfg.oss_endpoint = ""
        cloud_engine_cfg.region_id = ""
        cloud_engine_cfg.rpc_share_key = wy_robot_ws_config.rpc_share_key
        cloud_engine_cfg.run_mode = "LOCAL"
        cloud_engine_cfg.server_uri = wy_robot_ws_config.server_uri
        cloud_engine_cfg.verify_sign_enable = bool(wy_robot_ws_config.rpc_share_key)
        _force_gc()
        _check_memory_usage("配置初始化后")
        time.sleep(0.3)

        logger.info("🔧 阶段2: 创建引擎核心...")
        engine_core = CloudEngineCore()
        context = None
        _force_gc()
        _check_memory_usage("引擎核心创建后")
        time.sleep(0.3)

        logger.info("🔗 阶段3: 定义回调类...")

        class ITaskStatusCallback(RpaTaskStatusCallback):
            def on_finish_task(self, result: str):
                logger.info("结束任务")
                engine_core.destroy_cloud_engine_runtime(context)

            def on_start_task(self):
                logger.info("开始任务")

        class EngineStatusCallback(EngineRemoteStatusCallback):
            def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
                logger.info("云上执行器注册开始（WebSocket）")
                task_input = "{}"
                engine_core.register_task_status_listener(ITaskStatusCallback())
                engine_core.start_communication_with_cloud(engine_core.cloud_engine_context, task_input)
                engine_core.notify_robot_active(wy_robot_ws_config.robot_target_id)

            def register_cloud_rpa_failed(self):
                logger.error("云上执行器创建失败")

            def on_cloud_process_destroy(self):
                logger.info("云上执行器已经销毁")

        class MyRobotConnectionStatusListener(RobotConnectionStatusListener):
            def connect(self, context: CloudEngineContext):
                logger.info("已连接到 WebSocket 服务器")
                engine_core.create_cloud_engine_runtime(wy_robot_ws_config.config_id, EngineStatusCallback())

                class RobotId:
                    role = "robot"
                    device_id = ""

                robot_context = RobotId()
                robot_context.device_id = wy_robot_ws_config.robot_target_id
                model = ActivityRobotModel()
                model.init(robot_context)
                WebSocketCommunicationAdapter.get_instance().publish_message(
                    from_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{wy_robot_ws_config.user_client_id}",
                    to_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{wy_robot_ws_config.auto_mm_target_id}",
                    proto_model=model,
                )
                logger.info("📢 已通过 WebSocket 发送机器人活动通知")

            def disconnected(self):
                logger.warning("与 WebSocket 服务器断开连接")

            def connect_failed(self, exception: str):
                logger.error(f"WebSocket 连接失败: {exception}")

        _force_gc()
        _check_memory_usage("回调类定义后")
        time.sleep(0.3)

        logger.info("🚀 阶段4: 初始化云引擎（WebSocket 通道）...")
        callback = MyRobotConnectionStatusListener()
        engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=callback)
        _force_gc()
        _check_memory_usage("云引擎初始化后")
        time.sleep(0.3)

        logger.info("📝 阶段5: 注册任务监听器...")
        engine_core.register_task_status_listener(ITaskStatusCallback())
        _force_gc()
        _check_memory_usage("任务监听器注册后")

        logger.info("🎉 WebSocket 机器人初始化完成，等待任务...")
        _check_memory_usage("启动完成")
        # 主线程保活：阻塞直到收到退出信号
        engine_core.wait_until_shutdown()
    except MemoryError as e:
        logger.error(f"❌ 内存不足，机器人初始化失败: {str(e)}")
        _force_gc()
        _check_memory_usage("内存错误后")
        raise
    except Exception as e:
        logger.error(f"❌ 机器人初始化失败: {str(e)}")
        import traceback

        traceback.print_exc()
        _force_gc()
        raise
