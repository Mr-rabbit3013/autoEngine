# -*- coding:utf-8 -*-
# Time:3/31/25 AM10:05
# Author:秋田
# FileName:native_robot.py
# SoftWare:PyCharm
"""
原生机器人入口脚本
使用Token认证模式，从命令行参数获取所有配置
"""
import os
import sys
import argparse
import time
import threading

# 在导入 logger 之前先解析参数以设置加密选项
_parser = argparse.ArgumentParser(description='启动原生机器人', add_help=False)
_parser.add_argument('--log_encrypt', type=str, default='true', choices=['true', 'false'], 
                   help='是否启用日志加密（默认: true）')
_pre_args, _ = _parser.parse_known_args()

# 设置日志加密开关（在导入 logger 之前）
from auto_engine_client.logger import _initialize_logger
_log_encrypt_enabled = _pre_args.log_encrypt.lower() == 'true'
_initialize_logger(encrypt_enabled=_log_encrypt_enabled)

# 现在可以安全导入其他模块
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.models.activity_robot_model import ActivityRobotModel

from auto_engine_client.clients.callback.iengine_remote_status_callback import EngineRemoteStatusCallback
from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_context import CloudEngineContext, logger
from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.robot_client_model import RobotClientModel
from auto_engine_client.api.web.automator import open_url
from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver

MSG_WATCH_DOG = 9100012
DEF_WATCH_DOG_MAX_TIME = 100000


class NativeRobotConfig(object):
    """原生机器人配置类（从命令行参数初始化）"""
    
    def __init__(self, **kwargs):
        # 基本信息
        self.robot_id = kwargs.get('robot_id')
        self.user_id = kwargs.get('user_id')
        self.user_client_id = kwargs.get('user_client_id')
        
        # 通信ID
        self.auto_mm_target_id = kwargs.get('auto_mm_target_id')
        self.robot_target_id = kwargs.get('robot_target_id')
        
        # 通信配置（WebSocket）
        self.access_key_id = kwargs.get('access_key_id')
        self.access_key_secret = kwargs.get('access_key_secret')
        self.bucket_name = kwargs.get('bucket_name')
        self.instance_id = kwargs.get('instance_id')
        self.oss_endpoint = kwargs.get('oss_endpoint')
        self.region_id = kwargs.get('region_id')
        self.rpc_share_key = kwargs.get('rpc_share_key')
        self.server_uri = kwargs.get('server_uri')
        
        # Token认证
        self.device_token = kwargs.get('device_token', self.robot_id)
        self.user_token = kwargs.get('user_token', self.user_client_id)
        
        # 可选配置
        self.config_id = kwargs.get('config_id', '97ab99413570e0887b8474f3aeb6c587')


def init_browser(target_url: str):
    """初始化浏览器并打开指定网页"""
    if not target_url:
        return
    try:
        logger.info("🌐 正在初始化Chrome浏览器...")
        engine_webdriver.init_webdriver()
        time.sleep(2)  # 等待浏览器初始化完成

        logger.info(f"🌐 正在打开网页 {target_url}")
        open_url(target_url)
        logger.info("✅ 浏览器初始化完成，已打开指定网页")
    except Exception as e:
        logger.error(f"❌ 浏览器初始化失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='启动原生机器人')
    
    # 基本参数
    parser.add_argument('--robot_id', type=str, required=True, help='机器人ID')
    parser.add_argument('--user_id', type=str, required=True, help='用户ID')
    parser.add_argument('--user_client_id', type=str, required=True, help='用户客户端ID')
    
    # 通信ID
    parser.add_argument('--auto_mm_target_id', type=str, required=True, help='AutoMM目标ID')
    parser.add_argument('--robot_target_id', type=str, required=True, help='机器人目标ID')
    
    # 通信配置
    parser.add_argument('--access_key_id', type=str, required=True, help='Access Key ID')
    parser.add_argument('--access_token', type=str, required=True, help='Access Token')
    parser.add_argument('--bucket_name', type=str, required=True, help='OSS桶名称')
    parser.add_argument('--instance_id', type=str, required=True, help='实例ID')
    parser.add_argument('--oss_endpoint', type=str, required=True, help='OSS端点')
    parser.add_argument('--region_id', type=str, required=True, help='区域ID')
    parser.add_argument('--rpc_share_key', type=str, required=True, help='RPC共享密钥')
    parser.add_argument('--server_uri', type=str, required=True, help='服务器URI（WebSocket，ws:// 或 wss://）')
    
    # 可选参数
    parser.add_argument('--config_id', type=str, default='97ab99413570e0887b8474f3aeb6c587', help='配置ID')
    parser.add_argument('--run_mode', type=str, default='LOCAL', help='运行模式')
    parser.add_argument('--open_site', type=str, default='', help='启动后自动打开的网址，留空则不打开浏览器')
    parser.add_argument('--log_encrypt', type=str, default='true', choices=['true', 'false'],
                       help='是否启用日志加密（默认: true）')
    parser.add_argument('--connect_type', type=str, default='websocket', choices=['websocket'],
                       help='通信类型: websocket')
    
    args = parser.parse_args()
    
    # 日志加密已经在导入时设置，这里只是获取状态用于显示
    log_encrypt_enabled = args.log_encrypt.lower() == 'true'
    connect_type = args.connect_type.lower()
    
    robot_config = NativeRobotConfig(
        robot_id=args.robot_id,
        user_id=args.user_id,
        user_client_id=args.user_client_id,
        auto_mm_target_id=args.auto_mm_target_id,
        robot_target_id=args.robot_target_id,
        access_key_id=args.access_key_id,
        access_key_secret=args.access_token,
        bucket_name=args.bucket_name,
        instance_id=args.instance_id,
        oss_endpoint=args.oss_endpoint,
        region_id=args.region_id,
        rpc_share_key=args.rpc_share_key,
        server_uri=args.server_uri,
        config_id=args.config_id
    )
    
    logger.info("="*60)
    logger.info(f"🤖 原生机器人启动中...")
    logger.info(f"   Robot ID: {robot_config.robot_id}")
    logger.info(f"   User ID: {robot_config.user_id}")
    logger.info(f"   User Client ID: {robot_config.user_client_id}")
    logger.info(f"   Robot Target ID: {robot_config.robot_target_id}")
    logger.info(f"   AutoMM Target ID: {robot_config.auto_mm_target_id}")
    logger.info(f"   Connect Type: {connect_type}")
    logger.info(f"   Server URI: {robot_config.server_uri}")
    logger.info(f"   Access Key ID: {robot_config.access_key_id}")
    logger.info(f"   Access Key Secret: {robot_config.access_key_secret}")
    logger.info(f"   Bucket Name: {robot_config.bucket_name}")
    logger.info(f"   Instance ID: {robot_config.instance_id}")
    logger.info(f"   OSS Endpoint: {robot_config.oss_endpoint}")
    logger.info(f"   Region ID: {robot_config.region_id}")
    logger.info(f"   RPC Share Key: {robot_config.rpc_share_key}")
    logger.info(f"   Config ID: {robot_config.config_id}")
    logger.info(f"   Run Mode: {args.run_mode}")
    logger.info(f"   Log Encryption: {'Enabled' if log_encrypt_enabled else 'Disabled'}")
    logger.info(f"   Open Site: {args.open_site or '未指定'}")
    logger.info("="*60)

    # 根据参数决定是否打开浏览器
    if args.open_site:
        threading.Thread(target=init_browser, args=(args.open_site,), daemon=True).start()
    else:
        logger.info("🛈 未指定 open_site 参数，跳过浏览器启动")

    cloud_engine_cfg = CloudEngineConfig()
    # 使用AK/SK认证
    cloud_engine_cfg.access_key_id = robot_config.access_key_id
    cloud_engine_cfg.access_token = robot_config.access_key_secret
    cloud_engine_cfg.bucket_name = robot_config.bucket_name
    cloud_engine_cfg.device_token = robot_config.robot_id
    cloud_engine_cfg.instance_id = robot_config.instance_id
    cloud_engine_cfg.oss_endpoint = robot_config.oss_endpoint
    cloud_engine_cfg.region_id = robot_config.region_id
    cloud_engine_cfg.rpc_share_key = robot_config.rpc_share_key

    # WebSocket：若未携带 ws:// / wss:// 则自动补全
    server_uri = robot_config.server_uri
    if not (server_uri.startswith('ws://') or server_uri.startswith('wss://')):
        server_uri = f"ws://{server_uri}"
    cloud_engine_cfg.server_uri = server_uri

    cloud_engine_cfg.run_mode = args.run_mode
    cloud_engine_cfg.function_invoker_cls_list = []
    cloud_engine_cfg.is_self_check_off = False
    cloud_engine_cfg.verify_sign_enable = True
    
    engine_core = CloudEngineCore()
    context = None

    class ITaskStatusCallback(RpaTaskStatusCallback):
        def on_finish_task(self, result: str):
            logger.info('✅ 任务完成')
            engine_core.destroy_cloud_engine_runtime(context)

        def on_start_task(self):
            logger.info('🚀 任务开始')

    class EngineStatusCallback(EngineRemoteStatusCallback):
        def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
            logger.info('✅ 云上执行器注册成功')
            task_input = "{}"
            engine_core.register_task_status_listener(ITaskStatusCallback())
            engine_core.start_communication_with_cloud(engine_core.cloud_engine_context, task_input)
            engine_core.notify_robot_active(robot_config.robot_target_id)

        def register_cloud_rpa_failed(self):
            logger.error('❌ 云上执行器注册失败')

        def on_cloud_process_destroy(self):
            logger.info('🔴 云上执行器已销毁')

    class MyRobotConnectionStatusListener(RobotConnectionStatusListener):
        def connect(self, context: CloudEngineContext):
            logger.info(f'✅ 已连接到服务器（{connect_type}）')
            engine_core.create_cloud_engine_runtime(robot_config.config_id, EngineStatusCallback())

            class RobotContext:
                role = 'robot'
                device_id = ''
            robot_ctx = RobotContext()
            robot_ctx.device_id = robot_config.robot_id
            
            model = ActivityRobotModel()
            model.init(robot_ctx)
            
            from_client = f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{robot_config.user_client_id}"
            to_client = f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{robot_config.auto_mm_target_id}"

            # WebSocket 发送“机器人活动”通知
            WebSocketCommunicationAdapter.get_instance().publish_message(
                from_client=from_client,
                to_client=to_client,
                proto_model=model
            )
            logger.info('📢 已发送机器人活动通知')

        def disconnected(self):
            logger.warning(f'⚠️  与服务器（{connect_type}）断开连接')

        def connect_failed(self, exception: str):
            logger.error(f'❌ {connect_type} 连接失败: {exception}')

    try:
        callback = MyRobotConnectionStatusListener()
        engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=callback)
        engine_core.register_task_status_listener(ITaskStatusCallback())
        logger.info('🎉 机器人初始化完成，等待任务...')
        engine_core.wait_until_shutdown()
    except Exception as e:
        logger.error(f'❌ 机器人初始化失败: {str(e)}')
        import traceback
        traceback.print_exc()
        sys.exit(1)
