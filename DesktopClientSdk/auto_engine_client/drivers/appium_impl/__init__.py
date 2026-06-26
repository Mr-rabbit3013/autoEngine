# -*- coding:utf-8 -*-
# Time:2026/3/12
# Author:自动生成
# FileName:__init__.py
# SoftWare:PyCharm
"""
App 端（手机）自动化驱动入口。

使用方式示例：

    from auto_engine_client.drivers.appium_impl import (
        EngineAppiumClient,
        ensure_appium_environment,
    )

    # 1）可选：在启动前检查并（必要时）自动拉起 Appium Server
    ensure_appium_environment(auto_start_server=True)

    # 2）再初始化客户端
    client = EngineAppiumClient()

说明：
- 这里的检查逻辑只负责：
  - 检测本机是否安装了 appium 命令行（Appium 2.x）
  - 检测是否已安装 uiautomator2 插件
  - 检测 Appium Server 是否在指定端口监听，必要时尝试本地拉起
- 如果缺少 Appium 或插件，本模块不会直接帮你执行 npm 安装，而是给出明确的错误提示和安装命令。
"""

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from typing import Tuple

from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.appium_impl.appium_impl import EngineAppiumClient
from auto_engine_client.drivers.appium_impl.env_config import (
    load_android_sdk_env_from_project_config,
)


def _check_appium_cli() -> bool:
    """
    检查本机是否安装了 `appium` 命令行（Appium 2.x）。
    """
    return shutil.which("appium") is not None


def _run_appium_cmd(args: list, timeout: float = 15.0) -> Tuple[int, str]:
    """
    运行 appium 子命令，返回 (exit_code, stdout+stderr)。
    """
    try:
        env = os.environ.copy()
        env["MSYS_NO_PATHCONV"] = "1"
        result = subprocess.run(
            ["appium", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            env=env,
        )
        return result.returncode, (result.stdout or "")
    except Exception as e:  # pragma: no cover - 环境相关错误
        return 1, f"failed to run: appium {' '.join(args)}\n{e}"


def _check_uiautomator2_installed() -> Tuple[bool, str]:
    """
    检查 uiautomator2 是否已安装。

    兼容性说明：
    - Appium 2.x 中，uiautomator2 通常属于 **driver**（不是 plugin）
      常用命令：`appium driver list --installed`
    - 也存在以 plugin 方式安装/管理的场景（历史兼容或自定义）
      常用命令：`appium plugin list`

    返回:
        (已安装?, 原始输出字符串)
    """
    if not _check_appium_cli():
        return False, "appium CLI not found"

    # 1) 优先按 driver 检查（更符合 Appium 2）
    for cmd in (["driver", "list", "--installed"], ["driver", "list"]):
        code, out = _run_appium_cmd(cmd)
        if code == 0:
            return ("uiautomator2" in out.lower()), out

    # 2) 兜底按 plugin 检查（不使用 -v，避免你环境报 Unrecognized arguments）
    for cmd in (["plugin", "list"],):
        code, out = _run_appium_cmd(cmd)
        if code == 0:
            return ("uiautomator2" in out.lower()), out

    # 3) 所有命令都失败，把最后一次输出返回用于排查
    return False, out if isinstance(out, str) else "unknown error"


def _is_appium_server_alive(url: str, timeout: float = 3.0) -> bool:
    """
    通过 /status 接口探测 Appium Server 是否存活。
    """
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            try:
                data = json.loads(resp.read().decode("utf-8"))
            except Exception:
                return True
            # Appium 通常会在 status/capabilities 里返回信息，这里只要能解析就认为是存活
            return isinstance(data, dict)
    except urllib.error.URLError:
        return False
    except Exception:
        return False


def _start_appium_server(
    host: str = "127.0.0.1",
    port: int = 4723,
    base_path: str = "/",
) -> None:
    """
    尝试在本机拉起一个 Appium Server（前提是已安装 appium CLI）。

    备注：
    - 为避免阻塞当前进程，使用 Popen 启动，不做强制守护；
    - 仅做简单的启动命令：appium --address host --port port --base-path base_path
    - 重要：会将当前进程的环境变量传递给子进程，确保 ANDROID_HOME 等变量生效
    """
    cmd = [
        "appium",
        "--address",
        host,
        "--port",
        str(port),
        "--base-path",
        base_path,
    ]
    logger.info(f"尝试启动本地 Appium Server: {' '.join(cmd)}")
    
    # 获取当前环境变量并传递给子进程
    env = os.environ.copy()

    # Git Bash (MSYS2) 会将以 / 开头的参数自动转为 Windows 路径
    # 例如 "/" → "C:/Program Files/Git/"，导致 Appium --base-path 解析失败
    # 设置此环境变量禁止 MSYS 路径转换
    env["MSYS_NO_PATHCONV"] = "1"

    # 确保 Android SDK 环境变量已设置
    sdk_root = load_android_sdk_env_from_project_config()
    if sdk_root:
        env["ANDROID_HOME"] = sdk_root
        env["ANDROID_SDK_ROOT"] = sdk_root
        logger.info(f"[Appium] 启动时将使用 Android SDK: {sdk_root}")
    
    try:
        # 不阻塞当前进程，传递环境变量
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,  # 关键：传递包含 ANDROID_HOME 的环境变量
        )
    except Exception as e:  # pragma: no cover - 环境相关错误
        logger.error(f"启动 Appium Server 失败: {e}")


def ensure_appium_environment(
    host: str = "127.0.0.1",
    port: int = 4723,
    base_path: str = "/",
    auto_start_server: bool = True,
    check_plugin: bool = True,
    wait_seconds: float = 0.0,
) -> None:
    """
    检查并尽量保证 Appium 运行环境可用：

    1. 检查是否安装 appium CLI（appium 2.x）；
    2. 可选：检查是否安装 uiautomator2 插件；
    3. 检查 Server 是否已在 host:port/base_path 上监听；
       - 如未监听且 auto_start_server=True，则尝试本地拉起（子进程启动，不阻塞主进程）；
       - 默认不等待（wait_seconds=0），避免卡住主流程；
         如你希望在这里同步等待，可传入 wait_seconds>0。
    """
    sdk_root = load_android_sdk_env_from_project_config()
    if sdk_root:
        logger.info("[Appium] 已从项目配置加载 Android SDK: %s", sdk_root)

    if not _check_appium_cli():
        raise RuntimeError(
            "未检测到 appium 命令行（Appium 2.x）。\n"
            "请先安装 Appium 2：\n"
            "  npm install -g appium\n"
            "安装完成后可通过命令行验证：\n"
            "  appium -v\n"
        )

    if check_plugin:
        installed, output = _check_uiautomator2_installed()
        if not installed:
            raise RuntimeError(
                "检测到 Appium 未安装 uiautomator2（通常为 Appium 2 的 driver）。\n"
                "请优先执行以下命令安装 driver（Appium 2.x）：\n"
                "  appium driver install uiautomator2\n"
                "安装完成后可通过以下命令校验：\n"
                "  appium driver list --installed\n"
                "\n"
                "如你的环境确实使用 plugin 机制，也可以尝试：\n"
                "  appium plugin install --plugins uiautomator2\n"
                "并用以下命令校验：\n"
                "  appium plugin list\n"
                f"当前输出为：\n{output}"
            )

    status_url = f"http://{host}:{port}{base_path.rstrip('/')}/status"
    if _is_appium_server_alive(status_url):
        logger.info(f"检测到 Appium Server 已在 {status_url} 监听。")
        return

    if not auto_start_server:
        raise RuntimeError(
            f"未检测到正在运行的 Appium Server（探测 URL: {status_url}）。\n"
            "请先在命令行手动启动，例如：\n"
            f"  appium --address {host} --port {port} --base-path {base_path}\n"
        )

    # 尝试本地启动（子进程，不阻塞）
    _start_appium_server(host=host, port=port, base_path=base_path)

    # 默认不等待，避免阻塞主线程；由调用方决定是否要同步等待
    if not wait_seconds or wait_seconds <= 0:
        logger.info(
            f"已触发 Appium Server 启动（非阻塞），稍后可用 /status 校验: {status_url}"
        )
        return

    # 如需要同步等待，再做轮询
    deadline = time.time() + max(wait_seconds, 0)
    while time.time() < deadline:
        if _is_appium_server_alive(status_url):
            logger.info(f"Appium Server 已成功在 {status_url} 启动。")
            return
        time.sleep(1.0)

    raise RuntimeError(
        f"尝试启动 Appium Server 后仍未检测到 {status_url} 存活。\n"
        "请检查终端中的 Appium 日志，或手动执行以下命令排查：\n"
        f"  appium --address {host} --port {port} --base-path {base_path}\n"
    )

