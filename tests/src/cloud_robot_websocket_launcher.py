# -*- coding:utf-8 -*-
"""
云机器人 WebSocket 启动器（统一入口）：

- 先检查 ADB 环境；若存在已连接 Android 设备（adb devices 为 device），则为每台设备启动一个引擎子进程，
  device_token 使用对应 adb serial；默认再启动一个 PC 端子进程（device_token 为 robot_target_id 或 pc_robot_target_id），
  与手机共用 user_client_id / config_id 等，仅端口与 token 不同。可用 --no-pc-worker 或 enable_pc_worker=false 关闭。
- 若无可用 Android 设备（无 adb、无设备、仅 offline 等），则本进程只启动一个引擎，使用配置中的
  robot_target_id（可用 --device-id / 环境变量 / --config 指定）。

子进程：同目录 mobile_robot_worker.py；宿主通过环境变量下发与 --config 一致的连接参数。
多设备时每个子进程的 server_uri 使用不同端口（默认从配置里解析起始端口，依次 +1，可用 --ws-base-port / --ws-port-step 调整）。
多设备时子进程的标准输出/错误会合并转发到主进程 stdout，每行前缀 [pid=… device=…]。
"""
import argparse
import gc
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from typing import List, Optional, Tuple
from urllib.parse import urlparse, urlunparse

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
if os.path.isdir(_sdk_dir) and _sdk_dir not in sys.path:
    sys.path.insert(0, _sdk_dir)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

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

MAX_MEMORY_MB = 2048
MEMORY_MONITOR_ENABLED = True


def _get_memory_usage_mb():
    try:
        if sys.platform == "linux":
            with open("/proc/self/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1]) / 1024
        elif sys.platform == "darwin":
            import resource

            usage = resource.getrusage(resource.RUSAGE_SELF)
            # macOS：ru_maxrss 为字节，需 /1024/1024 得 MB（仅 /1024 会误报数万 MB）
            return usage.ru_maxrss / (1024.0 * 1024.0)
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
    """默认连接参数（与 wy_robot_websocket.py 中同名类保持一致，便于对照）"""

    server_uri = "ws://0.0.0.0:8765"
    robot_target_id = "robot_target_id"
    user_client_id = "user_baec8512_user"
    auto_mm_target_id = "AutoMM_0a3100a700ea63a138a4"
    config_id = "97ab99413570e0887b8474f3aeb6c587"
    rpc_share_key = ""
    # 多设备（ADB 有手机）时：除每台手机一个子进程外，是否再拉一个 PC 端引擎（webdriver + automation）
    enable_pc_worker = True
    # PC 端在云上的 device_token；空字符串表示与 robot_target_id 相同（即用默认配置里的 PC 占位）
    pc_robot_target_id = ""


cloud_robot_ws_config = WyRobotWebSocketConfig()


def run_cloud_robot_websocket(
    robot_target_id: Optional[str] = None,
    config: Optional[WyRobotWebSocketConfig] = None,
) -> None:
    """
    单进程 WebSocket 云机器人；每个 OS 进程对应一个 device_token（与 EngineCore 单设备模型一致）。
    """
    cfg = config or cloud_robot_ws_config
    tid = robot_target_id if robot_target_id is not None else cfg.robot_target_id
    try:
        _check_memory_usage("启动前")

        logger.info("📋 阶段1: 初始化云引擎配置（WebSocket）... device_token=%s", tid)
        cloud_engine_cfg = CloudEngineConfig()
        cloud_engine_cfg.access_key_id = ""
        cloud_engine_cfg.access_key_secret = ""
        cloud_engine_cfg.access_token = ""
        cloud_engine_cfg.bucket_name = ""
        cloud_engine_cfg.device_token = tid
        cloud_engine_cfg.user_token = cfg.user_client_id
        cloud_engine_cfg.function_invoker_cls_list = []
        cloud_engine_cfg.instance_id = ""
        cloud_engine_cfg.is_self_check_off = False
        cloud_engine_cfg.oss_endpoint = ""
        cloud_engine_cfg.region_id = ""
        cloud_engine_cfg.rpc_share_key = cfg.rpc_share_key
        cloud_engine_cfg.run_mode = "LOCAL"
        cloud_engine_cfg.server_uri = cfg.server_uri
        cloud_engine_cfg.verify_sign_enable = bool(cfg.rpc_share_key)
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
                engine_core.notify_robot_active(tid)

            def register_cloud_rpa_failed(self):
                logger.error("云上执行器创建失败")

            def on_cloud_process_destroy(self):
                logger.info("云上执行器已经销毁")

        class MyRobotConnectionStatusListener(RobotConnectionStatusListener):
            def connect(self, context: CloudEngineContext):
                logger.info("已连接到 WebSocket 服务器")
                engine_core.create_cloud_engine_runtime(cfg.config_id, EngineStatusCallback())

                class RobotId:
                    role = "robot"
                    device_id = ""

                robot_context = RobotId()
                robot_context.device_id = tid
                model = ActivityRobotModel()
                model.init(robot_context)
                WebSocketCommunicationAdapter.get_instance().publish_message(
                    from_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{cfg.user_client_id}",
                    to_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{cfg.auto_mm_target_id}",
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


def _apply_robot_config_from_env(c: WyRobotWebSocketConfig) -> None:
    if os.environ.get("ROBOT_SERVER_URI"):
        c.server_uri = os.environ["ROBOT_SERVER_URI"]
    if os.environ.get("ROBOT_USER_CLIENT_ID"):
        c.user_client_id = os.environ["ROBOT_USER_CLIENT_ID"]
    if os.environ.get("ROBOT_AUTO_MM_TARGET_ID"):
        c.auto_mm_target_id = os.environ["ROBOT_AUTO_MM_TARGET_ID"]
    if os.environ.get("ROBOT_CONFIG_ID"):
        c.config_id = os.environ["ROBOT_CONFIG_ID"]
    if "ROBOT_RPC_SHARE_KEY" in os.environ:
        c.rpc_share_key = os.environ["ROBOT_RPC_SHARE_KEY"]
    if os.environ.get("ROBOT_PC_ROBOT_TARGET_ID"):
        c.pc_robot_target_id = os.environ["ROBOT_PC_ROBOT_TARGET_ID"]
    v = os.environ.get("ROBOT_ENABLE_PC_WORKER", "").strip().lower()
    if v in ("0", "false", "no", "off"):
        c.enable_pc_worker = False
    elif v in ("1", "true", "yes", "on"):
        c.enable_pc_worker = True


def _push_config_to_env(c: WyRobotWebSocketConfig) -> None:
    """子进程通过 _apply_robot_config_from_env 读取，与宿主共用同一套连接参数。"""
    os.environ["ROBOT_SERVER_URI"] = c.server_uri
    os.environ["ROBOT_USER_CLIENT_ID"] = c.user_client_id
    os.environ["ROBOT_AUTO_MM_TARGET_ID"] = c.auto_mm_target_id
    os.environ["ROBOT_CONFIG_ID"] = c.config_id
    os.environ["ROBOT_RPC_SHARE_KEY"] = c.rpc_share_key or ""


def _parse_port_from_server_uri(uri: str) -> int:
    """从 ws(s):// 地址解析端口；未写端口时默认 8765。"""
    u = (uri or "").strip() or "ws://0.0.0.0:8765"
    if "://" not in u:
        u = "ws://" + u
    tmp = u.replace("ws://", "http://", 1).replace("wss://", "https://", 1)
    p = urlparse(tmp)
    if p.port is not None:
        return int(p.port)
    return 8765


def _server_uri_with_port(uri: str, new_port: int) -> str:
    """将 server_uri 中的端口替换为 new_port（保留 scheme、路径、query）。"""
    u = (uri or "").strip() or "ws://0.0.0.0:8765"
    if "://" not in u:
        u = "ws://" + u
    tmp = u.replace("ws://", "http://", 1).replace("wss://", "https://", 1)
    p = urlparse(tmp)
    old_netloc = p.netloc
    if p.port is not None:
        new_netloc = old_netloc.replace(f":{p.port}", f":{new_port}", 1)
    else:
        new_netloc = f"{old_netloc}:{new_port}"
    new_p = p._replace(netloc=new_netloc)
    out = urlunparse(new_p)
    return out.replace("http://", "ws://", 1).replace("https://", "wss://", 1)


def _worker_env(
    cfg: WyRobotWebSocketConfig,
    device_id: str,
    server_uri: str,
    role: str = "mobile",
) -> dict:
    """子进程环境：独立 ROBOT_SERVER_URI（端口），其余与配置一致。"""
    env = os.environ.copy()
    env["ROBOT_SERVER_URI"] = server_uri
    env["ROBOT_USER_CLIENT_ID"] = cfg.user_client_id
    env["ROBOT_AUTO_MM_TARGET_ID"] = cfg.auto_mm_target_id
    env["ROBOT_CONFIG_ID"] = cfg.config_id
    env["ROBOT_RPC_SHARE_KEY"] = cfg.rpc_share_key or ""
    env["ROBOT_WORKER_ROLE"] = role
    env["ROBOT_DEVICE_ID"] = device_id
    return env


def _pc_device_token(cfg: WyRobotWebSocketConfig) -> str:
    """PC 端使用的 device_token：显式 pc_robot_target_id 优先，否则用 robot_target_id。"""
    t = (cfg.pc_robot_target_id or "").strip()
    return t if t else cfg.robot_target_id


def _load_robot_config_json(path: str, c: WyRobotWebSocketConfig) -> None:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("config JSON 须为对象")
    for key, val in data.items():
        if hasattr(c, key) and val is not None:
            setattr(c, key, val)


def adb_executable() -> Optional[str]:
    """返回 adb 可执行文件路径；未找到则 None。"""
    adb = shutil.which("adb")
    if adb:
        return adb
    for env_name in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        root = os.environ.get(env_name)
        if root:
            cand = os.path.join(root, "platform-tools", "adb")
            if os.path.isfile(cand):
                return cand
    return None


def check_adb_environment() -> Tuple[bool, str, Optional[str]]:
    """
    检查本机是否存在 adb。
    返回: (是否可用, 人类可读说明, adb 路径或 None)
    """
    adb = adb_executable()
    if not adb:
        return False, "未找到 adb（请安装 platform-tools 或设置 ANDROID_HOME / ANDROID_SDK_ROOT）", None
    try:
        r = subprocess.run(
            [adb, "version"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode != 0:
            return False, f"adb version 执行失败: {r.stderr or r.stdout}", adb
        ver_line = (r.stdout or "").strip().splitlines()[:1]
        return True, ver_line[0] if ver_line else "adb 可用", adb
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"adb 调用异常: {e}", adb


def list_connected_android_devices(adb_path: str) -> List[str]:
    """
    列出 adb devices 中为 state=device 的序列号（已连接且授权）。
    """
    try:
        r = subprocess.run(
            [adb_path, "devices", "-l"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        logger.warning("adb devices 失败: %s", e)
        return []
    if r.returncode != 0:
        logger.warning("adb devices 返回非 0: %s", r.stderr or r.stdout)
        return []
    serials: List[str] = []
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
    return serials


_CHILD_LOG_LOCK = threading.Lock()


def _relay_child_output_to_parent(stream, pid: int, device_id: str) -> None:
    """将子进程合并后的 stdout 按行写到主进程 stdout，并带上进程号与设备 ID。"""
    prefix = f"[pid={pid} device={device_id}] "
    try:
        for line in iter(stream.readline, ""):
            if not line:
                break
            with _CHILD_LOG_LOCK:
                sys.stdout.write(prefix + line)
                sys.stdout.flush()
    finally:
        try:
            stream.close()
        except Exception:
            pass


def _spawn_mobile_workers(
    adb_serials: List[str],
    cfg: WyRobotWebSocketConfig,
    worker_script: str,
    ws_base_port: int,
    ws_port_step: int,
    include_pc: bool,
) -> int:
    """
    每个 adb 设备一个子进程；可选再启动一个 PC 端子进程（device_token 见 pc_robot_target_id / robot_target_id）。
    端口依次为 ws_base_port + (0..N-1)*step，PC 占用第 N 个槽位（N = 手机数量）。
    """
    procs: List[subprocess.Popen] = []
    relay_threads: List[threading.Thread] = []

    def _stop_children(*_a):
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass

    signal.signal(signal.SIGINT, _stop_children)
    signal.signal(signal.SIGTERM, _stop_children)

    def _popen_worker(
        *,
        cmd: List[str],
        env: dict,
        relay_label: str,
        log_kind: str,
        log_token: str,
        log_uri: str,
    ) -> None:
        p = subprocess.Popen(
            cmd,
            env=env,
            cwd=_repo_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        procs.append(p)
        if p.stdout is not None:
            t = threading.Thread(
                target=_relay_child_output_to_parent,
                args=(p.stdout, p.pid, relay_label),
                name=f"relay-{p.pid}-{relay_label}",
                daemon=True,
            )
            t.start()
            relay_threads.append(t)
        logger.info(
            "已启动%s引擎子进程 pid=%s device_token=%s server_uri=%s",
            log_kind,
            p.pid,
            log_token,
            log_uri,
        )

    for i, serial in enumerate(adb_serials):
        port = ws_base_port + i * ws_port_step
        uri = _server_uri_with_port(cfg.server_uri, port)
        env = _worker_env(cfg, serial, uri, role="mobile")
        _popen_worker(
            cmd=[
                sys.executable,
                worker_script,
                "--role",
                "mobile",
                "--device-id",
                serial,
                "--skip-assignment-check",
            ],
            env=env,
            relay_label=serial,
            log_kind="手机",
            log_token=serial,
            log_uri=uri,
        )

    if include_pc:
        pc_token = _pc_device_token(cfg)
        slot = len(adb_serials)
        port = ws_base_port + slot * ws_port_step
        uri = _server_uri_with_port(cfg.server_uri, port)
        env = _worker_env(cfg, pc_token, uri, role="pc")
        _popen_worker(
            cmd=[
                sys.executable,
                worker_script,
                "--role",
                "pc",
                "--device-id",
                pc_token,
                "--skip-assignment-check",
            ],
            env=env,
            relay_label=pc_token,
            log_kind="PC",
            log_token=pc_token,
            log_uri=uri,
        )

    codes = [p.wait() for p in procs]
    for t in relay_threads:
        t.join(timeout=30)

    bad = next((c for c in codes if c != 0), 0)
    return bad


def main() -> None:
    parser = argparse.ArgumentParser(description="WebSocket 云机器人启动器（ADB 多设备 / 单机）")
    parser.add_argument(
        "--config",
        default=os.environ.get("ROBOT_LAUNCHER_CONFIG", "").strip() or None,
        help="JSON 配置文件路径，字段与 WyRobotWebSocketConfig 一致（server_uri、robot_target_id 等）",
    )
    parser.add_argument(
        "--device-id",
        default=None,
        help="无 Android 设备时使用的 robot_target_id；多设备模式下忽略（以 adb serial 为准）",
    )
    parser.add_argument(
        "--single",
        action="store_true",
        help="强制单机单进程，即使已连接多台 Android 设备",
    )
    parser.add_argument(
        "--max-devices",
        type=int,
        default=int(os.environ.get("ROBOT_MAX_DEVICES", "32")),
        help="多设备时最多拉起子进程数量（默认 32）",
    )
    parser.add_argument(
        "--ws-base-port",
        type=int,
        default=None,
        help="多设备时子进程 WebSocket 起始端口；默认从 server_uri（或 --config）解析",
    )
    parser.add_argument(
        "--ws-port-step",
        type=int,
        default=int(os.environ.get("ROBOT_WS_PORT_STEP", "1")),
        help="多设备时端口递增步长（默认 1，即 8765、8766、8767…）",
    )
    parser.add_argument(
        "--no-pc-worker",
        action="store_true",
        help="多设备时仅启动手机端子进程，不启动 PC 端（webdriver/automation）引擎",
    )
    args = parser.parse_args()

    cfg = cloud_robot_ws_config
    if args.config:
        _load_robot_config_json(args.config, cfg)
    _apply_robot_config_from_env(cfg)

    ok_adb, adb_msg, adb_path = check_adb_environment()
    if ok_adb:
        logger.info("ADB: %s", adb_msg)
    else:
        logger.info("ADB: %s — 将按「无 Android 设备」处理", adb_msg)

    serials: List[str] = []
    if ok_adb and adb_path and not args.single:
        serials = list_connected_android_devices(adb_path)[: max(0, args.max_devices)]

    worker_script = os.path.join(_script_dir, "mobile_robot_worker.py")

    if serials:
        base_port = (
            args.ws_base_port
            if args.ws_base_port is not None
            else _parse_port_from_server_uri(cfg.server_uri)
        )
        include_pc = bool(cfg.enable_pc_worker) and not args.no_pc_worker
        extra = ""
        if include_pc:
            extra = f"，并启动 PC 端引擎（device_token={_pc_device_token(cfg)}）"
        logger.info(
            "检测到 %s 台已连接 Android 设备，将启动 %s 个手机引擎子进程%s；端口自 %s 起步长 %s",
            len(serials),
            len(serials),
            extra,
            base_port,
            args.ws_port_step,
        )
        if not os.path.isfile(worker_script):
            logger.error("缺少子进程脚本: %s", worker_script)
            sys.exit(1)
        code = _spawn_mobile_workers(
            serials,
            cfg,
            worker_script,
            base_port,
            args.ws_port_step,
            include_pc,
        )
        sys.exit(code)

    # 无可用 Android 设备：单进程，使用配置中的 token
    tid = args.device_id if args.device_id is not None else cfg.robot_target_id
    logger.info("未使用多机模式，单进程启动，device_token=%s", tid)
    run_cloud_robot_websocket(robot_target_id=tid, config=cfg)


if __name__ == "__main__":
    main()
