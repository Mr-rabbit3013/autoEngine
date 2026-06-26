# -*- coding:utf-8 -*-
"""
Android Appium 本地 API 示例（与 DesktopClientSdk/tests/android_cloud_engine_app_smoke_test.py 同套 API）。

与「云端挂载」的关系：
- 使用 `tests/src/mobile_robot_worker.py` + `tests/src/cloud_robot_websocket_launcher.py` 时，子进程会设置
  `ROBOT_WORKER_ROLE=mobile`，`CloudEngineCore` 在 `self_check_running_time` 中**仅初始化 Appium**（不拉 Playwright），
  见 `DesktopClientSdk/auto_engine_client/cloud_engine_core.py` 中 `_resolve_runtime_engines` / `_self_check_init_engines`。
- 本脚本为**本机直连 Appium** 的冒烟子集；自检前请保证 Appium 已就绪，且 `AUTOENGINE_APPIUM_*` 或由
  `mobile_robot_worker` 写入的默认 caps 与设备一致。

输出：tests/ 下 dump / snapshot / report（见文件内路径）。
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

_SDK_ROOT = Path(__file__).resolve().parents[1] / "DesktopClientSdk"
if _SDK_ROOT.is_dir() and str(_SDK_ROOT) not in sys.path:
    sys.path.insert(0, str(_SDK_ROOT))

from auto_engine_client.api.by import By
from auto_engine_client.api.appium.automator import (
    dump,
    get_display_height,
    get_display_width,
    init_appium,
    snapshot,
    start_app,
    stop_webdriver,
    touch_by_selector,
    wait,
)
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.appium_impl import ensure_appium_environment

APP_PKG = "com.autobee.engine.app"
APP_ACTIVITY = "com.cloud.engine.app.MainActivity"
_TESTS_DIR = Path(__file__).resolve().parent


def _load_sdk_env() -> None:
    repo = Path(__file__).resolve().parents[1]
    for base in (_TESTS_DIR, _SDK_ROOT / "tests", repo):
        p = base / "auto_engine_appium_config.json"
        if not p.exists():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        root = data.get("android_sdk_root") or data.get("ANDROID_SDK_ROOT") or data.get("ANDROID_HOME")
        if isinstance(root, str):
            root = os.path.expanduser(root.strip())
            if root and os.path.isdir(root):
                os.environ["ANDROID_SDK_ROOT"] = root
                os.environ["ANDROID_HOME"] = root
        return


def main() -> None:
    _load_sdk_env()
    host = os.environ.get("APPIUM_HOST", "127.0.0.1")
    port = int(os.environ.get("APPIUM_PORT", "4725"))
    device = os.environ.get("ANDROID_DEVICE_ID", "RFCX60B0LBN")

    ensure_appium_environment(
        host=host,
        port=port,
        base_path="/",
        auto_start_server=True,
        check_plugin=False,
        wait_seconds=8,
    )
    caps = {
        "platformName": "Android",
        "platformVersion": "12",
        "deviceName": device,
        "automationName": "UiAutomator2",
        "appPackage": APP_PKG,
        "appActivity": APP_ACTIVITY,
        "noReset": True,
        "newCommandTimeout": 300,
    }
    init_appium(remote_url=f"http://{host}:{port}/wd/hub", desired_caps=caps)
    time.sleep(1.0)
    start_app(APP_PKG, APP_ACTIVITY)
    time.sleep(1.0)

    w, h = get_display_width(), get_display_height()
    logger.info("sample: %sx%s", w, h)
    touch_by_selector(By.text("清空日志"))
    wait(By.text_contains("UI自动化测试"), timeout=5.0)

    dump_xml = _TESTS_DIR / "remote_mount_android_sample_dump.xml"
    png = _TESTS_DIR / "remote_mount_android_sample_snapshot.png"
    dump(str(dump_xml))
    snapshot(str(png))
    report = {
        "ok": True,
        "device": device,
        "dump": str(dump_xml),
        "snapshot": str(png),
    }
    (_TESTS_DIR / "remote_mount_android_sample_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    stop_webdriver()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception("android_remote_engine_mount_sample_test failed: %s", e)
        raise
