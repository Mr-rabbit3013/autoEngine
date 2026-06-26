# -*- coding:utf-8 -*-
"""
移动端 / PC 子进程：单进程单 device_token。宿主由 mobile_robot_host 拉起。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
if os.path.isdir(_sdk_dir) and _sdk_dir not in sys.path:
    sys.path.insert(0, _sdk_dir)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

from auto_engine_client.logger import _initialize_logger

_initialize_logger(encrypt_enabled=True)

from auto_engine_client.cloud_engine_context import logger
from cloud_robot_websocket_launcher import (
    WyRobotWebSocketConfig,
    _apply_robot_config_from_env,
    cloud_robot_ws_config,
    run_cloud_robot_websocket,
)


def _ensure_mobile_appium_env_for_self_check(device_id: str) -> None:
    """
    CloudEngineCore.self_check 在 mobile 角色下会初始化 Appium（见 cloud_engine_core._self_check_init_engines）。
    若业务未设置 AUTOENGINE_*，则按 adb device_token 给出最小 caps，与冒烟测试一致可改环境变量覆盖。
    """
    if os.environ.get("ROBOT_WORKER_ROLE", "").strip().lower() != "mobile":
        return
    os.environ.setdefault("AUTOENGINE_APPIUM_SERVER_URL", "http://127.0.0.1:4723/wd/hub")
    if not (os.environ.get("AUTOENGINE_APPIUM_CAPS_JSON") or "").strip():
        os.environ["AUTOENGINE_APPIUM_CAPS_JSON"] = json.dumps(
            {
                "platformName": "Android",
                "platformVersion": "16",
                "deviceName": device_id,
                "automationName": "UiAutomator2",
                "noReset": True,
                "newCommandTimeout": 300,
            },
            ensure_ascii=False,
        )


def _fetch_assignment(control_api_base: str, role: str, device_id: str) -> dict:
    base = control_api_base.rstrip("/")
    if role == "pc":
        url = f"{base}/assignment/pc"
    else:
        enc = urllib.parse.quote(device_id, safe="")
        url = f"{base}/assignment/mobile/{enc}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="WebSocket 机器人子进程（单设备）")
    parser.add_argument(
        "--role",
        choices=("mobile", "pc"),
        default=os.environ.get("ROBOT_WORKER_ROLE", "mobile"),
    )
    parser.add_argument(
        "--device-id",
        default=os.environ.get("ROBOT_DEVICE_ID", ""),
    )
    parser.add_argument(
        "--control-api",
        default=os.environ.get("ROBOT_CONTROL_API_BASE", "").strip(),
    )
    parser.add_argument("--skip-assignment-check", action="store_true")
    args = parser.parse_args()

    if not args.device_id:
        logger.error("必须提供 --device-id 或环境变量 ROBOT_DEVICE_ID")
        sys.exit(2)

    if args.control_api and not args.skip_assignment_check:
        try:
            assignment = _fetch_assignment(args.control_api, args.role, args.device_id)
            logger.info(
                "控制面分配: role=%s device_id=%s engines=%s",
                assignment.get("role"),
                assignment.get("device_id"),
                assignment.get("engine_binding"),
            )
            if assignment.get("device_id") != args.device_id:
                logger.warning(
                    "控制面返回的 device_id 与参数不一致: %s vs %s",
                    assignment.get("device_id"),
                    args.device_id,
                )
            if assignment.get("role") != args.role:
                logger.warning(
                    "控制面返回的 role 与参数不一致: %s vs %s",
                    assignment.get("role"),
                    args.role,
                )
        except urllib.error.URLError as e:
            logger.error("拉取分配信息失败: %s", e)
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error("分配信息 JSON 无效: %s", e)
            sys.exit(1)

    cfg: WyRobotWebSocketConfig = cloud_robot_ws_config
    _apply_robot_config_from_env(cfg)
    _ensure_mobile_appium_env_for_self_check(args.device_id)
    logger.info("启动子进程 robot: role=%s device_token=%s", args.role, args.device_id)
    run_cloud_robot_websocket(robot_target_id=args.device_id, config=cfg)


if __name__ == "__main__":
    main()
