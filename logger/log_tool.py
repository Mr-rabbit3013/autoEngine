# -*- coding: utf-8 -*-
"""
与步骤追踪、截图相关的工具与装饰器。

核心能力：
- `parse_log_docstring`：从函数 docstring 中解析“步骤”和“截图: 开/关”等配置；
- `with_trace_log_steps`：装饰业务函数，在调用时向 `kwargs` 注入：
  - `__trace_log_steps__`: 步骤列表（字符串列表）；
  - `__screenshot_enabled__`: 是否开启截图（布尔）；
  - `__trace_log_base_dir__`: 日志与截图默认落盘根目录。

其中“当前步骤文字”可由 `__trace_log_steps__` 提供，
“执行结果 True/False” 可在业务代码中结合 try/except 自行记录；
本模块提供统一的目录与截图能力，方便后续扩展。
"""

from __future__ import annotations

import os
import re
import uuid
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# 工程根目录（logger 目录的上一级）
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 所有 trace 日志、截图等统一落到“工程根目录/trace_logs”下
DEFAULT_TRACE_LOG_BASE = str(PROJECT_ROOT / "trace_logs")

# 用于在环境变量中读写 trace_id 的键名
TRACE_ID_ENV_KEY = "TRACE_ID"


def _generate_trace_id() -> str:
    """
    生成一个新的 trace_id。

    形式：形如 20250303_120001_ab12cd34 的时间 + 短 UUID 片段。
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    rand = uuid.uuid4().hex[:8]
    return f"{ts}_{rand}"


def set_new_trace_id() -> str:
    """
    生成一个新的 trace_id，并写入到当前进程的环境变量中。

    返回:
        str: 新的 trace_id。
    """
    trace_id = _generate_trace_id()
    os.environ[TRACE_ID_ENV_KEY] = trace_id
    return trace_id


def get_trace_id(auto_create: bool = True) -> Optional[str]:
    """
    获取当前的 trace_id（从环境变量中读取）。

    参数:
        auto_create: 若环境变量中不存在 trace_id，是否自动生成一个新的并写入。

    返回:
        str | None: 当前的 trace_id；当 auto_create=False 且不存在时返回 None。
    """
    trace_id = os.environ.get(TRACE_ID_ENV_KEY, "").strip()
    if trace_id:
        return trace_id

    if not auto_create:
        return None

    return set_new_trace_id()


def _sanitize_name(name: str, default: str = "default") -> str:
    """将 trace_id 或步骤名等转换为安全的目录 / 文件名片段。"""
    name = (name or "").strip()
    if not name:
        return default
    # 将非字母数字与下划线全部替换为下划线，保证在各平台可用
    return re.sub(r"[^0-9A-Za-z_]+", "_", name)


def get_trace_dir(trace_id: str, base_dir: str = DEFAULT_TRACE_LOG_BASE) -> Path:
    """
    根据 trace_id 获取（并创建）对应的落盘目录。

    - 会将 trace_id 中的非法字符统一替换为下划线；
    - 确保目录已创建后再返回 Path。
    """
    base = Path(base_dir)
    trace_name = _sanitize_name(trace_id, default="trace")
    path = base / trace_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def _capture_system_screenshot(target_path: Path) -> None:
    """
    使用操作系统自带能力进行全屏截图，兼容 Windows 与 macOS。

    - macOS: 调用 `screencapture`；
    - Windows: 调用 PowerShell + .NET 截取主屏幕。
    遇到异常时静默失败，不中断主流程。
    """
    try:
        system = platform.system().lower()
        if system == "darwin":
            # macOS: 使用系统自带 screencapture
            subprocess.run(
                ["screencapture", "-x", str(target_path)],
                check=False,
            )
        elif system == "windows":
            # Windows: 使用 PowerShell + System.Drawing 截图到指定文件
            ps_script = f"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap($bounds.Width, $bounds.Height)
$graphics = [System.Drawing.Graphics]::FromImage($bmp)
$graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$bmp.Save('{str(target_path).replace("'", "''")}')
"""
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    ps_script,
                ],
                check=False,
            )
        else:
            # 其他系统暂不强制实现，保持兼容性
            return
    except Exception:
        # 截图失败不影响主流程
        return


def save_system_screenshot_to_trace_dir(
    trace_id: str,
    screenshot_name: str,
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
) -> Optional[Path]:
    """
    使用系统截图能力，对当前屏幕截图，并保存到 trace 目录中。

    参数:
        trace_id: 本次追踪 ID；
        screenshot_name: 截图文件名中的逻辑名称（会参与生成最终文件名）；
        base_dir: trace 根目录。
    """
    trace_dir, file_path = _build_screenshot_path(
        trace_id=trace_id,
        step_label=screenshot_name or "screenshot",
        base_dir=base_dir,
    )
    trace_dir.mkdir(parents=True, exist_ok=True)
    _capture_system_screenshot(file_path)
    return file_path if file_path.exists() else None


def _capture_adb_screenshot(device_id: str, target_path: Path) -> None:
    """
    通过 adb 对指定设备进行全屏截图，并将图片保存到 target_path。

    - device_id 为空时不做任何事；
    - 要求本机已安装 adb 且设备已连接。
    """
    if not device_id:
        return

    try:
        # 使用 adb exec-out screencap -p 将 PNG 数据直接输出到 stdout
        proc = subprocess.run(
            ["adb", "-s", device_id, "exec-out", "screencap", "-p"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if proc.stdout:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(proc.stdout)
    except Exception:
        # 截图失败不影响主流程
        return


def save_adb_screenshot_to_trace_dir(
    trace_id: str,
    screenshot_name: str,
    device_id: str,
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
) -> Optional[Path]:
    """
    使用 adb 对指定设备截图，并保存到 trace 目录中。

    参数:
        trace_id: 本次追踪 ID；
        screenshot_name: 截图文件名中的逻辑名称；
        device_id: adb 设备 ID（通过装饰器参数传入，默认为空）。
    """
    if not device_id:
        return None

    trace_dir, file_path = _build_screenshot_path(
        trace_id=trace_id,
        step_label=screenshot_name or "screenshot",
        base_dir=base_dir,
    )
    trace_dir.mkdir(parents=True, exist_ok=True)
    _capture_adb_screenshot(device_id=device_id, target_path=file_path)
    return file_path if file_path.exists() else None


def append_trace_log(
    message: str,
    trace_id: Optional[str] = None,
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
) -> Path:
    """
    将一行 trace 日志追加写入到对应 trace_id 目录下的 trace.log 文件中。
    """
    if not trace_id:
        trace_id = get_trace_id(auto_create=True)
    if not trace_id:
        # 理论上不会到这里，兜底直接返回根目录
        trace_id = "unknown"

    trace_dir = get_trace_dir(trace_id, base_dir=base_dir)
    log_file = trace_dir / "trace.log"

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
    line = f"[{ts}] [trace_id={trace_id}] {message}\n"

    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(line)

    return log_file


def parse_log_docstring(doc: Optional[str]) -> Dict[str, Any]:
    """
    从 docstring 中解析步骤与截图开关。

    约定格式示例：

    \"\"\"
    步骤:
      1. 打开页面
      2. 点击按钮
    截图: 开
    \"\"\"

    返回:
        {
            "steps": List[str],           # 解析出的步骤行（去掉前后空白）
            "screenshot_enabled": bool,   # 截图: 开/关（默认 False）
        }
    """
    if not doc:
        return {"steps": [], "screenshot_enabled": False}

    lines = [line.strip() for line in doc.splitlines()]

    steps: List[str] = []
    screenshot_enabled = False
    in_steps_section = False

    for line in lines:
        if not line:
            continue

        # 步骤开头行，可能为 “步骤:” 或 “步骤: 一步”
        if line.startswith("步骤"):
            # 形如 “步骤: 一步” 的单行写法
            if ":" in line:
                after = line.split(":", 1)[1].strip()
                if after:
                    steps.append(after)
            in_steps_section = True
            continue

        # 截图配置行，如 “截图: 开” / “截图: 关”
        if line.startswith("截图"):
            if ":" in line:
                value = line.split(":", 1)[1].strip()
            else:
                value = ""
            if not value:
                screenshot_enabled = False
            else:
                # 支持“开/关”、“是/否”、英文 on/off/true/false/yes/no
                normalized = value.lower()
                if (
                    value.startswith("开")
                    or value.startswith("是")
                    or normalized in {"on", "true", "yes", "y", "1"}
                ):
                    screenshot_enabled = True
                else:
                    screenshot_enabled = False

            # 截图段落出现后，不再继续累积步骤
            in_steps_section = False
            continue

        # 步骤正文行：保持原有编号格式，如 “1. 打开页面”
        if in_steps_section:
            steps.append(line)

    return {"steps": steps, "screenshot_enabled": screenshot_enabled}


def _build_screenshot_path(
    trace_id: str,
    step_label: str,
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
) -> Tuple[Path, Path]:
    """构造截图文件最终路径，并确保 trace 目录存在。"""
    trace_dir = get_trace_dir(trace_id, base_dir=base_dir)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    safe_step = _sanitize_name(step_label, default="step")
    file_name = f"{ts}_{safe_step}.png"
    return trace_dir, trace_dir / file_name


def save_screenshot_to_trace_dir(
    web_page: Any,
    trace_id: str,
    step_label: str,
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
    full_page: bool = False,
) -> Optional[Path]:
    """
    使用浏览器对象截图，并将图片保存到 trace 目录中。

    - 优先尝试 DrissionPage 的 `get_screenshot(as_bytes=True, ...)`；
    - 若不可用，则尽量兼容 Selenium 的 `get_screenshot_as_file` / `save_screenshot` 等。

    返回:
        Path | None  实际落盘的图片路径；失败时返回 None。
    """
    if web_page is None:
        return None

    trace_dir, file_path = _build_screenshot_path(
        trace_id=trace_id,
        step_label=step_label,
        base_dir=base_dir,
    )

    try:
        # 1. DrissionPage 风格：get_screenshot(as_bytes=True, full_page=...)
        if hasattr(web_page, "get_screenshot"):
            try:
                # 尽量以字节形式拿到，再由本函数落盘，避免依赖实现内部路径
                kwargs = {"as_bytes": True}
                # 某些实现可能不支持 full_page 参数，因此单独放在 try 中
                try:
                    kwargs["full_page"] = full_page
                except TypeError:
                    # 参数不支持时忽略
                    pass

                data = web_page.get_screenshot(**kwargs)  # type: ignore[arg-type]
                if isinstance(data, (bytes, bytearray)):
                    file_path.write_bytes(data)
                else:
                    # 若返回非字节对象，可能已经自行落盘；此时保留原行为
                    # 如返回路径字符串，则尝试重命名到目标位置
                    if isinstance(data, str):
                        src = Path(data)
                        if src.exists():
                            src.replace(file_path)
            except TypeError:
                # 参数不兼容时，退化为类似 Selenium 的 path 调用
                ok = web_page.get_screenshot(str(file_path))  # type: ignore[call-arg]
                if not ok and hasattr(web_page, "get_screenshot_as_file"):
                    web_page.get_screenshot_as_file(str(file_path))  # type: ignore[call-arg]

        # 2. Selenium 风格：get_screenshot_as_file / save_screenshot
        elif hasattr(web_page, "get_screenshot_as_file"):
            web_page.get_screenshot_as_file(str(file_path))  # type: ignore[call-arg]
        elif hasattr(web_page, "save_screenshot"):
            web_page.save_screenshot(str(file_path))  # type: ignore[call-arg]
        else:
            return None

    except Exception:
        # 不抛给上层，避免在日志/截图过程中影响主流程
        return None

    return file_path if file_path.exists() else None


def with_trace_log_steps(
    base_dir: str = DEFAULT_TRACE_LOG_BASE,
    *,
    steps_from_doc: Any = True,
    screenshot_from_doc: Any = True,
    issnapshot: bool = False,
    device_id: str = "",
    device_type: str = "pc",
    **_: Any,
):
    """
    装饰器：为被装饰函数自动注入步骤、截图开关及落盘目录信息，
    并在每次调用时自动将调用信息写入本地 trace 日志文件。

    使用示例::

        @with_trace_log_steps()
        def run_case(**kwargs):
            \"\"\"步骤:
              1. 打开页面
              2. 点击按钮
            截图: 开
            \"\"\"
            steps = kwargs["__trace_log_steps__"]
            screenshot_enabled = kwargs["__screenshot_enabled__"]
            base_dir = kwargs["__trace_log_base_dir__"]
            ...

    参数:
        base_dir:             默认的 trace 日志与截图根目录；
        steps_from_doc:       True/False 表示是否从 docstring 解析步骤；
                              若为字符串，则同时会在日志中输出该字符串作为“当前步骤描述”；
        screenshot_from_doc:  True/False 表示是否从 docstring 解析截图开关；
                              若为字符串，则作为截图文件名的逻辑名称；
        issnapshot:           是否在每次调用时触发一次截图（全屏）。
        device_id:            adb 设备 ID；当 device_type 为 'phone' 时使用 adb 截图。
        device_type:          'phone' 表示走 adb 截图模式；其他值（如 'pc'）走系统截图方式。
    """
    from functools import wraps

    def decorator(func):
        # 是否需要根据 docstring 解析配置
        enable_steps_from_doc = bool(steps_from_doc)
        enable_screenshot_from_doc = bool(screenshot_from_doc)

        # 装饰时预解析一次 docstring，避免每次调用重复解析
        doc_options = (
            parse_log_docstring(func.__doc__)
            if (enable_steps_from_doc or enable_screenshot_from_doc)
            else {"steps": [], "screenshot_enabled": False}
        )

        @wraps(func)
        def wrapper(*args, **kwargs):
            # 步骤列表
            if enable_steps_from_doc:
                kwargs.setdefault("__trace_log_steps__", doc_options.get("steps", []))

            # 截图开关
            if enable_screenshot_from_doc:
                kwargs.setdefault(
                    "__screenshot_enabled__",
                    bool(doc_options.get("screenshot_enabled", False)),
                )

            # 落盘根目录
            kwargs.setdefault("__trace_log_base_dir__", base_dir)

            # 获取 / 生成 trace_id，并记录调用日志
            trace_id = get_trace_id(auto_create=True)
            steps = kwargs.get("__trace_log_steps__", [])
            screenshot_enabled = kwargs.get("__screenshot_enabled__", False)

            # steps_from_doc 为字符串时，优先将其作为“当前步骤文字”写入日志；
            # 否则退回到 docstring 中解析到的步骤列表。
            if isinstance(steps_from_doc, str) and steps_from_doc.strip():
                step_text_for_log = steps_from_doc.strip()
            else:
                step_text_for_log = " | ".join(steps) if steps else ""

            append_trace_log(
                message=(
                    f"FUNCTION {func.__name__} "
                    f"[step='{step_text_for_log}', screenshot_enabled={screenshot_enabled}] "
                    f"CALLED"
                ),
                trace_id=trace_id,
                base_dir=base_dir,
            )

            # 根据参数决定是否触发一次截图；
            # 当 device_type 为 'phone' 且提供 device_id 时走 adb 截图，否则使用系统截图。
            if issnapshot:
                screenshot_name = (
                    screenshot_from_doc
                    if isinstance(screenshot_from_doc, str) and screenshot_from_doc.strip()
                    else func.__name__
                )
                if device_type.lower() == "phone" and device_id:
                    screenshot_path = save_adb_screenshot_to_trace_dir(
                        trace_id=trace_id,
                        screenshot_name=screenshot_name,
                        device_id=device_id,
                        base_dir=base_dir,
                    )
                else:
                    screenshot_path = save_system_screenshot_to_trace_dir(
                        trace_id=trace_id,
                        screenshot_name=screenshot_name,
                        base_dir=base_dir,
                    )
                append_trace_log(
                    message=f"SNAPSHOT {func.__name__} file={screenshot_path}",
                    trace_id=trace_id,
                    base_dir=base_dir,
                )

            try:
                result = func(*args, **kwargs)
                append_trace_log(
                    message=f"SUCCESS {func.__name__}",
                    trace_id=trace_id,
                    base_dir=base_dir,
                )
                return result
            except Exception as e:
                # 异常时强制保存一张错误截图，文件名为 error + screenshot_from_doc
                error_screenshot_name = (
                    f"error_{screenshot_from_doc}"
                    if isinstance(screenshot_from_doc, str)
                    and screenshot_from_doc.strip()
                    else f"error_{func.__name__}"
                )
                if device_type.lower() == "phone" and device_id:
                    error_screenshot_path = save_adb_screenshot_to_trace_dir(
                        trace_id=trace_id,
                        screenshot_name=error_screenshot_name,
                        device_id=device_id,
                        base_dir=base_dir,
                    )
                else:
                    error_screenshot_path = save_system_screenshot_to_trace_dir(
                        trace_id=trace_id,
                        screenshot_name=error_screenshot_name,
                        base_dir=base_dir,
                    )
                append_trace_log(
                    message=(
                        f"ERROR {func.__name__} "
                        f"[exception={type(e).__name__}: {e}, "
                        f"error_screenshot={error_screenshot_path}]"
                    ),
                    trace_id=trace_id,
                    base_dir=base_dir,
                )
                raise

        return wrapper

    return decorator

