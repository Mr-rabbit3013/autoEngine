# -*- coding:utf-8 -*-
# Time:3/31/25 AM10:05
# Author:秋田
# FileName:robot_websocket_start.py
# SoftWare:PyCharm
"""
WebSocket 版原生机器人启动脚本（taskToken 启动模式）

参考 robot_start/__main__.py 与 desktop_client/robot_launcher.py，
通过 taskToken + API 获取启动参数，然后使用 WebSocket 通道启动机器人。
"""

import sys
import argparse

# 在导入 logger 之前先解析参数以设置加密选项
_parser = argparse.ArgumentParser(description="启动 WebSocket 原生机器人", add_help=False)
_parser.add_argument(
    "--log_encrypt",
    type=str,
    default="true",
    choices=["true", "false"],
    help="是否启用日志加密（默认: true）",
)
_pre_args, _ = _parser.parse_known_args()

# 设置日志加密开关（在导入 logger 之前）
from auto_engine_client.logger import _initialize_logger

_log_encrypt_enabled = _pre_args.log_encrypt.lower() == "true"
_initialize_logger(encrypt_enabled=_log_encrypt_enabled)

from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_context import CloudEngineContext, logger
from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.activity_robot_model import ActivityRobotModel
from auto_engine_client.models.robot_client_model import RobotClientModel

from auto_engine_client.robot_launcher import (
    NativeRobotConfig,
    validate_task_token,
    validate_api_base_url,
    get_start_params_by_task_token,
    init_browser,
    _force_gc,
    _get_memory_usage_mb,
)
from auto_engine_client.clients.callback.iengine_remote_status_callback import (
    EngineRemoteStatusCallback,
)


class WebSocketTaskStatusCallback(RpaTaskStatusCallback):
    """任务状态回调（WebSocket 通道）"""

    def __init__(self, engine_core: CloudEngineCore):
        self.engine_core = engine_core

    def on_finish_task(self, result: str):
        logger.info("✅ 任务完成")
        if (
            hasattr(self.engine_core, "cloud_engine_context")
            and self.engine_core.cloud_engine_context
        ):
            self.engine_core.destroy_cloud_engine_runtime(self.engine_core.cloud_engine_context)

    def on_start_task(self):
        logger.info("🚀 任务开始")


class WebSocketEngineStatusCallback(EngineRemoteStatusCallback):
    """引擎状态回调（WebSocket 通道）"""

    def __init__(
        self,
        engine_core: CloudEngineCore,
        robot_config: NativeRobotConfig,
        task_callback: WebSocketTaskStatusCallback,
    ):
        self.engine_core = engine_core
        self.robot_config = robot_config
        self.task_callback = task_callback

    def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
        logger.info("✅ 云上执行器注册成功（WebSocket）")
        task_input = "{}"
        self.engine_core.register_task_status_listener(self.task_callback)
        self.engine_core.start_communication_with_cloud(
            self.engine_core.cloud_engine_context, task_input
        )
        self.engine_core.notify_robot_active(self.robot_config.robot_target_id)

    def register_cloud_rpa_failed(self):
        logger.error("❌ 云上执行器注册失败（WebSocket）")

    def on_cloud_process_destroy(self):
        logger.info("🔴 云上执行器已销毁（WebSocket）")


class WebSocketRobotConnectionStatusListener(RobotConnectionStatusListener):
    """机器人连接状态监听器（WebSocket 通道）"""

    def __init__(
        self,
        engine_core: CloudEngineCore,
        robot_config: NativeRobotConfig,
        engine_callback: WebSocketEngineStatusCallback,
    ):
        self.engine_core = engine_core
        self.robot_config = robot_config
        self.engine_callback = engine_callback

    def connect(self, context: CloudEngineContext):
        logger.info("✅ 已连接到 WebSocket 服务器")
        self.engine_core.create_cloud_engine_runtime(
            self.robot_config.config_id, self.engine_callback
        )

        class RobotContext:
            role = "robot"
            device_id = ""

        robot_ctx = RobotContext()
        robot_ctx.device_id = self.robot_config.robot_id

        model = ActivityRobotModel()
        model.init(robot_ctx)

        from_client = (
            f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{self.robot_config.user_client_id}"
        )
        to_client = (
            f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{self.robot_config.auto_mm_target_id}"
        )

        WebSocketCommunicationAdapter.get_instance().publish_message(
            from_client=from_client, to_client=to_client, proto_model=model
        )
        logger.info("📢 已通过 WebSocket 发送机器人活动通知")

    def disconnected(self):
        logger.warning("⚠️  与 WebSocket 服务器断开连接")

    def connect_failed(self, exception: str):
        logger.error(f"❌ WebSocket 连接失败: {exception}")


def _build_cloud_engine_config(
    robot_config: NativeRobotConfig, run_mode_value: str
) -> CloudEngineConfig:
    """构造 CloudEngineConfig（WebSocket 版本）"""
    cfg = CloudEngineConfig()
    cfg.access_key_id = robot_config.access_key_id
    cfg.access_key_secret = ""
    cfg.access_token = robot_config.access_key_secret
    cfg.bucket_name = robot_config.bucket_name
    cfg.device_token = robot_config.robot_id
    cfg.instance_id = robot_config.instance_id
    cfg.oss_endpoint = robot_config.oss_endpoint
    cfg.region_id = robot_config.region_id
    cfg.rpc_share_key = robot_config.rpc_share_key

    server_uri = robot_config.server_uri or ""
    if not (server_uri.startswith("ws://") or server_uri.startswith("wss://")):
        server_uri = f"ws://{server_uri}"
    cfg.server_uri = server_uri

    cfg.run_mode = run_mode_value
    cfg.function_invoker_cls_list = []
    cfg.plugin_loader_path = []
    cfg.is_self_check_off = False
    cfg.verify_sign_enable = True
    return cfg


def _check_memory_usage(stage: str, max_mb: int = 2048):
    """简单内存监控，复用 robot_launcher 的工具函数"""
    try:
        mem_usage = _get_memory_usage_mb()
        logger.info(
            f"💾 [{stage}] 当前内存使用: {mem_usage:.1f}MB / {max_mb}MB "
            f"({mem_usage / max_mb * 100:.1f}%)"
        )
    except Exception as e:
        logger.debug(f"内存检查失败: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="启动 WebSocket 原生机器人")
    # 基本参数（可选，优先以接口返回为准）
    parser.add_argument("--robot_id", type=str, required=False, help="机器人ID")
    parser.add_argument("--user_id", type=str, required=False, help="用户ID")
    parser.add_argument("--user_client_id", type=str, required=False, help="用户客户端ID")

    # 必需参数：通过 taskToken 获取配置
    parser.add_argument("--task_token", type=str, required=True, help="任务令牌（16位字符）")
    parser.add_argument("--api_base_url", type=str, required=True, help="API基础URL")

    # 可选参数
    parser.add_argument(
        "--config_id",
        type=str,
        default="97ab99413570e0887b8474f3aeb6c587",
        help="配置ID（如果接口未返回则使用此默认值）",
    )
    parser.add_argument(
        "--run_mode",
        type=str,
        default="LOCAL",
        help="运行模式（如果接口未返回则使用此默认值）",
    )
    parser.add_argument(
        "--open_site",
        type=str,
        default="",
        help="启动后自动打开的网址，留空则不打开浏览器",
    )
    parser.add_argument(
        "--log_encrypt",
        type=str,
        default="true",
        choices=["true", "false"],
        help="是否启用日志加密（默认: true）",
    )
    parser.add_argument(
        "--fullscreen",
        action="store_true",
        default=False,
        help="浏览器是否以全屏形式展示（默认: False）",
    )

    args = parser.parse_args()

    # 日志加密已经在导入时设置，这里只是获取状态用于显示
    log_encrypt_enabled = args.log_encrypt.lower() == "true"

    # 参数格式验证（在调用接口之前）
    try:
        validate_task_token(args.task_token)
        validate_api_base_url(args.api_base_url)
        logger.info("✅ 参数格式验证通过")
    except ValueError as e:
        logger.error(f"❌ 参数格式验证失败: {str(e)}")
        sys.exit(1)

    # 通过 taskToken 获取启动参数
    logger.info("🔄 使用 taskToken 模式获取启动参数（WebSocket）...")
    try:
        start_params = get_start_params_by_task_token(args.task_token, args.api_base_url)
        logger.info("✅ 成功获取启动参数")
    except Exception as e:
        logger.error(f"❌ 获取启动参数失败: {str(e)}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

    # 从获取到的参数中提取 run_mode 和 config_id（如果接口返回了则使用接口的值）
    run_mode_value = start_params.get("runMode", args.run_mode)
    config_id_value = start_params.get("ConfigId", args.config_id)

    server_uri = start_params.get("serverUri", "")
    instance_id = start_params.get("instanceId", "")

    # 从接口返回的数据中构建配置对象
    robot_config = NativeRobotConfig(
        robot_id=start_params.get("robotId", ""),
        user_id=start_params.get("userId", ""),
        user_client_id=start_params.get("userClientId", ""),
        auto_mm_target_id=start_params.get("autoMmTargetId", ""),
        robot_target_id=start_params.get("robotTargetId", ""),
        access_key_id=start_params.get("accessKeyId", ""),
        access_key_secret=start_params.get("accessToken", ""),
        bucket_name=start_params.get("bucketName", ""),
        instance_id=instance_id,
        oss_endpoint=start_params.get("ossEndpoint", ""),
        region_id=start_params.get("regionId", ""),
        rpc_share_key=start_params.get("rpcShareKey", ""),
        server_uri=server_uri,
        config_id=config_id_value,
    )

    # 验证必需字段
    required_fields = {
        "robot_id": robot_config.robot_id,
        "user_id": robot_config.user_id,
        "user_client_id": robot_config.user_client_id,
        "auto_mm_target_id": robot_config.auto_mm_target_id,
        "robot_target_id": robot_config.robot_target_id,
        "access_key_id": robot_config.access_key_id,
        "access_key_secret": robot_config.access_key_secret,
        "bucket_name": robot_config.bucket_name,
        "instance_id": robot_config.instance_id,
        "server_uri": robot_config.server_uri,
    }

    missing_fields = [key for key, value in required_fields.items() if not value]
    if missing_fields:
        logger.error(f"❌ 接口返回的启动参数缺少必需字段: {', '.join(missing_fields)}")
        sys.exit(1)

    logger.info("=" * 60)
    logger.info("🤖 WebSocket 原生机器人启动中...")
    logger.info(f"   Robot ID: {robot_config.robot_id}")
    logger.info(f"   User ID: {robot_config.user_id}")
    logger.info(f"   User Client ID: {robot_config.user_client_id}")
    logger.info(f"   Robot Target ID: {robot_config.robot_target_id}")
    logger.info(f"   AutoMM Target ID: {robot_config.auto_mm_target_id}")
    logger.info(f"   WebSocket Server: {robot_config.server_uri}")
    logger.info(f"   Access Key ID: {robot_config.access_key_id}")
    logger.info(f"   Bucket Name: {robot_config.bucket_name}")
    logger.info(f"   Instance ID: {robot_config.instance_id}")
    logger.info(f"   OSS Endpoint: {robot_config.oss_endpoint}")
    logger.info(f"   Region ID: {robot_config.region_id}")
    logger.info(f"   RPC Share Key: {robot_config.rpc_share_key}")
    logger.info(f"   Config ID: {robot_config.config_id}")
    logger.info(f"   Run Mode: {run_mode_value}")
    logger.info(f"   Log Encryption: {'Enabled' if log_encrypt_enabled else 'Disabled'}")
    logger.info(f"   Open Site: {args.open_site or '未指定'}")
    logger.info(f"   Fullscreen: {'Enabled' if args.fullscreen else 'Disabled'}")
    logger.info("=" * 60)

    # 分阶段初始化（简化版），参考 RobotLauncher.start
    try:
        _check_memory_usage("启动前")

        logger.info("📋 阶段1: 初始化云引擎配置（WebSocket）...")
        cloud_engine_cfg = _build_cloud_engine_config(robot_config, run_mode_value)
        _force_gc()
        _check_memory_usage("配置初始化后")

        logger.info("🔧 阶段2: 创建引擎核心...")
        engine_core = CloudEngineCore()
        _force_gc()
        _check_memory_usage("引擎核心创建后")

        logger.info("🔗 阶段3: 创建回调链...")
        task_callback = WebSocketTaskStatusCallback(engine_core)
        engine_callback = WebSocketEngineStatusCallback(engine_core, robot_config, task_callback)
        connection_listener = WebSocketRobotConnectionStatusListener(
            engine_core, robot_config, engine_callback
        )
        _force_gc()
        _check_memory_usage("回调链创建后")

        logger.info("📝 阶段4: 注册任务监听器...")
        engine_core.register_task_status_listener(task_callback)
        _force_gc()
        _check_memory_usage("任务监听器注册后")

        # 浏览器延迟初始化
        logger.info("🌐 阶段5: 准备浏览器初始化（延迟加载）...")
        if args.open_site:
            import threading as _threading

            def _delayed_browser_init():
                import time as _time

                _time.sleep(3)
                _check_memory_usage("浏览器初始化前")
                init_browser(args.open_site)
                _check_memory_usage("浏览器初始化后")

            _threading.Thread(target=_delayed_browser_init, daemon=True).start()
        else:
            logger.info("🛈 未指定 open_site 参数，跳过浏览器启动")

        logger.info("🚀 阶段6: 初始化云引擎（WebSocket 通道）...")
        engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=connection_listener)
        _force_gc()
        _check_memory_usage("云引擎初始化后")

        logger.info("🎉 WebSocket 机器人初始化完成，等待任务...")
        engine_core.wait_until_shutdown()
    except Exception as e:
        logger.error(f"❌ WebSocket 机器人启动失败: {str(e)}")
        import traceback

        traceback.print_exc()
        _force_gc()
        sys.exit(1)

