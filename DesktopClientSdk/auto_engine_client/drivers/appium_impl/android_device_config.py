#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:android_device_config.py
# SoftWare:PyCharm
"""
Android 设备信息/配置获取（基于 adb）。

该模块只负责采集设备信息，不依赖 Appium Server 是否启动。
"""

import re
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Tuple


def _run(cmd: list, timeout: float = 10.0) -> Tuple[int, str]:
    try:
        r = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
        )
        return r.returncode, (r.stdout or "")
    except Exception as e:  # pragma: no cover
        return 1, str(e)


def _pick_first_udid(adb_path: str) -> Optional[str]:
    code, out = _run([adb_path, "devices", "-l"], timeout=10.0)
    if code != 0:
        return None
    for line in (out or "").splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        # 形如：R28M701VJTJ device product:... model:... device:...
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    return None


def get_android_device_list(adb_path: str = "adb") -> List[Dict[str, Any]]:
    """
    获取当前 adb 可见的设备列表（用于选择 deviceId/udid 配置）。

    返回结构示例：
    [
      {
        "udid": "R28M701VJTJ",
        "state": "device",   # device/offline/unauthorized/...
        "model": "...",      # 尽量从 `adb devices -l` 提取
        "product": "...",
        "device": "...",
        "transport_id": "...",
      },
      ...
    ]
    """
    if shutil.which(adb_path) is None:
        raise RuntimeError("未检测到 adb 命令。请先安装 Android platform-tools，并确保 adb 在 PATH 中。")

    code, out = _run([adb_path, "devices", "-l"], timeout=10.0)
    if code != 0:
        raise RuntimeError(f"执行 adb devices -l 失败：{out}")

    devices: List[Dict[str, Any]] = []
    for raw in (out or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("List of devices"):
            continue

        parts = line.split()
        if len(parts) < 2:
            continue

        udid = parts[0]
        state = parts[1]
        info: Dict[str, Any] = {"udid": udid, "state": state}

        # 解析 key:value 片段（model:, product:, device:, transport_id: 等）
        for token in parts[2:]:
            if ":" not in token:
                continue
            k, v = token.split(":", 1)
            if k and v:
                info[k] = v

        devices.append(info)

    return devices


def _adb_shell_getprop(adb_path: str, udid: str, prop: str) -> str:
    code, out = _run([adb_path, "-s", udid, "shell", "getprop", prop], timeout=10.0)
    return (out or "").strip() if code == 0 else ""


def _adb_shell_cmd(adb_path: str, udid: str, *args: str) -> str:
    code, out = _run([adb_path, "-s", udid, "shell", *args], timeout=10.0)
    return (out or "").strip() if code == 0 else ""


def get_android_device_config(udid: Optional[str] = None, adb_path: str = "adb") -> Dict[str, Any]:
    """
    获取 Android 设备配置信息（用于生成 Appium capabilities 或做环境诊断）。

    返回字段（尽量稳定、可直接用于 caps）：
    - platformName: Android
    - deviceName: 优先 model，其次 udid
    - udid: 设备序列号
    - platformVersion: Android 版本号（如 13）
    - automationName: UiAutomator2（默认建议）
    - apiLevel / manufacturer / brand / model
    - display: { size, density }
    """
    if shutil.which(adb_path) is None:
        raise RuntimeError("未检测到 adb 命令。请先安装 Android platform-tools，并确保 adb 在 PATH 中。")

    if not udid:
        udid = _pick_first_udid(adb_path)
    if not udid:
        raise RuntimeError("未检测到可用的 Android 设备（adb devices 为空或无 device 状态）。")

    platform_version = _adb_shell_getprop(adb_path, udid, "ro.build.version.release")
    api_level = _adb_shell_getprop(adb_path, udid, "ro.build.version.sdk")
    manufacturer = _adb_shell_getprop(adb_path, udid, "ro.product.manufacturer")
    brand = _adb_shell_getprop(adb_path, udid, "ro.product.brand")
    model = _adb_shell_getprop(adb_path, udid, "ro.product.model")

    # 屏幕尺寸与密度（不一定都有）
    wm_size = _adb_shell_cmd(adb_path, udid, "wm", "size")
    wm_density = _adb_shell_cmd(adb_path, udid, "wm", "density")

    size = ""
    m = re.search(r"Physical size:\s*([0-9]+x[0-9]+)", wm_size)
    if m:
        size = m.group(1)

    density = ""
    m = re.search(r"Physical density:\s*([0-9]+)", wm_density)
    if m:
        density = m.group(1)

    device_name = (model or "").strip() or udid

    return {
        "platformName": "Android",
        "deviceName": device_name,
        "udid": udid,
        "platformVersion": platform_version,
        "automationName": "UiAutomator2",
        "apiLevel": api_level,
        "manufacturer": manufacturer,
        "brand": brand,
        "model": model,
        "display": {
            "size": size,
            "density": density,
        },
    }

