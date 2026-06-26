# -*- coding:utf-8 -*-
# Time:7/24/25 AM11:39
# Author:秋田
# FileName:__init__.py.py
# SoftWare:PyCharm
import json
import subprocess
import sys
from typing import List, Dict, Tuple

from auto_engine_client.logger import logger

try:
    from packaging.requirements import Requirement
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "packaging"])
    from packaging.requirements import Requirement


# ---------- 辅助 ----------
def _freeze_once() -> Dict[str, str]:
    """只执行一次 pip freeze，返回 {name_lower: version}"""
    lines = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"], text=True
    ).splitlines()
    return {
        line.split("==")[0].lower(): line.split("==")[1]
        for line in lines
        if "==" in line
    }


# ---------- 主接口 ----------
def ensure_packages_no_change(
        package_arrays: str,
) -> None:
    """
    仅安装 **当前环境中缺失** 的包。
    已安装的包无论版本如何均保持不变（不升级、不降级）。
    """
    try:
        packages = json.loads(package_arrays)
        installed = _freeze_once()
        to_install = []
        for raw in packages:
            req = Requirement(raw)
            if req.name.lower() not in installed:
                # 缺失 → 需要安装
                to_install.append(raw)
            # 已存在 → 直接忽略，不做任何版本比较
        if not to_install:
            print("所有包均已安装，无需改动。")
            return
        print("即将安装缺失包：", to_install)
        for install_pkg in to_install:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", install_pkg]
            )
    except BaseException as e:
        logger.error(e)
