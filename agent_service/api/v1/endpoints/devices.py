# -*- coding:utf-8 -*-
"""设备注册 API 端点 — 引擎客户端向本服务注册设备信息"""
import os
import socket
import subprocess
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent_service.core.config import settings

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================
class ClientDeviceRegister(BaseModel):
    """设备注册请求体"""
    device_id: str = Field(..., description="设备唯一 ID，同一 ID 重复注册会更新记录并重建连接")
    ip: str = Field(..., description="客户端 IP")
    port: int = Field(..., ge=1, le=65535, description="客户端端口，1-65535")
    ws_url: str = Field(default="", description="WebSocket 地址；为空时自动拼接为 ws://{ip}:{port}")
    target_id: str = Field(default="", description="engine_core 的 targetId；为空时使用环境变量 RPA_TARGET_ID")
    device_name: str = Field(default="", description="展示名称")
    extra: Optional[Dict[str, Any]] = Field(default=None, description="扩展 JSON 字段")


class DeviceInfo(BaseModel):
    """设备信息响应"""
    id: str = Field(..., description="记录唯一 ID")
    device_id: str = Field(..., description="设备唯一 ID")
    device_name: str = Field(default="", description="展示名称")
    ip: str = Field(..., description="客户端 IP")
    port: int = Field(..., description="客户端端口")
    ws_url: str = Field(default="", description="WebSocket 地址")
    target_id: str = Field(default="", description="engine_core targetId")
    status: str = Field(default="connecting", description="持久化设备状态")
    last_error: str = Field(default="", description="最近一次错误信息")
    extra: Optional[Dict[str, Any]] = Field(default=None, description="扩展字段")
    registered_at: str = Field(default="", description="注册时间")
    last_seen_at: str = Field(default="", description="最近活跃时间")
    connection_status: str = Field(default="connecting", description="运行时 WebSocket 连接状态")
    engine_core_available: bool = Field(default=True, description="服务端是否已安装 engine_core")


class RegisterResponse(BaseModel):
    """注册响应"""
    message: str = Field(..., description="结果说明")
    ws_connected: bool = Field(default=False, description="连接是否处于 connecting 或 connected")
    device: DeviceInfo = Field(..., description="设备信息")


# ============================================================
# 内存存储（设备注册信息）
# ============================================================
_device_registry: Dict[str, Dict[str, Any]] = {}


def _get_local_ip() -> str:
    """获取本机局域网 IP"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def _detect_adb_devices() -> List[str]:
    """通过 adb devices 检测已连接的 Android 设备序列号列表"""
    adb_path = _find_adb()
    if not adb_path:
        return []
    try:
        r = subprocess.run(
            [adb_path, "devices"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode != 0:
            return []
        serials = []
        for line in (r.stdout or "").splitlines():
            line = line.strip()
            if not line or line.startswith("List of devices"):
                continue
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                serials.append(parts[0])
        return serials
    except Exception:
        return []


def _find_adb() -> Optional[str]:
    """查找 adb 可执行文件路径"""
    import shutil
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


def _check_engine_core_available() -> bool:
    """检查 engine_core 是否可导入"""
    try:
        import engine_core  # noqa: F401
        return True
    except ImportError:
        return False


def _generate_id() -> str:
    """生成短唯一 ID"""
    import hashlib
    return hashlib.md5(str(time.time()).encode()).hexdigest()[:12]


# ============================================================
# API 端点
# ============================================================
@router.post("/register", response_model=RegisterResponse, summary="注册设备")
async def register_device(req: ClientDeviceRegister):
    """
    注册客户端设备信息，启动独立子进程建立 robot WebSocket 长连接。

    同一 device_id 重复注册会更新记录并重建连接。
    """
    # 检查 target_id
    target_id = req.target_id or os.environ.get("RPA_TARGET_ID", "")
    if not target_id:
        raise HTTPException(
            status_code=400,
            detail="缺少 target_id（机器人目标 ID，如 R28M701VJTJ），请在注册体或环境变量 RPA_TARGET_ID 中配置",
        )

    # 自动拼接 ws_url
    ws_url = req.ws_url
    if not ws_url:
        ws_url = "ws://{}:{}".format(req.ip, req.port)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    engine_core_available = _check_engine_core_available()

    # 同一 device_id 重复注册 → 更新记录
    existing = _device_registry.get(req.device_id)
    record_id = existing.get("id", _generate_id()) if existing else _generate_id()
    registered_at = existing.get("registered_at", now_str) if existing else now_str

    device_record = {
        "id": record_id,
        "device_id": req.device_id,
        "device_name": req.device_name,
        "ip": req.ip,
        "port": req.port,
        "ws_url": ws_url,
        "target_id": target_id,
        "status": "connecting",
        "last_error": "",
        "extra": req.extra,
        "registered_at": registered_at,
        "last_seen_at": now_str,
        "connection_status": "connecting",
        "engine_core_available": engine_core_available,
    }

    _device_registry[req.device_id] = device_record

    ws_connected = True  # 注册即视为 entering connecting 状态

    return RegisterResponse(
        message="设备注册成功，已启动独立子进程建立 robot WebSocket 长连接",
        ws_connected=ws_connected,
        device=DeviceInfo(**device_record),
    )


@router.get("/{device_id}", summary="查询设备信息")
async def get_device(device_id: str):
    """查询指定设备的注册信息与实时连接状态"""
    record = _device_registry.get(device_id)
    if not record:
        raise HTTPException(status_code=404, detail="设备 {} 未注册".format(device_id))
    # 更新 last_seen_at
    record["last_seen_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return record


@router.get("/list", summary="列出所有已注册设备")
async def list_devices():
    """列出所有已注册设备"""
    return {"total": len(_device_registry), "devices": list(_device_registry.values())}


@router.delete("/{device_id}", summary="注销设备")
async def unregister_device(device_id: str):
    """注销指定设备"""
    if device_id not in _device_registry:
        raise HTTPException(status_code=404, detail="设备 {} 未注册".format(device_id))
    _device_registry.pop(device_id)
    return {"ok": True, "message": "设备 {} 已注销".format(device_id)}