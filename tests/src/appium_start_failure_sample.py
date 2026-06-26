# -*- coding:utf-8 -*-
"""
Appium 启动失败原因复现 Sample（本地直连）

目标：
1) 先检查/尽量拉起 Appium Server（可开/关 auto_start_server）
2) 再尝试 init_appium 创建会话（若 Appium 无法启动或会话创建失败，直接抛出并采集原因）
3) 将诊断信息写到 tests/appium_start_failure_report.json

典型排查点：
- 是否安装了 appium CLI
- uiautomator2 driver 是否安装
- Appium Server 是否真的在 host:port/base_path 上监听
- desired_caps 是否与设备匹配（deviceName / platformVersion / appPackage / appActivity 等）
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_SCRIPT_DIR, "..", ".."))
_SDK_ROOT = os.path.join(_REPO_ROOT, "DesktopClientSdk")
if _SDK_ROOT not in sys.path:
    sys.path.insert(0, _SDK_ROOT)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from auto_engine_client.logger import _initialize_logger

_initialize_logger(encrypt_enabled=True)

from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.api.by import By  # noqa: F401 (仅用于对齐风格)
from auto_engine_client.api.appium.automator import init_appium, stop_webdriver
from auto_engine_client.drivers.appium_impl import ensure_appium_environment


APP_PKG_DEFAULT = "com.autobee.engine.app"
APP_ACTIVITY_DEFAULT = "com.cloud.engine.app.MainActivity"


def _run_cmd(cmd: list[str], timeout: float = 15.0) -> dict:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": r.returncode,
            "stdout": (r.stdout or "")[:20000],
            "stderr": (r.stderr or "")[:20000],
        }
    except Exception as e:
        return {"cmd": cmd, "error": str(e)}


def _adb_devices() -> list[str]:
    r = _run_cmd(["adb", "devices", "-l"], timeout=15.0)
    if "returncode" not in r or r.get("returncode") != 0:
        return []
    serials: list[str] = []
    for line in (r.get("stdout") or "").splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
    return serials


def _http_get_json(url: str, timeout: float = 3.0) -> dict:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            try:
                return {"status": resp.status, "json": json.loads(body)}
            except Exception:
                return {"status": resp.status, "raw": body[:20000]}
    except urllib.error.URLError as e:
        return {"url": url, "error": f"{type(e).__name__}: {e}"}
    except Exception as e:
        return {"url": url, "error": str(e)}


def _compute_remote_url(host: str, port: int, base_path: str) -> str:
    bp = (base_path or "").strip()
    if not bp or bp == "/":
        # 跟你仓库里 Android smoke test 的默认一致
        return f"http://{host}:{port}/wd/hub"
    if bp.startswith("/"):
        return f"http://{host}:{port}{bp}"
    return f"http://{host}:{port}/{bp}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Appium 启动失败原因复现 sample")
    parser.add_argument("--appium-host", default=os.environ.get("APPIUM_HOST", "127.0.0.1"))
    parser.add_argument("--appium-port", type=int, default=int(os.environ.get("APPIUM_PORT", "4725")))
    parser.add_argument("--appium-base-path", default=os.environ.get("APPIUM_BASE_PATH", "/"))
    parser.add_argument(
        "--device-id",
        default=os.environ.get("ANDROID_DEVICE_ID", ""),
        help="adb serial（若为空，打印 adb devices 后你可手动填）",
    )
    parser.add_argument(
        "--auto-start-server",
        default=os.environ.get("APPIUM_AUTO_START_SERVER", "1").strip().lower() not in ("0", "false", "no"),
        type=lambda x: x if isinstance(x, bool) else (str(x).strip().lower() not in ("0", "false", "no")),
    )
    parser.add_argument(
        "--check-plugin",
        default=os.environ.get("APPIUM_CHECK_PLUGIN", "0").strip().lower() not in ("0", "false", "no"),
        type=lambda x: x if isinstance(x, bool) else (str(x).strip().lower() not in ("0", "false", "no")),
    )
    parser.add_argument("--wait-seconds", type=float, default=float(os.environ.get("APPIUM_WAIT_SECONDS", "6")))
    parser.add_argument("--platform-version", default=os.environ.get("ANDROID_PLATFORM_VERSION", "12"))
    parser.add_argument("--no-app", action="store_true", help="不在 desired_caps 中设置 appPackage/appActivity")
    parser.add_argument("--app-pkg", default=os.environ.get("APP_PKG", APP_PKG_DEFAULT))
    parser.add_argument("--app-activity", default=os.environ.get("APP_ACTIVITY", APP_ACTIVITY_DEFAULT))
    args = parser.parse_args()

    device_id = (args.device_id or "").strip()
    if not device_id:
        serials = _adb_devices()
        logger.error("未提供 --device-id / ANDROID_DEVICE_ID。当前 adb devices(device)= %s", serials)
        if not serials:
            # 仍继续：可能你是要测试 appium server 本身启动问题（与设备无关）
            device_id = "UNKNOWN"
        else:
            device_id = serials[0]

    host = args.appium_host
    port = args.appium_port
    base_path = args.appium_base_path
    remote_url = _compute_remote_url(host, port, base_path)

    report = {
        "sample": "appium_start_failure_sample",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "appium": {
            "host": host,
            "port": port,
            "base_path": base_path,
            "remote_url": remote_url,
            "auto_start_server": args.auto_start_server,
            "check_plugin": args.check_plugin,
            "wait_seconds": args.wait_seconds,
        },
        "device": {"device_id": device_id},
        "steps": [],
    }

    def step(name: str, ok: bool, info=None):
        report["steps"].append({"name": name, "ok": ok, "info": info or {}})

    def append_env_diagnose():
        report["env_diagnose"] = {
            "ANDROID_HOME": os.environ.get("ANDROID_HOME"),
            "ANDROID_SDK_ROOT": os.environ.get("ANDROID_SDK_ROOT"),
        }

    append_env_diagnose()

    # 1) 尝试拉起 Appium Server 环境
    try:
        step("ensure_appium_environment", ok=True, info={"start": True})
        ensure_appium_environment(
            host=host,
            port=port,
            base_path=base_path,
            auto_start_server=args.auto_start_server,
            check_plugin=args.check_plugin,
            wait_seconds=args.wait_seconds,
        )
        step("ensure_appium_environment", ok=True, info={"after": True})
    except BaseException as e:
        step("ensure_appium_environment", ok=False, info={"error": str(e), "traceback": traceback.format_exc()})

    # 2) 探测 /status
    status_url = None
    if base_path and base_path != "/":
        status_url = f"http://{host}:{port}{base_path}/status"
    else:
        status_url = f"http://{host}:{port}/status"
    report["appium"]["status_probe"] = _http_get_json(status_url)

    # 3) 尝试 init_appium 创建 session
    desired_caps: dict = {
        "platformName": "Android",
        "platformVersion": str(args.platform_version),
        "deviceName": device_id,
        "automationName": "UiAutomator2",
        "noReset": True,
        "newCommandTimeout": 300,
    }
    if not args.no_app:
        desired_caps["appPackage"] = args.app_pkg
        desired_caps["appActivity"] = args.app_activity

    report["desired_caps"] = desired_caps

    init_ok = False
    init_err: str = ""
    driver_driver = None
    try:
        step("init_appium", ok=True, info={"remote_url": remote_url})
        init_ok = init_appium(remote_url=remote_url, desired_caps=desired_caps)
        step("init_appium", ok=bool(init_ok), info={"init_ok": init_ok})
    except BaseException as e:
        init_err = str(e)
        step("init_appium", ok=False, info={"error": init_err, "traceback": traceback.format_exc()})

    # 4) always try to stop
    try:
        stop_webdriver()
    except BaseException:
        pass

    report["result"] = {
        "success": bool(init_ok),
        "init_error": init_err,
    }

    out_path = Path(_REPO_ROOT) / "tests" / "appium_start_failure_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[appium_start_failure_sample] report written: {out_path}")

    # 把最后的关键点也打印出来，方便你直接看控制台
    print("== RESULT ==")
    print(json.dumps(report["result"], ensure_ascii=False, indent=2))
    print("== STATUS PROBE ==")
    print(json.dumps(report["appium"].get("status_probe", {}), ensure_ascii=False, indent=2))

    if not init_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()

