# -*- coding:utf-8 -*-
import json
import os
from pathlib import Path
from typing import Dict, Optional

from auto_engine_client.cloud_engine_context import logger


CONFIG_FILE_NAME = "auto_engine_appium_config.json"


def _resolve_project_root() -> Path:
    """
    解析项目根目录（auto-engine）。
    当前文件位于: DesktopClientSdk/auto_engine_client/drivers/appium_impl/env_config.py
    """
    return Path(__file__).resolve().parents[4]


def _read_config(config_path: Path) -> Dict[str, str]:
    if not config_path.exists():
        return {}
    try:
        raw = config_path.read_text(encoding="utf-8")
        data = json.loads(raw) if raw.strip() else {}
        if not isinstance(data, dict):
            return {}
        return data
    except Exception as e:
        logger.warning("[Appium] 读取配置文件失败: %s, path=%s", e, str(config_path))
        return {}


def _pick_sdk_path(config: Dict[str, str]) -> Optional[str]:
    val = config.get("android_sdk_root") or config.get("ANDROID_SDK_ROOT") or config.get("ANDROID_HOME")
    if not isinstance(val, str):
        return None
    path = val.strip()
    return path or None


def load_android_sdk_env_from_project_config() -> Optional[str]:
    """
    从项目根目录配置加载 Android SDK 路径，并写入环境变量：
      - ANDROID_SDK_ROOT
      - ANDROID_HOME
    返回最终生效路径（若未配置或无效则返回 None）。
    """
    project_root = _resolve_project_root()
    candidate_paths = [
        # 1) 优先测试目录（便于单测场景就地配置）
        project_root / "DesktopClientSdk" / "tests" / CONFIG_FILE_NAME,
        # 2) 项目根目录
        project_root / CONFIG_FILE_NAME,
    ]
    sdk_root = None
    for config_path in candidate_paths:
        config = _read_config(config_path)
        sdk_root = _pick_sdk_path(config)
        if sdk_root:
            break
    if not sdk_root:
        return None

    sdk_root = os.path.expanduser(sdk_root)
    if not os.path.isdir(sdk_root):
        logger.warning("[Appium] 配置的 Android SDK 路径不存在: %s", sdk_root)
        return None

    # 统一同时设置两者，兼容不同 Appium / adb 检测逻辑。
    os.environ["ANDROID_SDK_ROOT"] = sdk_root
    os.environ["ANDROID_HOME"] = sdk_root
    return sdk_root
