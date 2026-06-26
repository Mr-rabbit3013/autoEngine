# -*- coding:utf-8 -*-
# Time:3/31/25 AM10:05
# Author:秋田
# FileName:robot_launcher.py
# SoftWare:PyCharm
"""
机器人启动器模块
封装机器人启动相关的配置、验证、回调等逻辑
优化内存使用，降低 OOM Killer 风险
"""
import time
import threading
import requests
import base64
import json
import gc
import sys
import os

from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.models.activity_robot_model import ActivityRobotModel
from auto_engine_client.clients.callback.iengine_remote_status_callback import EngineRemoteStatusCallback
from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_context import CloudEngineContext
from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.robot_client_model import RobotClientModel
from auto_engine_client.api.web.automator import open_url
from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver
from auto_engine_client.cloud_engine_context import logger


class NativeRobotConfig(object):
    """原生机器人配置类（从接口返回的启动参数初始化）"""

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


def validate_task_token(task_token: str) -> None:
    """
    验证 task_token 格式
    
    Args:
        task_token: 任务令牌
        
    Raises:
        ValueError: 如果 token 格式无效
    """
    if not task_token:
        raise ValueError("task_token 不能为空")

    if not isinstance(task_token, str):
        raise ValueError(f"task_token 必须是字符串类型，实际类型: {type(task_token).__name__}")

    # 验证token长度（应该是16位）
    if len(task_token) != 16:
        raise ValueError(f"无效的 token 格式（应为16位字符），实际长度: {len(task_token)}")

    # 验证token只包含字母和数字
    if not task_token.isalnum():
        raise ValueError(f"无效的 token 格式（只能包含字母和数字），实际内容: {task_token[:8]}...")


def validate_api_base_url(api_base_url: str) -> None:
    """
    验证 API 基础 URL 格式
    
    Args:
        api_base_url: API基础URL
        
    Raises:
        ValueError: 如果 URL 格式无效
    """
    if not api_base_url:
        raise ValueError("api_base_url 不能为空")

    if not isinstance(api_base_url, str):
        raise ValueError(f"api_base_url 必须是字符串类型，实际类型: {type(api_base_url).__name__}")

    # 基本URL格式验证
    api_base_url = api_base_url.strip()
    if not (api_base_url.startswith('http://') or api_base_url.startswith('https://')):
        raise ValueError(f"无效的 URL 格式（必须以 http:// 或 https:// 开头）: {api_base_url[:50]}")


def get_start_params_by_task_token(task_token: str, api_base_url: str) -> dict:
    """
    通过 taskToken 获取机器人启动参数（调用 /robot-start-params 接口）
    
    Args:
        task_token: 任务令牌（16位字符）
        api_base_url: API基础URL
        
    Returns:
        启动参数字典（start_params）
    """
    try:
        # 验证参数格式
        validate_task_token(task_token)
        validate_api_base_url(api_base_url)

        # 构建请求URL（GET方法，通过query string传递token）
        endpoint = '/api/v1/storage/robot-start-params'
        url = f"{api_base_url.rstrip('/')}{endpoint}"
        params = {'token': task_token}

        logger.info(f"📡 调用接口获取启动参数: {url}?token={task_token[:8]}...")
        response = requests.get(url, params=params, timeout=30)

        # 处理响应
        if response.status_code == 200:
            result = response.json()

            # 检查响应格式：{"code": 200, "message": "...", "data": {...}}
            if result.get('code') == 200:
                data = result.get('data', {})
                token_type = data.get('tokenType', '')

                # 根据token类型提取启动参数
                if token_type == 'task_token':
                    # 新机制：直接返回完整的启动参数对象
                    start_params = data.get('start_params')
                    if start_params:
                        logger.info(f"✅ 成功获取启动参数 (task_token)")
                        return start_params
                    else:
                        raise Exception("响应中缺少 start_params 字段")

                elif token_type == 'start_params_token':
                    # 旧机制：返回base64编码的参数，需要解码
                    start_params_base64 = data.get('start_params_base64')
                    if not start_params_base64:
                        raise Exception("响应中缺少 start_params_base64 字段")

                    try:
                        # 解码 base64 字符串
                        logger.info("🔓 开始解码 base64 编码的启动参数...")
                        decoded_bytes = base64.b64decode(start_params_base64)
                        decoded_str = decoded_bytes.decode('utf-8')

                        # 解析 JSON 数据
                        start_params = json.loads(decoded_str)

                        if start_params:
                            logger.info(f"✅ 成功解码启动参数 (start_params_token)")
                            return start_params
                        else:
                            raise Exception("解码后的启动参数为空")

                    except base64.binascii.Error as e:
                        raise Exception(f"Base64 解码失败: {str(e)}")
                    except json.JSONDecodeError as e:
                        raise Exception(f"JSON 解析失败: {str(e)}")
                    except UnicodeDecodeError as e:
                        raise Exception(f"UTF-8 解码失败: {str(e)}")
                    except Exception as e:
                        raise Exception(f"解码启动参数失败: {str(e)}")

                else:
                    raise Exception(f"未知的 token 类型: {token_type}")

            else:
                error_msg = result.get('message') or '未知错误'
                error_code = result.get('code', response.status_code)
                raise Exception(f"服务端返回错误 (code={error_code}): {error_msg}")
        else:
            error_msg = f"HTTP请求失败: {response.status_code}"
            try:
                error_data = response.json()
                error_msg = error_data.get('message') or error_data.get('msg') or error_msg
            except:
                pass
            raise Exception(error_msg)

    except requests.exceptions.RequestException as e:
        raise Exception(f"网络请求失败: {str(e)}")
    except Exception as e:
        raise Exception(f"获取启动参数失败: {str(e)}")


def _get_memory_usage_mb():
    """获取当前进程内存使用量（MB）"""
    try:
        if sys.platform == 'linux':
            # Linux 使用 /proc/self/status
            with open('/proc/self/status', 'r') as f:
                for line in f:
                    if line.startswith('VmRSS:'):
                        return int(line.split()[1]) / 1024  # KB to MB
        elif sys.platform == 'darwin':
            # macOS 使用 resource（仅在 macOS 上可用）
            try:
                import resource
                usage = resource.getrusage(resource.RUSAGE_SELF)
                return usage.ru_maxrss / 1024  # KB to MB (macOS)
            except ImportError:
                # resource 模块不可用，尝试使用 psutil
                try:
                    import psutil
                    process = psutil.Process(os.getpid())
                    return process.memory_info().rss / 1024 / 1024  # bytes to MB
                except ImportError:
                    return 0
        else:
            # Windows 或其他平台，尝试使用 psutil（可选）
            try:
                import psutil
                process = psutil.Process(os.getpid())
                return process.memory_info().rss / 1024 / 1024  # bytes to MB
            except ImportError:
                # psutil 未安装，返回 0
                return 0
    except Exception:
        return 0


def _force_gc():
    """强制垃圾回收，释放内存"""
    try:
        collected = gc.collect()
        if collected > 0:
            logger.debug(f"垃圾回收释放了 {collected} 个对象")
    except Exception as e:
        logger.warning(f"垃圾回收失败: {e}")


def init_browser(target_url: str):
    """初始化浏览器并打开指定网页（延迟加载，降低启动时内存峰值）"""
    if not target_url:
        return
    try:
        # 记录初始内存
        mem_before = _get_memory_usage_mb()
        logger.info(f"🌐 正在初始化Chrome浏览器... (当前内存: {mem_before:.1f}MB)")

        # 在初始化浏览器前先清理内存
        _force_gc()
        time.sleep(0.5)  # 给GC一些时间

        engine_webdriver.init_webdriver()
        time.sleep(2)  # 等待浏览器初始化完成

        mem_after = _get_memory_usage_mb()
        logger.info(
            f"🌐 浏览器初始化完成 (内存变化: {mem_before:.1f}MB -> {mem_after:.1f}MB, 增加: {mem_after - mem_before:.1f}MB)")

        logger.info(f"🌐 正在打开网页 {target_url}")
        open_url(target_url)
        logger.info("✅ 浏览器初始化完成，已打开指定网页")

        # 浏览器初始化后再次清理内存
        _force_gc()
    except Exception as e:
        logger.error(f"❌ 浏览器初始化失败: {str(e)}")
        import traceback
        traceback.print_exc()


class TaskStatusCallback(RpaTaskStatusCallback):
    """任务状态回调类"""

    def __init__(self, engine_core: CloudEngineCore):
        self.engine_core = engine_core

    def on_finish_task(self, result: str):
        logger.info('✅ 任务完成')
        if hasattr(self.engine_core, 'cloud_engine_context') and self.engine_core.cloud_engine_context:
            self.engine_core.destroy_cloud_engine_runtime(self.engine_core.cloud_engine_context)

    def on_start_task(self):
        logger.info('🚀 任务开始')


class EngineStatusCallback(EngineRemoteStatusCallback):
    """引擎状态回调类"""

    def __init__(self, engine_core: CloudEngineCore, robot_config: NativeRobotConfig,
                 task_callback: TaskStatusCallback):
        self.engine_core = engine_core
        self.robot_config = robot_config
        self.task_callback = task_callback

    def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
        logger.info('✅ 云上执行器注册成功')
        task_input = "{}"
        self.engine_core.register_task_status_listener(self.task_callback)
        self.engine_core.start_communication_with_cloud(self.engine_core.cloud_engine_context, task_input)
        self.engine_core.notify_robot_active(self.robot_config.robot_target_id)

    def register_cloud_rpa_failed(self):
        logger.error('❌ 云上执行器注册失败')

    def on_cloud_process_destroy(self):
        logger.info('🔴 云上执行器已销毁')


class NativeRobotConnectionStatusListener(RobotConnectionStatusListener):
    """机器人连接状态监听器"""

    def __init__(self, engine_core: CloudEngineCore, robot_config: NativeRobotConfig,
                 engine_callback: EngineStatusCallback):
        self.engine_core = engine_core
        self.robot_config = robot_config
        self.engine_callback = engine_callback

    def connect(self, context: CloudEngineContext):
        logger.info('✅ 已连接到服务器')
        self.engine_core.create_cloud_engine_runtime(self.robot_config.config_id, self.engine_callback)

        class RobotContext:
            role = 'robot'
            device_id = ''

        robot_ctx = RobotContext()
        robot_ctx.device_id = self.robot_config.robot_id

        model = ActivityRobotModel()
        model.init(robot_ctx)

        from_client = f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{self.robot_config.user_client_id}"
        to_client = f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{self.robot_config.auto_mm_target_id}"

        WebSocketCommunicationAdapter.get_instance().publish_message(
            from_client=from_client,
            to_client=to_client,
            proto_model=model
        )
        logger.info(f'📢 已发送机器人活动通知')

    def disconnected(self):
        logger.warning('⚠️  与服务器断开连接')

    def connect_failed(self, exception: str):
        logger.error(f'❌ 连接失败: {exception}')


class RobotLauncher(object):
    """机器人启动器主类（优化内存使用，降低 OOM 风险）"""

    def __init__(self, robot_config: NativeRobotConfig, run_mode: str = 'LOCAL', open_site: str = '',
                 fullscreen: bool = False):
        self.robot_config = robot_config
        self.run_mode = run_mode
        self.open_site = open_site
        self.engine_core = None
        self._memory_monitor_enabled = True
        self._max_memory_mb = 2048  # 默认最大内存限制 2GB

        # 设置全屏环境变量
        os.environ['BROWSER_FULLSCREEN'] = 'true' if fullscreen else 'false'

    def _init_cloud_engine_config(self) -> CloudEngineConfig:
        """初始化云引擎配置"""
        cloud_engine_cfg = CloudEngineConfig()
        # 使用AK/SK认证
        cloud_engine_cfg.access_key_id = self.robot_config.access_key_id
        cloud_engine_cfg.access_key_secret = ''
        cloud_engine_cfg.access_token = self.robot_config.access_key_secret
        cloud_engine_cfg.bucket_name = self.robot_config.bucket_name
        cloud_engine_cfg.device_token = self.robot_config.robot_id
        cloud_engine_cfg.instance_id = self.robot_config.instance_id
        cloud_engine_cfg.oss_endpoint = self.robot_config.oss_endpoint
        cloud_engine_cfg.region_id = self.robot_config.region_id
        cloud_engine_cfg.rpc_share_key = self.robot_config.rpc_share_key
        cloud_engine_cfg.server_uri = self.robot_config.server_uri
        cloud_engine_cfg.run_mode = self.run_mode
        cloud_engine_cfg.function_invoker_cls_list = []
        cloud_engine_cfg.plugin_loader_path = []
        cloud_engine_cfg.is_self_check_off = False
        cloud_engine_cfg.verify_sign_enable = True
        return cloud_engine_cfg

    def _check_memory_usage(self, stage: str):
        """检查内存使用情况"""
        if not self._memory_monitor_enabled:
            return

        try:
            mem_usage = _get_memory_usage_mb()
            logger.info(
                f"💾 [{stage}] 当前内存使用: {mem_usage:.1f}MB / {self._max_memory_mb}MB ({mem_usage / self._max_memory_mb * 100:.1f}%)")

            # 如果内存使用超过80%，触发垃圾回收
            if mem_usage > self._max_memory_mb * 0.8:
                logger.warning(f"⚠️  内存使用率超过80%，触发垃圾回收")
                _force_gc()
                time.sleep(0.2)  # 给GC时间
                mem_after = _get_memory_usage_mb()
                logger.info(f"💾 垃圾回收后内存: {mem_after:.1f}MB (释放: {mem_usage - mem_after:.1f}MB)")

            # 如果内存使用超过95%，发出严重警告
            if mem_usage > self._max_memory_mb * 0.95:
                logger.error(f"🚨 内存使用率超过95%！当前: {mem_usage:.1f}MB，可能面临 OOM 风险")
        except Exception as e:
            logger.debug(f"内存检查失败: {e}")

    def _init_browser(self):
        """初始化浏览器（延迟加载，降低启动时内存峰值）"""
        if self.open_site:
            # 延迟启动浏览器，避免与引擎初始化同时占用内存
            def _delayed_browser_init():
                time.sleep(3)  # 等待引擎初始化完成后再启动浏览器
                self._check_memory_usage("浏览器初始化前")
                init_browser(self.open_site)
                self._check_memory_usage("浏览器初始化后")

            threading.Thread(target=_delayed_browser_init, daemon=True).start()
        else:
            logger.info("🛈 未指定 open_site 参数，跳过浏览器启动")

    def start(self):
        """启动机器人（优化内存使用，分阶段初始化）"""
        try:
            # 记录启动前内存
            self._check_memory_usage("启动前")

            # 阶段1: 初始化云引擎配置（轻量级）
            logger.info("📋 阶段1: 初始化云引擎配置...")
            cloud_engine_cfg = self._init_cloud_engine_config()
            _force_gc()  # 配置初始化后清理
            self._check_memory_usage("配置初始化后")
            time.sleep(0.3)  # 给系统一些时间

            # 阶段2: 创建引擎核心（中等重量级）
            logger.info("🔧 阶段2: 创建引擎核心...")
            self.engine_core = CloudEngineCore()
            _force_gc()
            self._check_memory_usage("引擎核心创建后")
            time.sleep(0.3)

            # 阶段3: 创建回调链（轻量级）
            logger.info("🔗 阶段3: 创建回调链...")
            task_callback = TaskStatusCallback(self.engine_core)
            engine_callback = EngineStatusCallback(self.engine_core, self.robot_config, task_callback)
            connection_listener = NativeRobotConnectionStatusListener(self.engine_core, self.robot_config,
                                                                      engine_callback)
            _force_gc()
            self._check_memory_usage("回调链创建后")
            time.sleep(0.3)
            # 阶段5: 注册任务监听器
            logger.info("📝 阶段5: 注册任务监听器...")
            self.engine_core.register_task_status_listener(task_callback)
            _force_gc()
            self._check_memory_usage("任务监听器注册后")

            # 阶段6: 延迟启动浏览器（如果需要）
            logger.info("🌐 阶段6: 准备浏览器初始化（延迟加载）...")
            self._init_browser()

            logger.info('🎉 机器人初始化完成，等待任务...')
            # 阶段4: 初始化云引擎（重量级，可能加载插件等）
            logger.info("🚀 阶段4: 初始化云引擎...")
            try:
                self.engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=connection_listener)
                _force_gc()
                self._check_memory_usage("云引擎初始化后")
                time.sleep(0.3)
            except Exception as e:
                print(e)

            self._check_memory_usage("启动完成")
            # 主线程保活：阻塞直到收到退出信号，避免主线程退出导致线程池/解释器异常
            self.engine_core.wait_until_shutdown()
        except MemoryError as e:
            logger.error(f'❌ 内存不足，机器人初始化失败: {str(e)}')
            _force_gc()
            self._check_memory_usage("内存错误后")
            raise
        except Exception as e:
            logger.error(f'❌ 机器人初始化失败: {str(e)}')
            import traceback
            traceback.print_exc()
            _force_gc()
            raise
