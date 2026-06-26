# -*- coding:utf-8 -*-
"""
多设备宿主：一手机一子进程 + 可选一个 PC 子进程；控制面 HTTP 供子进程查询引擎绑定。
"""
import json
import os
import signal
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional
from urllib.parse import unquote, urlparse

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
if os.path.isdir(_sdk_dir) and _sdk_dir not in sys.path:
    sys.path.insert(0, _sdk_dir)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)


class MobileRobotHostConfig(object):
    server_uri = "ws://0.0.0.0:8765"
    user_client_id = "user_baec8512_user"
    auto_mm_target_id = "AutoMM_0a3100a700ea63a138a4"
    config_id = "97ab99413570e0887b8474f3aeb6c587"
    rpc_share_key = ""

    mobile_device_ids: List[str] = []
    enable_pc_worker = True
    pc_robot_target_id = "robot_pc_desktop"

    control_api_host = "127.0.0.1"
    control_api_port = 18766
    max_worker_processes = 32


mobile_host_config = MobileRobotHostConfig()


def _mobile_assignment(device_id: str) -> dict:
    return {
        "worker_id": f"mobile_{device_id}",
        "role": "mobile",
        "device_id": device_id,
        "engine_binding": ["appium", "phone"],
        "description": "本子进程仅服务该移动设备；PC 端 webdriver/automation 由 pc 子进程承担。",
    }


def _pc_assignment(pc_device_id: str) -> dict:
    return {
        "worker_id": "pc_desktop",
        "role": "pc",
        "device_id": pc_device_id,
        "engine_binding": ["webdriver", "automation"],
        "description": "浏览器与桌面自动化共用此机器人 device_token。",
    }


def _build_control_handler(mobile_ids: List[str], pc_id: Optional[str]):
    mobile_map: Dict[str, dict] = {d: _mobile_assignment(d) for d in mobile_ids}
    pc_body = json.dumps(_pc_assignment(pc_id), ensure_ascii=False).encode("utf-8") if pc_id else None
    mobile_json: Dict[str, bytes] = {
        k: json.dumps(v, ensure_ascii=False).encode("utf-8") for k, v in mobile_map.items()
    }

    all_list = list(mobile_map.values())
    if pc_id:
        all_list.append(_pc_assignment(pc_id))
    assignments_list_body = json.dumps(all_list, ensure_ascii=False).encode("utf-8")

    class ControlHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args))

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                self._send(200, b'{"ok":true}')
                return
            if path == "/assignments":
                self._send(200, assignments_list_body)
                return
            if pc_body and path == "/assignment/pc":
                self._send(200, pc_body)
                return
            prefix = "/assignment/mobile/"
            if path.startswith(prefix):
                did = unquote(path[len(prefix) :].strip("/"))
                payload = mobile_json.get(did)
                if payload is None:
                    self._send(404, b'{"error":"unknown device_id"}')
                    return
                self._send(200, payload)
                return
            self._send(404, b'{"error":"not found"}')

        def _send(self, code: int, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ControlHandler


def _sync_env_from_host_config(cfg: MobileRobotHostConfig) -> None:
    os.environ.setdefault("ROBOT_SERVER_URI", cfg.server_uri)
    os.environ.setdefault("ROBOT_USER_CLIENT_ID", cfg.user_client_id)
    os.environ.setdefault("ROBOT_AUTO_MM_TARGET_ID", cfg.auto_mm_target_id)
    os.environ.setdefault("ROBOT_CONFIG_ID", cfg.config_id)


def run_host(cfg: Optional[MobileRobotHostConfig] = None) -> None:
    cfg = cfg or mobile_host_config
    _sync_env_from_host_config(cfg)

    raw_ids = [x.strip() for x in cfg.mobile_device_ids if x and str(x).strip()]
    max_n = max(0, int(cfg.max_worker_processes))
    pc_slot = 1 if cfg.enable_pc_worker and cfg.pc_robot_target_id else 0
    max_mobile = max(0, max_n - pc_slot)
    mobile_ids = raw_ids[:max_mobile]
    if len(raw_ids) > len(mobile_ids):
        print(
            f"[mobile_robot_host] 警告: 设备数 {len(raw_ids)} 超过上限 max_worker_processes={max_n} "
            f"（预留 PC={pc_slot}），仅启动前 {len(mobile_ids)} 台手机",
            file=sys.stderr,
        )

    pc_id: Optional[str] = cfg.pc_robot_target_id if cfg.enable_pc_worker else None

    handler_cls = _build_control_handler(mobile_ids, pc_id)
    httpd = ThreadingHTTPServer((cfg.control_api_host, int(cfg.control_api_port)), handler_cls)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    control_base = f"http://{cfg.control_api_host}:{cfg.control_api_port}"
    print(f"[mobile_robot_host] 控制面: {control_base}", file=sys.stderr)

    worker_script = os.path.join(_script_dir, "mobile_robot_worker.py")
    if not os.path.isfile(worker_script):
        print(f"[mobile_robot_host] 找不到 {worker_script}", file=sys.stderr)
        sys.exit(1)

    procs: List[subprocess.Popen] = []

    def _terminate_all(*_args):
        httpd.shutdown()
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass

    signal.signal(signal.SIGINT, _terminate_all)
    signal.signal(signal.SIGTERM, _terminate_all)

    for did in mobile_ids:
        env = os.environ.copy()
        env["ROBOT_WORKER_ROLE"] = "mobile"
        env["ROBOT_DEVICE_ID"] = did
        env["ROBOT_CONTROL_API_BASE"] = control_base
        p = subprocess.Popen(
            [
                sys.executable,
                worker_script,
                "--role",
                "mobile",
                "--device-id",
                did,
                "--control-api",
                control_base,
            ],
            env=env,
            cwd=_repo_root,
        )
        procs.append(p)
        print(f"[mobile_robot_host] 已启动 mobile 子进程 pid={p.pid} device_id={did}", file=sys.stderr)

    if pc_id:
        env = os.environ.copy()
        env["ROBOT_WORKER_ROLE"] = "pc"
        env["ROBOT_DEVICE_ID"] = pc_id
        env["ROBOT_CONTROL_API_BASE"] = control_base
        p = subprocess.Popen(
            [
                sys.executable,
                worker_script,
                "--role",
                "pc",
                "--device-id",
                pc_id,
                "--control-api",
                control_base,
            ],
            env=env,
            cwd=_repo_root,
        )
        procs.append(p)
        print(f"[mobile_robot_host] 已启动 pc 子进程 pid={p.pid} device_id={pc_id}", file=sys.stderr)

    if not procs:
        print("[mobile_robot_host] 未启动任何子进程（请配置 mobile_device_ids 或 enable_pc_worker）", file=sys.stderr)
        httpd.shutdown()
        sys.exit(1)

    exit_codes = []
    for p in procs:
        exit_codes.append(p.wait())
    httpd.shutdown()
    bad = [c for c in exit_codes if c != 0]
    if bad:
        sys.exit(bad[0] if bad[0] else 1)


if __name__ == "__main__":
    _csv = os.environ.get("MOBILE_DEVICE_IDS", "").strip()
    if _csv:
        mobile_host_config.mobile_device_ids = [x.strip() for x in _csv.split(",") if x.strip()]
    if not mobile_host_config.mobile_device_ids and not mobile_host_config.enable_pc_worker:
        print(
            "[mobile_robot_host] 请配置 mobile_device_ids（或 MOBILE_DEVICE_IDS），或 enable_pc_worker=True",
            file=sys.stderr,
        )
        sys.exit(1)
    run_host(mobile_host_config)
