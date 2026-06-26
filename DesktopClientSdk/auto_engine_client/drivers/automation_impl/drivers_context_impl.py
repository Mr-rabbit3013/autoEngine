# -*- coding:utf-8 -*-
# Time:4/3/25 AM11:04
# Author:秋田
# FileName:drivers_context_impl.py
# SoftWare:PyCharm
import json
import re
import shlex
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import unicodedata
from typing import Dict
import os
import sys
import ctypes
import winreg
import psutil
import win32gui
import win32con
import win32process
import bee_uiautomation as uiauto
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.automation_impl.ms_app_manager import get_all_installed_apps
from bee_uiautomation import PropertyId, AccessibleState, Control, EditControl, \
    ListControl, MouseEventFlag, SetCursorPos, GetScreenSize, Keys, DataItemControl, ComboBoxControl, DocumentControl, \
    CustomControl, MenuControl, MenuBarControl, MenuItemControl, SpecialKeyNames
from auto_engine_client.error.target_not_found_error import TargetNotFoundError

# 尝试导入 pycaw，用于控制系统音量（无需管理员权限）
try:
    from ctypes import cast, POINTER
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore
    from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize, CoInitializeEx, \
        COINIT_APARTMENTTHREADED  # type: ignore

    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False
    logger.warning("pycaw 未安装，系统静音功能可能无法正常工作。请使用 'pip install pycaw' 安装。")

WHEEL_DELTA = 120  # 每格滚动单位


def escape_sendkeys(text: str) -> str:
    """
    将普通 { 和 } 转义为 {{} / {}},
    但保留 {SpecialKeyName} 形式的关键字不变。
    """
    # 预先把所有合法的 key 拿出来，省得每次循环查 dict
    allowed = set(SpecialKeyNames.keys())

    def _escape_custom_braces(input_str):
        # 使用正则表达式来查找 {任意字符串} 并替换为 {{}任意字符串{}}
        # 这里的 (.*?) 是一个非贪婪匹配，它会匹配尽可能少的字符
        return re.sub(r'\{(.*?)\}', r'{{}\1{}}', input_str)

    def _repl(m: re.Match[str]) -> str:
        inner = m.group(1)  # 去掉外层花括号后的内容
        result = m.group(0) if inner in allowed else m.group(0)
        return _escape_custom_braces(result)

    # 匹配最外层的花括号对
    return re.sub(r'\{([^}]*)\}', _repl, text)


def extract_list_headers(list_control):
    """
    提取 ListControl 的表头信息。
    :param list_control: ListControl 对象
    :return: 表头列的文本列表（以分号分隔）
    """
    headers = []

    # 查找 HeaderControl
    header_control = list_control.GetFirstChildControl()
    if not header_control:
        print("未找到表头控件 (HeaderControl)。")
        return ""

    # 遍历 HeaderControl 中的 HeaderItem 控件
    for header_item in header_control.GetChildren():
        if header_item.ControlTypeName == "HeaderItemControl":
            header_text = header_item.Name
            if header_text:
                headers.append(header_text)
                print(f"表头内容: {header_text}")

    return ";".join(headers) if headers else ""


def get_control_property(control, property_id):
    """
    获取控件的指定属性值。
    :param control: 控件对象
    :param property_id: 属性 ID
    :return: 属性值（如果为空则返回空字符串）
    """
    if isinstance(control, Control):
        try:
            property_value = control.GetPropertyValue(property_id)
            return property_value if property_value is not None else ""
        except Exception as e:
            print(f"获取属性失败: {e}")
            return ""
    return ""


def convert_accessibility_flags(status):
    """
    将 Accessibility 状态转换为布尔属性字典。
    :param status: Accessibility 状态位掩码
    :return: 包含布尔属性的字典
    """

    return {
        "@checkable": bool(status & (AccessibleState.Checked | AccessibleState.Mixed)),
        "@checked": bool(status & AccessibleState.Checked),
        "@enabled": not bool(status & AccessibleState.Unavailable),
        "@focusable": bool(status & AccessibleState.Focusable),
        "@focused": bool(status & AccessibleState.Focused),
        "@long-clickable": bool(status & AccessibleState.Pressed),
        "@editable": not bool(status & AccessibleState.ReadOnly),
    }


def generate_fast_hash(dictionary):
    """
    快速生成字典的哈希值。
    :param dictionary: 字典对象
    :return: 哈希值
    """
    items = tuple(sorted(dictionary.items()))
    return hash(items)


def is_control_clickable(control):
    rect = control.BoundingRectangle
    if rect.left == 0 and rect.top == 0 and rect.right == 0 and rect.bottom == 0:
        return False
    try:
        if control.GetPattern(uiauto.PatternId.InvokePattern) or control.GetPattern(uiauto.PatternId.TogglePattern):
            return True
    except Exception:
        pass
    return False


def serialize_control_to_dict(app_name, control, depth=0):
    """
    将控件序列化为字典格式。
    :param app_name: 应用程序名称
    :param control: 控件对象
    :param depth: 当前控件深度
    :return: 原始数据字典和精简数据字典
    """
    try:
        # 检查控件是否可见
        status = control.GetPropertyValue(PropertyId.LegacyIAccessibleStateProperty)
        visible = (AccessibleState.Invisible & status != AccessibleState.Invisible)
        if not visible or control is None:
            return None, None

        # 获取控件的基本属性
        rect = control.BoundingRectangle
        description = ""

        # 获取描述信息
        desc_value = get_control_property(control, PropertyId.LegacyIAccessibleDescriptionProperty)
        desc_helper = get_control_property(control, PropertyId.LegacyIAccessibleHelpProperty)

        if desc_helper:
            description = desc_helper
        if desc_value:
            description = desc_value
        # 如果是 ListControl，尝试提取表头信息
        if isinstance(control, ListControl):
            try:
                table_headers = extract_list_headers(control)
                if table_headers:
                    description = table_headers
            except BaseException as e:
                logger.error(e)

        is_click_able = is_control_clickable(control)
        # 构建精简字典并剔除空值
        compact_dict = {
            "@packageName": str(app_name) if app_name else None,
            "@Name": repr(control.Name) if control.Name else None,
            "@text": get_control_property(control, PropertyId.LegacyIAccessibleNameProperty),
            "@tag": control.ClassName if control.ClassName else None,
            "@content-desc": description if description else None,
            "@class": control.ControlTypeName if control.ControlTypeName else None,
            "@resource-id": control.AutomationId if control.AutomationId else None,
            "@bounds": f"[{rect.left},{rect.top}][{rect.right},{rect.bottom}]",
            "@Depth": depth,
            "@visible": visible,
            "@clickable": bool(is_click_able),

        }
        compact_dict = {k: v for k, v in compact_dict.items() if v is not None and v != ""}

        status_dict = convert_accessibility_flags(status)
        # 添加额外的状态信息和唯一标识符
        status_dict["@uuid"] = generate_fast_hash(compact_dict)

        # 构建完整字典，保留所有原始数据
        full_dict = {
            "@packageName": str(app_name),
            "@Name": repr(control.Name),
            "@text": get_control_property(control, PropertyId.LegacyIAccessibleNameProperty),
            "@tag": control.ClassName,
            "@content-desc": description,
            "@class": control.ControlTypeName,
            "@resource-id": control.AutomationId,
            "@bounds": f"[{rect.left},{rect.top}][{rect.right},{rect.bottom}]",
            "@Depth": depth,
            "@visible": visible,
            "@clickable": bool(is_click_able),
            "LegacyIAccessibleState": status,
            "control": control,
            "ControlType": control.ControlTypeName,
            "Handle": f"0x{control.NativeWindowHandle:X}({control.NativeWindowHandle})",
        }
        compact_dict.update(status_dict)
        full_dict.update(status_dict)
        return full_dict, compact_dict
    except Exception as e:
        print(f"序列化控件失败: {e}")
        return None, None


def serialize_child_controls(app_name, control, depth=0):
    """
    递归序列化控件及其子控件。
    :param app_name: 应用程序名称
    :param control: 控件对象
    :param depth: 当前控件深度
    :return: 完整数据列表和精简数据列表
    """
    full_data, compact_data = serialize_control_to_dict(app_name, control, depth)
    if full_data is None:
        return [], []

    full_children = [full_data]
    compact_children = []

    for child in control.GetChildren():
        child_full, child_compact = serialize_child_controls(app_name, child, depth + 1)
        full_children.extend(child_full)
        compact_children.append(child_compact)
    if len(compact_children) > 0:
        compact_data.update({"children": compact_children})
    return full_children, compact_data


def serialize_window_controls(app_name, root_control, depth=0):
    """
    序列化整个窗口的控件树。
    :param app_name: 应用程序名称
    :param root_control: 根控件对象
    :param depth: 当前控件深度
    :return: 完整数据列表和精简数据列表
    """
    full_data_list = []
    compact_data_list = []

    root__full, root_compact = serialize_control_to_dict(app_name, root_control, depth)

    for child in root_control.GetChildren():
        child_full, child_compact = serialize_control_to_dict(app_name, child, depth)
        if child_full:
            child_full_tree, child_compact_tree = serialize_child_controls(app_name, child, depth + 1)
            full_data_list.append([child_full, child_full_tree])
            if len(child_compact_tree) > 0:
                child_compact.update({"children": child_compact_tree})
            compact_data_list.extend([child_compact])
    if len(compact_data_list) > 0:
        root_compact.update({"children": compact_data_list})
    return full_data_list, root_compact


def CaptureControl(path):
    import os
    r = uiauto.GetRootControl()
    depth = 0
    name, ext = os.path.splitext(path)
    savePath = name + '_p' * depth + ext
    if r.CaptureToImage(savePath):
        logger.info('capture image: ' + savePath)
    return savePath


class UiAutoDumpService(threading.Thread):
    DEF_MAS_COAST_TIME = 3
    uiauto.TIME_OUT_SECOND = 3

    def __init__(self):
        threading.Thread.__init__(self)
        self.is_running = True
        self.dump_dict = {}
        self.dump_page_dict = {}
        self.current_app = ""
        self.read_time = time.time()
        self.is_dump_has_read = False
        uiauto.SetGlobalSearchTimeout(2)
        self.install_apps = None  # 初始化为None，将在后台线程中加载
        self._install_apps_future = None  # 保存Future对象
        # 使用线程池异步加载已安装应用列表，避免阻塞主线程
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._install_apps_future = self._executor.submit(get_all_installed_apps)
        self.original_volume = None  # 保存原始音量级别
        self.narrator_original_volume = None  # 保存讲述人进程的原始音量级别

    @staticmethod
    def _is_valid_window_control(control) -> bool:
        if not control:
            return False
        rect = getattr(control, "BoundingRectangle", None)
        if not rect:
            return False
        return rect.width() * rect.height() != 0

    @staticmethod
    def _normalize_window_name(control_name: str, fallback: str = "unknown_window") -> str:
        if not control_name:
            return fallback
        normalized = re.sub(r'[\u200B\u200C\u200D\uFEFF]', '', control_name).strip()
        return normalized or fallback

    @staticmethod
    def _resolve_process_id(control) -> str:
        try:
            pid = getattr(control, "ProcessId", None)
            return str(pid) if pid not in (None, "", 0) else "unknown_process_id"
        except Exception:
            return "unknown_process_id"

    @staticmethod
    def _collect_process_tree_pids(pid: str) -> set:
        """
        基于前台进程 PID 收集其子进程 PID（递归），用于多进程应用抓全窗口。
        """
        pids = set()
        if not pid or pid in ("unknown_process_id", "0"):
            return pids
        try:
            root_pid = int(pid)
        except Exception:
            return pids

        pids.add(str(root_pid))
        try:
            parent = psutil.Process(root_pid)
            for child in parent.children(recursive=True):
                pids.add(str(child.pid))
        except Exception:
            # 权限/进程退出等情况：至少返回根进程 pid
            pass
        return pids

    @staticmethod
    def _unique_window_key(base_name: str, existing_keys: Dict) -> str:
        if base_name not in existing_keys:
            return base_name
        index = 2
        while f"{base_name}#{index}" in existing_keys:
            index += 1
        return f"{base_name}#{index}"

    def find_pane_control(self):
        try:
            forcesControls = uiauto.GetForegroundControl()
            if not self._is_valid_window_control(forcesControls):
                return {}, {}

            foreground_name = self._normalize_window_name(forcesControls.Name)
            foreground_handle = getattr(forcesControls, "NativeWindowHandle", None)
            process_id = self._resolve_process_id(forcesControls)
            process_pid_set = self._collect_process_tree_pids(process_id)

            controls = []
            # 先加入前台窗口本体
            controls.append(forcesControls)

            start = time.time()
            root_controls = uiauto.GetRootControl().GetChildren()
            print('GetChild coast time' + str(time.time() - start))

            for control in root_controls:
                if not self._is_valid_window_control(control):
                    continue
                # 同句柄重复则跳过
                if foreground_handle is not None and getattr(control, "NativeWindowHandle", None) == foreground_handle:
                    continue
                # 只取前台应用进程树对应的窗口（优先按进程 PID 过滤，避免任务栏/后台窗口）
                control_pid = self._resolve_process_id(control)
                if process_pid_set:
                    if control_pid not in process_pid_set:
                        continue
                else:
                    # 兜底：如果 PID 解析/进程树失败，则退回“同名窗口”策略
                    control_name = self._normalize_window_name(control.Name)
                    if control_name != foreground_name:
                        continue
                controls.append(control)

            result: Dict = {}
            dump_result: Dict = {}
            for control in controls:
                app_name = foreground_name
                window_name = self._normalize_window_name(control.Name)
                process_id = self._resolve_process_id(control)

                pane_control, dump_pane_control = serialize_window_controls(app_name, control)
                if isinstance(pane_control, dict):
                    pane_control["@process_id"] = process_id
                if isinstance(dump_pane_control, dict):
                    dump_pane_control["@process_id"] = process_id

                window_key = self._unique_window_key(window_name, result)
                result[window_key] = pane_control
                dump_result[window_key] = dump_pane_control
                self.is_dump_has_read = True

            return result, dump_result
        except Exception as e:
            print(f"Error in find_pane_control: {e}")
            return {}, {}

    def run(self) -> None:
        try:
            self.is_running = True
            print(f"run thread")
            with uiauto.UIAutomationInitializerInThread():
                while self.is_running:
                    self.read_time = time.time()
                    self.dump_dict, self.dump_page_dict = self.__dumps()
                    time.sleep(1)
        except Exception as e:
            print(f"Error in run: {e}")

    def __dumps(self):
        try:
            dumps, dump_page = self.find_pane_control()
            return dumps, dump_page
        except Exception as e:
            print(f"Error in __dumps: {e}")
            return {}

    def read_ui_dumps(self):
        try:
            if len(self.dump_dict) == 0 or not self.is_dump_has_read:
                return self.__dumps()
            if time.time() - self.read_time > self.DEF_MAS_COAST_TIME:
                return self.__dumps()
            return self.dump_dict
        except Exception as e:
            print(f"Error in read_ui_dumps: {e}")
            return {}

    def stop(self):
        self.is_running = False
        # 关闭线程池executor
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=False)

    def _find_elements_by_id(self, controls=None, id=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        result = []
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if id == control.get('@resource-id'):
                    result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_id(control, id)
                result.extend(temp)
        return result

    def find_elements_by_id(self, id=None):
        controls = self.dump_dict
        return self._find_elements_by_id(controls, id)

    def _find_elements_by_text(self, controls=None, text=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not text:
            return []
        result = []
        try:
            pattern = re.compile(text)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    name = control.get('@Name', '')
                    legacy_name = control.get('@text', '')
                    if (pattern and (pattern.search(name) or pattern.search(legacy_name))) or (
                            text == name or text == legacy_name):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_text(control, text)
                result.extend(temp)
        return self.__filter_result(result, text)

    def find_elements_by_text(self, text=None):
        controls = self.dump_dict
        return self._find_elements_by_text(controls, text)

    def _find_elements_by_desc(self, controls=None, desc=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not desc:
            return []
        result = []
        try:
            pattern = re.compile(desc)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    content_desc = control.get('@content-desc', '')
                    if (pattern and pattern.search(content_desc)) or (desc == content_desc):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_desc(control, desc)
                result.extend(temp)
        return self.__filter_result(result, desc)

    def find_elements_by_tag(self, desc=None):
        controls = self.dump_dict
        return self._find_elements_by_tag(controls, desc)

    def _find_elements_by_tag(self, controls=None, tag=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not tag:
            return []
        result = []
        try:
            pattern = re.compile(tag)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    content_tag = control.get('@tag', '')
                    if (pattern and pattern.search(content_tag)) or (tag == content_tag):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_tag(control, tag)
                result.extend(temp)
        return self.__filter_result(result, tag)

    def find_elements_by_desc(self, desc=None):
        controls = self.dump_dict
        return self._find_elements_by_desc(controls, desc)

    def _find_elements_by_xpath(self, controls=None, xpath=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        print('un support xpath search in ui automation')
        return []

    def find_elements_by_xpath(self, xpath=None):
        controls = self.dump_dict
        return self._find_elements_by_xpath(controls, xpath)

    def _find_elements_by_class_name(self, controls=None, name=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        result = []
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                class_name = control.get('@class', '')
                control_type = control.get('ControlType', '')
                if name and (name in class_name or name in control_type):
                    result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_class_name(control, name)
                result.extend(temp)
        return result

    def find_elements_by_class_name(self, name=None):
        controls = self.dump_dict
        return self._find_elements_by_class_name(controls, name)

    @staticmethod
    def __filter_result(result, text=None):
        match_result = []
        temp_result = []
        for item in result:
            name = item.get('@Name', '')
            legacy_name = item.get('@text', '')
            value = item.get('@content-desc', '')
            if name == text or text == legacy_name or text == value:
                match_result.append(item)
            else:
                temp_result.append(item)
        match_result.extend(temp_result)
        return match_result

    def _is_admin(self):
        """检测当前进程是否有管理员权限"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False

    def _get_narrator_exe_candidates(self):
        """
        获取可能可用的 Narrator.exe 路径候选列表。
        - 在 64 位 Windows 上运行 32 位 Python 时，System32 会被重定向到 SysWOW64；
          这时需要使用 Sysnative 才能访问真正的 System32。
        """
        windir = os.environ.get("WINDIR", r"C:\Windows")
        system32 = os.path.join(windir, "System32", "Narrator.exe")
        sysnative = os.path.join(windir, "Sysnative", "Narrator.exe")

        candidates = []

        # 32-bit python on 64-bit Windows: prefer Sysnative
        is_32bit_python = sys.maxsize <= 2 ** 32
        is_64bit_os = bool(os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("ProgramW6432"))
        if is_32bit_python and is_64bit_os:
            candidates.append(sysnative)

        candidates.append(system32)
        # fallback to PATH resolution
        candidates.append("Narrator.exe")

        # 去重但保持顺序
        seen = set()
        uniq = []
        for c in candidates:
            if c not in seen:
                uniq.append(c)
                seen.add(c)
        return uniq

    def _start_narrator(self):
        """
        启动 Windows 讲述人。
        优先尝试无需提升的 CreateProcess；若遇到 WinError 740，则使用 ShellExecute runas 触发 UAC。
        :return: narrator_pid or None
        """
        # 如果已经在运行，直接返回 pid
        narrator_pid = self._is_narrator_running()
        if narrator_pid:
            return narrator_pid

        last_exc = None
        for exe in self._get_narrator_exe_candidates():
            try:
                # 对于绝对路径：如果不存在就跳过（避免无意义报错）
                if (":" in exe or exe.startswith("\\\\")) and not os.path.exists(exe):
                    continue

                subprocess.Popen([exe], creationflags=subprocess.CREATE_NO_WINDOW)
                time.sleep(2)
                narrator_pid = self._is_narrator_running()
                if narrator_pid:
                    return narrator_pid
            except OSError as e:
                last_exc = e
                # 740: 请求的操作需要提升
                if getattr(e, "winerror", None) == 740:
                    try:
                        # ShellExecuteW 返回 >32 表示成功启动；否则为错误码
                        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, None, None, 0)
                        if rc > 32:
                            time.sleep(2)
                            narrator_pid = self._is_narrator_running()
                            if narrator_pid:
                                return narrator_pid
                    except Exception as e2:
                        last_exc = e2
                # 其他错误继续尝试下一个候选
                continue
            except Exception as e:
                last_exc = e
                continue

        if last_exc:
            logger.warning(f"启动讲述人程序失败: {last_exc}")
        return None

    def _enable_narrator(self):
        """启用Windows讲述人（盲人辅助核心功能）"""
        try:
            # 0. 首先静音系统音量（在开启盲人模式和讲述人之前）
            logger.info("正在静音系统音量...")
            if self._mute_system():
                logger.info("系统已静音，讲述人将不会发出声音")
            else:
                logger.warning("系统静音失败，讲述人可能会有声音")

            # 1. 启用讲述人服务（注册表配置）
            try:
                key_path = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Accessibility\ATs\Narrator"
                # 写 HKLM 通常需要管理员权限；非管理员直接跳过，避免刷屏式告警
                if not self._is_admin():
                    logger.info("当前非管理员权限，跳过讲述人 HKLM 注册表配置（不影响直接启动 Narrator.exe）")
                else:
                    # 尝试打开注册表项，如果不存在则创建
                    try:
                        reg_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_WRITE)
                    except FileNotFoundError:
                        # 如果注册表项不存在，先创建它
                        reg_key = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)

                    # 设置启用标志（1=启用，0=禁用）
                    winreg.SetValueEx(reg_key, "Default", 0, winreg.REG_SZ, "1")
                    winreg.CloseKey(reg_key)
                    logger.info("讲述人注册表配置已启用")
            except Exception as e:
                logger.warning(f"设置讲述人注册表配置失败: {e}（可能需要管理员权限）")

            # 2. 启用辅助功能权限（控制面板设置）
            try:
                subprocess.run(
                    [
                        "powershell",
                        "-Command",
                        "Set-ItemProperty -Path 'HKCU:\\Control Panel\\Accessibility\\Blind Access' -Name 'On' -Value 1 -ErrorAction SilentlyContinue"
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                logger.info("盲人辅助权限已开启")
            except Exception as e:
                logger.warning(f"设置盲人辅助权限失败: {e}")

            # 3. 启动讲述人程序
            try:
                narrator_pid = self._start_narrator()
                if narrator_pid:
                    logger.info(f"讲述人程序已启动（进程ID：{narrator_pid}）")
                else:
                    logger.warning("讲述人程序启动失败（可能需要提升权限或系统策略限制）")
            except Exception as e:
                logger.warning(f"启动讲述人程序失败: {e}")

            return True
        except Exception as e:
            logger.error(f"启用讲述人失败: {e}", exc_info=True)
            return False

    def _enable_accessibility_services(self):
        """启用通用辅助功能权限"""
        try:
            # 启用辅助功能核心服务
            try:
                key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Accessibility"
                # 尝试打开注册表项，如果不存在则创建
                try:
                    reg_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE)
                except FileNotFoundError:
                    # 如果注册表项不存在，先创建它
                    reg_key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)

                # 启用辅助功能全局开关
                winreg.SetValueEx(reg_key, "Configuration", 0, winreg.REG_SZ, "1")
                winreg.CloseKey(reg_key)
                logger.info("辅助功能全局开关已启用")
            except Exception as e:
                logger.warning(f"设置辅助功能全局开关失败: {e}（可能需要管理员权限）")

            # 设置辅助功能快捷方式（Win+Ctrl+Enter启动讲述人）
            try:
                subprocess.run(
                    [
                        "powershell",
                        "-Command",
                        "New-ItemProperty -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name 'AccessibilityShortcut' -Value 1 -PropertyType DWord -Force -ErrorAction SilentlyContinue"
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                logger.info("辅助功能快捷方式已配置")
            except Exception as e:
                logger.warning(f"设置辅助功能快捷方式失败: {e}")

            return True
        except Exception as e:
            logger.error(f"启用辅助功能服务失败: {e}", exc_info=True)
            return False

    def _is_narrator_running(self):
        """检查讲述人进程（Narrator.exe）是否正在运行"""
        for proc in psutil.process_iter(['name', 'pid']):
            try:
                if proc.info['name'] == 'Narrator.exe':
                    return proc.info['pid']  # 返回进程ID
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return None

    def _get_audio_endpoint_volume(self):
        """
        获取音频端点音量接口
        尝试多种方法以兼容不同版本的 pycaw
        增加 COM 初始化和错误处理
        """
        if not PYCAW_AVAILABLE:
            return None

        com_initialized = False
        try:
            # 尝试初始化 COM（如果尚未初始化）
            try:
                CoInitializeEx(COINIT_APARTMENTTHREADED)
                com_initialized = True
            except Exception as e:
                # 如果已经初始化，会抛出异常，这是正常的
                try:
                    CoInitialize()
                    com_initialized = True
                except:
                    # COM 可能已经初始化，继续执行
                    pass

            devices = AudioUtilities.GetSpeakers()

            # 方法1：尝试使用 _ctl 属性（某些版本的 pycaw）
            if hasattr(devices, '_ctl') and devices._ctl is not None:
                try:
                    interface = devices._ctl.Activate(
                        IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                    )
                    return cast(interface, POINTER(IAudioEndpointVolume))
                except Exception as e1:
                    logger.debug(f"方法1失败: {e1}")

            # 方法2：尝试访问设备的接口属性（某些版本）
            if hasattr(devices, 'interface') and devices.interface is not None:
                try:
                    interface = devices.interface.Activate(
                        IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                    )
                    return cast(interface, POINTER(IAudioEndpointVolume))
                except Exception as e2:
                    logger.debug(f"方法2失败: {e2}")

            # 方法3：尝试使用设备的 COM 对象
            if hasattr(devices, 'comobj') and devices.comobj is not None:
                try:
                    interface = devices.comobj.Activate(
                        IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                    )
                    return cast(interface, POINTER(IAudioEndpointVolume))
                except Exception as e3:
                    logger.debug(f"方法3失败: {e3}")

            # 方法4：尝试直接使用 Activate 方法（如果存在）
            if hasattr(devices, 'Activate'):
                try:
                    interface = devices.Activate(
                        IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                    )
                    return cast(interface, POINTER(IAudioEndpointVolume))
                except Exception as e4:
                    logger.debug(f"方法4失败: {e4}")

            # 方法5：尝试通过设备的属性访问底层对象
            # 检查设备对象的所有属性，寻找可能的 COM 接口
            for attr_name in dir(devices):
                if attr_name.startswith('_') and not attr_name.startswith('__'):
                    try:
                        attr_obj = getattr(devices, attr_name)
                        if hasattr(attr_obj, 'Activate'):
                            interface = attr_obj.Activate(
                                IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                            )
                            return cast(interface, POINTER(IAudioEndpointVolume))
                    except:
                        continue

            logger.warning("所有方法都失败，无法获取音频端点音量接口")
            return None

        except Exception as e:
            logger.warning(f"获取音频端点音量接口失败: {e}")
            return None
        finally:
            # 注意：不要在这里取消初始化 COM，因为可能被其他代码使用
            # 只有在确定没有其他代码使用 COM 时才取消初始化
            pass

    def _get_system_volume(self):
        """
        获取当前系统音量级别（0-100）
        使用 pycaw 库，无需管理员权限
        """
        if not PYCAW_AVAILABLE:
            logger.warning("pycaw 未安装，无法获取系统音量，使用默认值50")
            return 50

        try:
            volume = self._get_audio_endpoint_volume()
            if volume is None:
                return 50

            # 获取音量（0.0-1.0）
            # 注意：POINTER 对象可能需要使用 [0] 或直接调用方法
            try:
                current_volume = volume[0].GetMasterVolumeLevelScalar()
            except:
                try:
                    current_volume = volume.GetMasterVolumeLevelScalar()
                except:
                    # 如果都失败，尝试使用 contents
                    current_volume = volume.contents.GetMasterVolumeLevelScalar()

            # 转换为 0-100
            volume_percent = int(round(current_volume * 100))
            return max(0, min(100, volume_percent))
        except Exception as e:
            logger.warning(f"获取系统音量失败: {e}，使用默认值50")
            return 50

    def _set_system_volume(self, volume_level):
        """
        设置系统音量级别（0-100）
        使用 pycaw 库，无需管理员权限
        :param volume_level: 音量级别，0表示静音，100表示最大音量
        """
        if not PYCAW_AVAILABLE:
            logger.warning("pycaw 未安装，无法设置系统音量")
            return False

        try:
            volume_level = max(0, min(100, int(volume_level)))  # 确保在 0-100 范围内

            # 获取音频端点音量接口
            volume = self._get_audio_endpoint_volume()
            if volume is None:
                return False

            # 尝试不同的方式访问 volume 对象
            vol_obj = None
            try:
                vol_obj = volume[0]  # 使用索引访问
            except:
                try:
                    vol_obj = volume  # 直接使用
                except:
                    try:
                        vol_obj = volume.contents  # 使用 contents
                    except:
                        pass

            if vol_obj is None:
                logger.warning("无法访问音量对象")
                return False

            if volume_level == 0:
                # 静音
                vol_obj.SetMute(True, None)
                # 验证静音是否生效
                is_muted = vol_obj.GetMute()
                if is_muted:
                    logger.info("系统已静音")
                    return True
                else:
                    logger.warning("系统静音设置可能失败")
                    return False
            else:
                # 先取消静音
                vol_obj.SetMute(False, None)
                # 设置音量（0.0-1.0）
                volume_scalar = volume_level / 100.0
                vol_obj.SetMasterVolumeLevelScalar(volume_scalar, None)
                # 验证音量是否设置成功
                current_volume = vol_obj.GetMasterVolumeLevelScalar()
                current_percent = int(round(current_volume * 100))
                logger.info(f"系统音量已设置为 {current_percent}%")
                return True
        except Exception as e:
            logger.warning(f"设置系统音量失败: {e}")
            return False

    def _mute_system(self):
        """
        静音系统声音，并保存当前音量
        使用 pycaw 库，无需管理员权限
        增加重试机制和错误处理
        """
        if not PYCAW_AVAILABLE:
            logger.warning("pycaw 未安装，无法静音系统")
            return False

        # 重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 保存当前音量（只在第一次尝试时保存）
                if attempt == 0:
                    self.original_volume = self._get_system_volume()
                    logger.info(f"已保存当前音量: {self.original_volume}%")

                # 获取音频端点音量接口并静音
                volume = self._get_audio_endpoint_volume()
                if volume is None:
                    if attempt < max_retries - 1:
                        logger.debug(f"获取音频接口失败（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    return False

                # 尝试不同的方式访问 volume 对象
                vol_obj = None
                try:
                    vol_obj = volume[0]  # 使用索引访问
                except:
                    try:
                        vol_obj = volume  # 直接使用
                    except:
                        try:
                            vol_obj = volume.contents  # 使用 contents
                        except:
                            pass

                if vol_obj is None:
                    if attempt < max_retries - 1:
                        logger.debug(f"无法访问音量对象（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    logger.warning("无法访问音量对象")
                    return False

                # 设置静音
                vol_obj.SetMute(True, None)

                # 验证静音是否生效
                is_muted = vol_obj.GetMute()
                if is_muted:
                    logger.info("系统已静音")
                    return True
                else:
                    if attempt < max_retries - 1:
                        logger.debug(f"静音验证失败（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    logger.warning("系统静音设置可能失败")
                    return False
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.debug(f"静音系统失败（尝试 {attempt + 1}/{max_retries}）: {e}，重试中...")
                    time.sleep(0.3)
                    continue
                else:
                    logger.error(f"静音系统失败: {e}", exc_info=True)
                    return False

        return False

    def _unmute_system(self):
        """
        恢复系统声音到之前保存的音量
        使用 pycaw 库，无需管理员权限
        增加重试机制和错误处理
        """
        if not PYCAW_AVAILABLE:
            logger.warning("pycaw 未安装，无法恢复系统音量")
            return False

        # 重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 获取音频端点音量接口
                volume = self._get_audio_endpoint_volume()
                if volume is None:
                    if attempt < max_retries - 1:
                        logger.debug(f"获取音频接口失败（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    return False

                # 尝试不同的方式访问 volume 对象
                vol_obj = None
                try:
                    vol_obj = volume[0]  # 使用索引访问
                except:
                    try:
                        vol_obj = volume  # 直接使用
                    except:
                        try:
                            vol_obj = volume.contents  # 使用 contents
                        except:
                            pass

                if vol_obj is None:
                    if attempt < max_retries - 1:
                        logger.debug(f"无法访问音量对象（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    logger.warning("无法访问音量对象")
                    return False

                # 先取消静音
                vol_obj.SetMute(False, None)

                if self.original_volume is not None:
                    # 恢复原始音量
                    volume_scalar = self.original_volume / 100.0
                    vol_obj.SetMasterVolumeLevelScalar(volume_scalar, None)
                    logger.info(f"系统音量已恢复至 {self.original_volume}%")
                    self.original_volume = None  # 清除保存的音量
                else:
                    # 如果没有保存的音量，恢复到默认值（50%）
                    vol_obj.SetMasterVolumeLevelScalar(0.5, None)
                    logger.info("系统音量已恢复至默认值 50%")

                # 验证恢复是否成功
                current_volume = vol_obj.GetMasterVolumeLevelScalar()
                current_percent = int(round(current_volume * 100))
                is_muted = vol_obj.GetMute()
                if not is_muted:
                    logger.info(f"系统音量恢复成功，当前音量: {current_percent}%")
                    return True
                else:
                    if attempt < max_retries - 1:
                        logger.debug(f"恢复验证失败（尝试 {attempt + 1}/{max_retries}），重试中...")
                        time.sleep(0.3)
                        continue
                    logger.warning("系统音量恢复可能失败，仍处于静音状态")
                    return False
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.debug(f"恢复系统音量失败（尝试 {attempt + 1}/{max_retries}）: {e}，重试中...")
                    time.sleep(0.3)
                    continue
                else:
                    logger.error(f"恢复系统音量失败: {e}", exc_info=True)
                    return False

        return False

    def _mute_narrator_process(self, process_id):
        """
        静音指定进程的音频会话（仅静音讲述人进程，不影响系统其他声音）
        使用PowerShell通过Windows Core Audio API控制进程音频会话
        :param process_id: 进程ID
        :return: 是否成功
        """
        # 重试机制：音频会话可能需要一些时间才能创建
        max_retries = 5
        retry_delay = 0.5  # 秒

        for attempt in range(max_retries):
            try:
                # 使用PowerShell脚本通过COM对象控制音频会话
                # 使用完整的C#包装类来正确调用COM接口
                ps_script = f"""
$ErrorActionPreference = "Stop"
$Error.Clear()
try {{
    # 加载完整的C#包装类，包含所有必要的COM接口和辅助方法
    $typeLoaded = $false
    try {{
        [AudioSessionHelper] | Out-Null
        $typeLoaded = $true
    }} catch {{
        $typeLoaded = $false
    }}

    if (-not $typeLoaded) {{
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IMMDeviceEnumerator {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice ppDevice);
}}

[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IMMDevice {{
    [PreserveSig]
    int Activate(ref Guid iid, int dwClsCtx, IntPtr pActivationParams, [MarshalAs(UnmanagedType.IUnknown)] out object ppInterface);
}}

[ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionManager2 {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int GetSessionEnumerator(out IAudioSessionEnumerator SessionEnum);
}}

[ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionEnumerator {{
    [PreserveSig]
    int GetCount(out int SessionCount);
    [PreserveSig]
    int GetSession(int SessionCount, out IAudioSessionControl2 Session);
}}

[ComImport, Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionControl2 {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int NotImpl2();
    [PreserveSig]
    int GetProcessId(out int ProcessId);
}}

[ComImport, Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface ISimpleAudioVolume {{
    [PreserveSig]
    int SetMasterVolume(float fLevel, [MarshalAs(UnmanagedType.LPStruct)] Guid EventContext);
    [PreserveSig]
    int GetMasterVolume(out float pfLevel);
    [PreserveSig]
    int SetMute([MarshalAs(UnmanagedType.Bool)] bool bMute, [MarshalAs(UnmanagedType.LPStruct)] Guid EventContext);
    [PreserveSig]
    int GetMute(out bool pbMute);
}}

public class AudioSessionHelper {{
    public static bool MuteProcess(int processId, out float originalVolume) {{
        originalVolume = 0.0f;
        try {{
            // 创建设备枚举器
            Type deviceEnumeratorType = Type.GetTypeFromCLSID(new Guid("BCDE0395-E52F-467C-8E3D-C4579291692E"));
            object deviceEnumeratorObj = Activator.CreateInstance(deviceEnumeratorType);
            IMMDeviceEnumerator deviceEnumerator = (IMMDeviceEnumerator)deviceEnumeratorObj;

            // 获取默认音频设备
            IMMDevice device;
            int hr = deviceEnumerator.GetDefaultAudioEndpoint(0, 0, out device);
            if (hr != 0 || device == null) {{
                return false;
            }}

            // 获取音频会话管理器
            Guid IID_IAudioSessionManager2 = new Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F");
            object sessionManagerObj;
            hr = device.Activate(ref IID_IAudioSessionManager2, 0, IntPtr.Zero, out sessionManagerObj);
            if (hr != 0 || sessionManagerObj == null) {{
                return false;
            }}
            IAudioSessionManager2 sessionManager = (IAudioSessionManager2)sessionManagerObj;

            // 获取会话枚举器
            IAudioSessionEnumerator sessionEnumerator;
            hr = sessionManager.GetSessionEnumerator(out sessionEnumerator);
            if (hr != 0 || sessionEnumerator == null) {{
                return false;
            }}

            // 获取会话数量
            int sessionCount;
            hr = sessionEnumerator.GetCount(out sessionCount);
            if (hr != 0) {{
                return false;
            }}

            // 遍历所有会话
            for (int i = 0; i < sessionCount; i++) {{
                IAudioSessionControl2 session;
                hr = sessionEnumerator.GetSession(i, out session);
                if (hr != 0 || session == null) {{
                    continue;
                }}

                // 获取进程ID
                int pid;
                hr = session.GetProcessId(out pid);
                if (hr == 0 && pid == processId) {{
                    // 找到目标进程的音频会话，使用QueryInterface获取ISimpleAudioVolume
                    IntPtr sessionPtr = Marshal.GetIUnknownForObject(session);
                    try {{
                        Guid IID_ISimpleAudioVolume = new Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8");
                        IntPtr volumePtr;
                        hr = Marshal.QueryInterface(sessionPtr, ref IID_ISimpleAudioVolume, out volumePtr);
                        if (hr == 0 && volumePtr != IntPtr.Zero) {{
                            try {{
                                object volumeObj = Marshal.GetObjectForIUnknown(volumePtr);
                                ISimpleAudioVolume simpleVolume = (ISimpleAudioVolume)volumeObj;

                                // 保存当前音量
                                simpleVolume.GetMasterVolume(out originalVolume);

                                // 静音
                                Guid guidEmpty = Guid.Empty;
                                hr = simpleVolume.SetMasterVolume(0.0f, guidEmpty);
                                if (hr == 0) {{
                                    hr = simpleVolume.SetMute(true, guidEmpty);
                                    if (hr == 0) {{
                                        bool isMuted;
                                        simpleVolume.GetMute(out isMuted);
                                        if (isMuted) {{
                                            return true;
                                        }}
                                    }}
                                }}
                            }} finally {{
                                Marshal.Release(volumePtr);
                            }}
                        }}
                    }} finally {{
                        Marshal.Release(sessionPtr);
                    }}
                }}
            }}

            return false;
        }} catch (Exception) {{
            return false;
        }}
    }}
}}
"@
    }}

    # 调用C#辅助方法
    $originalVol = 0.0
    $success = [AudioSessionHelper]::MuteProcess({process_id}, [ref]$originalVol)

    if ($success) {{
        Write-Output "OriginalVolume:$originalVol"
        Write-Output "Muted"
    }} else {{
        Write-Output "ProcessNotFound"
    }}
}} catch {{
    Write-Output "Error:$($_.Exception.Message)"
    if ($_.Exception.InnerException) {{
        Write-Output "InnerError:$($_.Exception.InnerException.Message)"
    }}
    Write-Output "StackTrace:$($_.Exception.StackTrace)"
}}
"""

                result = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-ExecutionPolicy", "Bypass",
                        "-Command",
                        ps_script
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=15
                )

                # 合并stdout和stderr以便更好地诊断问题
                all_output = ""
                if result.stdout:
                    all_output += result.stdout.strip()
                if result.stderr:
                    all_output += "\n" + result.stderr.strip()

                if result.returncode == 0 and all_output:
                    # 检查是否保存了原始音量
                    if "OriginalVolume:" in all_output:
                        try:
                            volume_str = all_output.split("OriginalVolume:")[1].split()[0]
                            self.narrator_original_volume = float(volume_str)
                            logger.info(f"已保存讲述人进程原始音量: {self.narrator_original_volume * 100:.1f}%")
                        except:
                            pass

                    if "Muted" in all_output:
                        logger.info(f"讲述人进程音频已静音（进程ID：{process_id}，尝试次数：{attempt + 1}）")
                        return True
                    elif "ProcessNotFound" in all_output:
                        if attempt < max_retries - 1:
                            logger.debug(
                                f"未找到讲述人进程的音频会话（进程ID：{process_id}），等待重试... ({attempt + 1}/{max_retries})")
                            time.sleep(retry_delay)
                            continue
                        else:
                            logger.warning(
                                f"未找到讲述人进程的音频会话（进程ID：{process_id}），已重试 {max_retries} 次")
                            # 输出调试信息
                            if "Debug:" in all_output:
                                logger.debug(f"调试信息: {all_output}")
                            return False
                    elif "Error:" in all_output:
                        logger.warning(f"静音讲述人进程失败（尝试 {attempt + 1}/{max_retries}）: {all_output}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                        else:
                            return False
                    else:
                        logger.warning(f"静音讲述人进程失败（尝试 {attempt + 1}/{max_retries}）: {all_output}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                        else:
                            return False
                else:
                    error_msg = all_output if all_output else f"返回码: {result.returncode}"
                    logger.warning(f"静音讲述人进程失败（尝试 {attempt + 1}/{max_retries}）: {error_msg}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay)
                        continue
                    else:
                        return False
            except Exception as e:
                logger.warning(f"静音讲述人进程失败（尝试 {attempt + 1}/{max_retries}）: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    return False

        return False

    def _unmute_narrator_process(self, process_id):
        """
        恢复指定进程的音频会话音量
        :param process_id: 进程ID
        :return: 是否成功
        """
        # 重试机制：音频会话可能需要一些时间才能创建
        max_retries = 3
        retry_delay = 0.3  # 秒

        # 如果没有保存的原始音量，使用默认值（0.5 = 50%）
        restore_volume = self.narrator_original_volume if self.narrator_original_volume is not None else 0.5

        for attempt in range(max_retries):
            try:
                # 使用相同的C#包装类来恢复音频
                ps_script = f"""
$ErrorActionPreference = "Stop"
$Error.Clear()
try {{
    # 加载完整的C#包装类（如果已加载则跳过）
    $typeLoaded = $false
    try {{
        [AudioSessionHelper] | Out-Null
        $typeLoaded = $true
    }} catch {{
        $typeLoaded = $false
    }}

    if (-not $typeLoaded) {{
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IMMDeviceEnumerator {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice ppDevice);
}}

[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IMMDevice {{
    [PreserveSig]
    int Activate(ref Guid iid, int dwClsCtx, IntPtr pActivationParams, [MarshalAs(UnmanagedType.IUnknown)] out object ppInterface);
}}

[ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionManager2 {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int GetSessionEnumerator(out IAudioSessionEnumerator SessionEnum);
}}

[ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionEnumerator {{
    [PreserveSig]
    int GetCount(out int SessionCount);
    [PreserveSig]
    int GetSession(int SessionCount, out IAudioSessionControl2 Session);
}}

[ComImport, Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioSessionControl2 {{
    [PreserveSig]
    int NotImpl1();
    [PreserveSig]
    int NotImpl2();
    [PreserveSig]
    int GetProcessId(out int ProcessId);
}}

[ComImport, Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface ISimpleAudioVolume {{
    [PreserveSig]
    int SetMasterVolume(float fLevel, [MarshalAs(UnmanagedType.LPStruct)] Guid EventContext);
    [PreserveSig]
    int GetMasterVolume(out float pfLevel);
    [PreserveSig]
    int SetMute([MarshalAs(UnmanagedType.Bool)] bool bMute, [MarshalAs(UnmanagedType.LPStruct)] Guid EventContext);
    [PreserveSig]
    int GetMute(out bool pbMute);
}}

public class AudioSessionHelper {{
    public static bool UnmuteProcess(int processId, float restoreVolume, out float currentVolume) {{
        currentVolume = 0.0f;
        try {{
            // 创建设备枚举器
            Type deviceEnumeratorType = Type.GetTypeFromCLSID(new Guid("BCDE0395-E52F-467C-8E3D-C4579291692E"));
            object deviceEnumeratorObj = Activator.CreateInstance(deviceEnumeratorType);
            IMMDeviceEnumerator deviceEnumerator = (IMMDeviceEnumerator)deviceEnumeratorObj;

            // 获取默认音频设备
            IMMDevice device;
            int hr = deviceEnumerator.GetDefaultAudioEndpoint(0, 0, out device);
            if (hr != 0 || device == null) {{
                return false;
            }}

            // 获取音频会话管理器
            Guid IID_IAudioSessionManager2 = new Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F");
            object sessionManagerObj;
            hr = device.Activate(ref IID_IAudioSessionManager2, 0, IntPtr.Zero, out sessionManagerObj);
            if (hr != 0 || sessionManagerObj == null) {{
                return false;
            }}
            IAudioSessionManager2 sessionManager = (IAudioSessionManager2)sessionManagerObj;

            // 获取会话枚举器
            IAudioSessionEnumerator sessionEnumerator;
            hr = sessionManager.GetSessionEnumerator(out sessionEnumerator);
            if (hr != 0 || sessionEnumerator == null) {{
                return false;
            }}

            // 获取会话数量
            int sessionCount;
            hr = sessionEnumerator.GetCount(out sessionCount);
            if (hr != 0) {{
                return false;
            }}

            // 遍历所有会话
            for (int i = 0; i < sessionCount; i++) {{
                IAudioSessionControl2 session;
                hr = sessionEnumerator.GetSession(i, out session);
                if (hr != 0 || session == null) {{
                    continue;
                }}

                // 获取进程ID
                int pid;
                hr = session.GetProcessId(out pid);
                if (hr == 0 && pid == processId) {{
                    // 找到目标进程的音频会话，使用QueryInterface获取ISimpleAudioVolume
                    IntPtr sessionPtr = Marshal.GetIUnknownForObject(session);
                    try {{
                        Guid IID_ISimpleAudioVolume = new Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8");
                        IntPtr volumePtr;
                        hr = Marshal.QueryInterface(sessionPtr, ref IID_ISimpleAudioVolume, out volumePtr);
                        if (hr == 0 && volumePtr != IntPtr.Zero) {{
                            try {{
                                object volumeObj = Marshal.GetObjectForIUnknown(volumePtr);
                                ISimpleAudioVolume simpleVolume = (ISimpleAudioVolume)volumeObj;

                                // 恢复音量
                                Guid guidEmpty = Guid.Empty;
                                hr = simpleVolume.SetMasterVolume(restoreVolume, guidEmpty);
                                if (hr == 0) {{
                                    hr = simpleVolume.SetMute(false, guidEmpty);
                                    if (hr == 0) {{
                                        bool isMuted;
                                        simpleVolume.GetMute(out isMuted);
                                        simpleVolume.GetMasterVolume(out currentVolume);
                                        if (!isMuted) {{
                                            return true;
                                        }}
                                    }}
                                }}
                            }} finally {{
                                Marshal.Release(volumePtr);
                            }}
                        }}
                    }} finally {{
                        Marshal.Release(sessionPtr);
                    }}
                }}
            }}

            return false;
        }} catch (Exception) {{
            return false;
        }}
    }}
}}
"@
    }}

    # 调用C#辅助方法
    $currentVol = 0.0
    $success = [AudioSessionHelper]::UnmuteProcess({process_id}, {restore_volume}, [ref]$currentVol)

    if ($success) {{
        Write-Output "RestoredVolume:$currentVol"
        Write-Output "Unmuted"
    }} else {{
        Write-Output "ProcessNotFound"
    }}
}} catch {{
    Write-Output "Error:$($_.Exception.Message)"
    if ($_.Exception.InnerException) {{
        Write-Output "InnerError:$($_.Exception.InnerException.Message)"
    }}
}}
"""

                result = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-ExecutionPolicy", "Bypass",
                        "-Command",
                        ps_script
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=15
                )

                # 合并stdout和stderr以便更好地诊断问题
                all_output = ""
                if result.stdout:
                    all_output += result.stdout.strip()
                if result.stderr:
                    all_output += "\n" + result.stderr.strip()

                if result.returncode == 0 and all_output:
                    if "Unmuted" in all_output:
                        restored_vol = restore_volume
                        if "RestoredVolume:" in all_output:
                            try:
                                vol_str = all_output.split("RestoredVolume:")[1].split()[0]
                                restored_vol = float(vol_str)
                            except:
                                pass
                            logger.info(f"讲述人进程音频已恢复（进程ID：{process_id}，音量：{restored_vol * 100:.1f}%）")
                            self.narrator_original_volume = None  # 清除保存的音量
                            return True
                        elif "ProcessNotFound" in all_output:
                            if attempt < max_retries - 1:
                                logger.debug(
                                    f"未找到讲述人进程的音频会话（进程ID：{process_id}），等待重试... ({attempt + 1}/{max_retries})")
                                time.sleep(retry_delay)
                                continue
                            else:
                                logger.warning(
                                    f"未找到讲述人进程的音频会话（进程ID：{process_id}），已重试 {max_retries} 次")
                                return False
                        elif "Error:" in all_output:
                            logger.warning(f"恢复讲述人进程音频失败（尝试 {attempt + 1}/{max_retries}）: {all_output}")
                            if attempt < max_retries - 1:
                                time.sleep(retry_delay)
                                continue
                            else:
                                return False
                        else:
                            logger.warning(f"恢复讲述人进程音频失败（尝试 {attempt + 1}/{max_retries}）: {all_output}")
                            if attempt < max_retries - 1:
                                time.sleep(retry_delay)
                                continue
                            else:
                                return False
                            error_msg = all_output if all_output else f"返回码: {result.returncode}"
                        logger.warning(f"恢复讲述人进程音频失败（尝试 {attempt + 1}/{max_retries}）: {error_msg}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                        else:
                            return False
            except Exception as e:
                logger.warning(f"恢复讲述人进程音频失败（尝试 {attempt + 1}/{max_retries}）: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    return False

        return False

    def _disable_narrator(self):
        """禁用Windows讲述人"""
        try:
            # 1. 先关闭讲述人进程
            narrator_pid = self._is_narrator_running()
            if narrator_pid:
                try:
                    proc = psutil.Process(narrator_pid)
                    proc.terminate()  # 优雅终止
                    time.sleep(1)
                    if self._is_narrator_running() is None:
                        logger.info("讲述人已关闭")
                    else:
                        proc.kill()  # 强制终止
                        time.sleep(1)
                        if self._is_narrator_running() is None:
                            logger.info("讲述人已强制关闭")
                except Exception as e:
                    logger.warning(f"关闭讲述人进程失败: {e}")

            # 2. 等待一下，确保讲述人进程完全关闭
            time.sleep(0.5)

            # 3. 恢复系统音量（在关闭讲述人之后）
            if self.original_volume is not None:
                logger.info("正在恢复系统音量...")
                self._unmute_system()

            # 可选：禁用注册表配置（如果需要）
            # 这里不强制禁用，因为可能影响系统设置

            return True
        except Exception as e:
            logger.error(f"禁用讲述人失败: {e}", exc_info=True)
            # 即使出错，也尝试恢复系统音量
            try:
                if self.original_volume is not None:
                    self._unmute_system()
            except:
                pass
            return False

    def main(self):
        try:
            # 启动时开启Windows盲人模式（讲述人）
            logger.info("=" * 60)
            logger.info("正在开启Windows盲人模式（讲述人）...")
            logger.info("=" * 60)

            # 启用辅助功能服务
            self._enable_accessibility_services()

            logger.info("=" * 60)
            logger.info("Windows盲人模式已开启")
            logger.info("=" * 60)

            # 启动自动化服务线程
            if not automator_context_service.is_alive():
                automator_context_service.start()
            else:
                print('线程已经启动')
        except Exception as e:
            logger.error(f"Error: 无法启动线程 {e}", exc_info=True)
        return automator_context_service

    def get_parents(self, app_name, objects):
        if isinstance(objects, dict):
            obj = objects.get('control', None)
        else:
            return None
        if obj is not None:
            if isinstance(obj, Control):
                obj, dump_obj = serialize_control_to_dict(app_name=app_name, control=obj.GetParentControl())
                return obj
        return None

    def get_app_pages(self):
        controls = uiauto.GetRootControl().GetChildren()
        return controls

    def get_focused_control(self):
        return uiauto.GetForegroundControl()

    def get_page(self) -> str:
        """
        获取当前前台窗口信息（Windows/UIAutomator）：
        - 返回 Win32 前台窗口标题（ForegroundControl.Name）
        """
        try:
            fg = uiauto.GetForegroundControl()
            title = getattr(fg, "Name", "") if fg else ""
            return (title or "").strip()
        except Exception:
            return ""

    def refresh_page(self):
        """刷新当前页面引用"""
        uiauto.SendKey(Keys.VK_F5)

    def get_viewport_rect(self) -> Dict:
        """获取当前可视区域在全局页面中的位置"""
        pass

    def _smooth_scroll_to_y_position(self, target_y: int):
        """平滑滑动到页面的某个 Y 坐标位置"""
        pass

    def mouse_click(self, x: int, y: int):
        """模拟鼠标点击指定坐标"""
        uiauto.Click(x, y)
        return True

    def mouse_move(self, x: int, y: int):
        """模拟鼠标点击指定坐标"""
        uiauto.MoveTo(x, y)
        return True

    def keyboard_input(self, text: str):
        """模拟键盘输入文本"""
        uiauto.SendKeys(text)
        return True

    def drag_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int):
        """
        模拟鼠标拖拽操作。
        :param start_x: 起点的 x 坐标
        :param start_y: 起点的 y 坐标
        :param end_x: 终点的 x 坐标
        :param end_y: 终点的 y 坐标
        :param steps: 拖拽的步数（每一步的像素距离）
        """
        try:
            # 设置起始位置
            SetCursorPos(start_x, start_y)
            time.sleep(0.05)  # 等待鼠标位置稳定

            # 按下鼠标左键
            uiauto.DragDrop(start_x, start_y, end_x, end_y, 1)

        except Exception as e:
            print(f"Error during drag_location: {e}")

    def drag_array(self, point_array: list, steps: int):
        """
        根据坐标点列表模拟精确拖拽。
        :param point_array: 坐标点列表，例如 [(x1, y1), (x2, y2), ...]
        :param steps: 每段拖拽的步数
        """
        if not isinstance(point_array, list) or len(point_array) < 2:
            raise ValueError("point_array must be a list with at least two points.")

        # 遍历坐标点列表，依次拖拽
        for i in range(len(point_array) - 1):
            start_point = point_array[i]
            end_point = point_array[i + 1]

            # 确保每个点是有效的 (x, y) 坐标
            if not (isinstance(start_point, (tuple, list)) and len(start_point) == 2):
                raise ValueError(f"Invalid start point at index {i}: {start_point}")
            if not (isinstance(end_point, (tuple, list)) and len(end_point) == 2):
                raise ValueError(f"Invalid end point at index {i + 1}: {end_point}")

            # 提取坐标
            start_x, start_y = start_point
            end_x, end_y = end_point

            # 调用 drag_location 完成该段拖拽
            self.drag_location(start_x, start_y, end_x, end_y, steps)

            # 添加小的时间间隔，模拟真实拖拽
            time.sleep(0.1)

    def dump(self) -> Dict:
        """生成页面所有 iframe 的 DOM 树结构"""
        return self.dump_page_dict

    def dump_with_context(self, frame, parent_offset: Dict = None) -> Dict:
        """构建指定 frame 的 DOM 树结构"""
        pass

    def get_scroll_offsets(self) -> Dict:
        """获取当前滚动偏移量"""
        pass

    def swipe_local_array(self, point_array: list, steps: int):
        """
        根据坐标点列表模拟滑动。
        :param point_array: 坐标点列表，例如 [(x1, y1), (x2, y2), ...]
        :param steps: 每段滑动的步数
        """
        if not isinstance(point_array, list) or len(point_array) < 2:
            raise ValueError("point_array must be a list with at least two points.")

        # 遍历坐标点列表，依次滑动
        for i in range(len(point_array) - 1):
            start_point = point_array[i]
            end_point = point_array[i + 1]

            # 确保每个点是有效的 (x, y) 坐标
            if not (isinstance(start_point, (tuple, list)) and len(start_point) == 2):
                raise ValueError(f"Invalid start point at index {i}: {start_point}")
            if not (isinstance(end_point, (tuple, list)) and len(end_point) == 2):
                raise ValueError(f"Invalid end point at index {i + 1}: {end_point}")

            # 提取坐标
            start_x, start_y = start_point
            end_x, end_y = end_point

            # 调用 swipe_location 完成该段滑动
            self.swipe_location(start_x, start_y, end_x, end_y, steps)

            # 添加小的时间间隔，模拟真实滑动
            time.sleep(0.1)
        return True

    def swipe_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int):
        """
        使用鼠标滚轮模拟滑动操作。
        :param start_x: 起点的 x 坐标
        :param start_y: 起点的 y 坐标
        :param end_x: 终点的 x 坐标
        :param end_y: 终点的 y 坐标
        :param steps: 滑动的步数（每一步的像素距离）
        """
        # 计算总距离
        total_delta_x = end_x - start_x
        total_delta_y = end_y - start_y

        # 每一步的增量
        step_delta_x = total_delta_x / steps
        step_delta_y = total_delta_y / steps

        # 当前鼠标位置
        current_x, current_y = start_x, start_y
        SetCursorPos(int(current_x), int(current_y))

        # 模拟滑动
        for i in range(steps):
            # 更新当前坐标
            current_x += step_delta_x
            current_y += step_delta_y

            # 计算需要滚动的格数（以 120 为单位）
            delta_x = round(current_x - (current_x if i == 0 else round(current_x - step_delta_x)))
            delta_y = round(current_y - (current_y if i == 0 else round(current_y - step_delta_y)))

            # 将像素距离转换为滚轮单位（120 为一格）
            # wheel_steps_x = max(1, delta_x // WHEEL_DELTA) if delta_x > 0 else min(-1, delta_x // WHEEL_DELTA)
            # wheel_steps_y = max(1, delta_y // WHEEL_DELTA) if delta_y > 0 else min(-1, delta_y // WHEEL_DELTA)

            # 调用 Win32 API 模拟鼠标滚轮事件
            if delta_x != 0:
                uiauto.mouse_event(MouseEventFlag.Wheel, 0, 0, int(delta_x), 0)
            if delta_y != 0:
                uiauto.mouse_event(MouseEventFlag.Wheel, 0, 0, int(delta_y), 0)

            # 添加小的时间间隔，模拟真实滑动
            time.sleep(0.01)

        # 确保最终位置精确到达终点
        final_x, final_y = round(end_x), round(end_y)
        if round(current_x) != final_x or round(current_y) != final_y:
            SetCursorPos(final_x, final_y)
        return True

    def is_single_char(self, char):
        return len(char) == 1

    def send_keyboard(self, key: str):
        """发送键盘按键事件"""
        send_keys = escape_sendkeys(key)
        try:
            uiauto.SendKeys(send_keys)
        except Exception as e:
            print(f"Error sending character '{key}': {e}")
        return True

    def goto(self, url: str):
        """导航到指定 URL"""
        params = []
        params.append(url)

        return self.start_app('Microsoft Edge', "".join(params))

    def screenshot(self, path: str, full_page: bool = False):
        """截取页面截图"""
        return CaptureControl(path)

    def is_focus_on_input(self, page) -> bool:
        """检查当前焦点是否在输入控件"""
        """
        检查当前焦点是否在输入控件上。
        :param page: 当前页面对象（可选，用于上下文信息）
        :return: 如果焦点在输入控件上，返回 True；否则返回 False
        """
        try:
            # 获取当前焦点控件
            focused_control = uiauto.GetFocusedControl()

            # 打印调试信息（可选）
            if focused_control:
                logger.info(f"Focused Control: {focused_control.Name}, Type: {focused_control.ControlType}")

            # 判断控件类型是否为输入控件
            if focused_control and focused_control.ControlType in [
                uiauto.ControlType.EditControl,  # 单行或多行文本框
                uiauto.ControlType.ComboBoxControl,  # 下拉框
                uiauto.ControlType.DocumentControl  # 富文本编辑器
            ]:
                return True
            return False
        except Exception as e:
            logger.error(f"Error while checking focus on input: {e}")
            return False

    def get_child(self, app_name, obj, index=0):
        if isinstance(obj, dict):
            obj = obj.get('control', None)
        if obj is not None:
            if isinstance(obj, Control):
                control = obj.GetChildren()[index]
                child_obj, child_dump_obj = serialize_control_to_dict(app_name=app_name, control=control, depth=0)
                return child_obj
            return None
        return None

    def is_process_running(self, process_name):
        """
        检查指定的进程是否正在运行。

        :param process_name: 进程名称（如 notepad.exe）
        :return: 如果进程正在运行，返回 True；否则返回 False
        """
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] == process_name:
                return True
        return False

    def kill_process_by_name(self, process_name):
        """
        根据进程名称终止进程。

        :param process_name: 进程名称（如 notepad.exe）
        """
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] == process_name:
                try:
                    proc.kill()
                    print(f"已终止进程: {process_name}")
                except Exception as e:
                    print(f"终止进程失败: {e}")

    def close_window_by_title(self, window_title):
        """
        根据窗口标题关闭窗口。

        :param window_title: 窗口标题
        """

        def enum_windows_callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if window_title in title:
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    print(f"已关闭窗口: {title}")

        win32gui.EnumWindows(enum_windows_callback, None)

    def close(self, target: str = "") -> bool:
        """
        关闭 Windows 应用/窗口：
        - target 为空：尝试关闭当前前台窗口
        - target 非空：按窗口标题包含匹配关闭窗口；若像进程名（xxx.exe）则兜底 kill
        """
        try:
            if not target:
                try:
                    fg = uiauto.GetForegroundControl()
                    title = getattr(fg, "Name", "") if fg else ""
                    if title:
                        self.close_window_by_title(title)
                        return True
                except Exception:
                    pass
                return False

            self.close_window_by_title(target)
            if isinstance(target, str) and target.lower().endswith(".exe"):
                self.kill_process_by_name(target)
            return True
        except Exception as e:
            logger.error("close(win) failed: %s", e, exc_info=True)
            return False

    def __start_app(self, apps, packageName, args):
        for app in apps:
            try:
                app_name = app.get('Name', '')
                exe_path = app.get('ExePath', '')
                if app_name is None:
                    app_name = ''
                if exe_path is None:
                    exe_path = ''
                if packageName in app_name or packageName in exe_path:
                    self.current_app = app_name
                    start_command = app["StartCommand"]
                    # 启用讲述人
                    self._enable_narrator()
                    # 检查应用是否已启动
                    if self.is_process_running(start_command):
                        print(f"检测到应用已启动: {start_command}")

                        # 尝试关闭窗口
                        self.close_window_by_title(app_name)

                        # 如果窗口未关闭，强制终止进程
                        if self.is_process_running(start_command):
                            self.kill_process_by_name(start_command)

                    # 拼装完整的启动命令
                    if isinstance(args, list):
                        start_cmd = f'"{start_command}" {" ".join(args)}'
                    else:
                        start_cmd = f'"{start_command}" {args}'

                    # 使用 os.system 启动应用
                    try:
                        print(f"执行命令: {start_cmd}")
                        os.system(start_cmd)
                        self._disable_narrator()
                        return True
                    except Exception as e:
                        print(f"启动失败: {e}")
                        return False
            except BaseException as e:
                print(e)
                return False

    def _get_install_apps(self):
        """
        获取已安装应用列表，如果还在加载中则等待加载完成
        """
        if self.install_apps is None and self._install_apps_future is not None:
            try:
                # 等待异步加载完成，设置超时避免无限等待
                self.install_apps = self._install_apps_future.result(timeout=60)
            except Exception as e:
                err_msg = str(e).strip() or type(e).__name__
                logger.warning("获取已安装应用列表失败: %s，将同步加载", err_msg)
                # 如果异步加载失败，则同步加载
                self.install_apps = get_all_installed_apps()
        elif self.install_apps is None:
            # 如果Future不存在，直接同步加载
            self.install_apps = get_all_installed_apps()
        return self.install_apps

    def start_app(self, packageName, args):
        """
        启动应用程序并传递命令行参数。
        如果应用已启动，则先关闭窗口并重新启动。
        """
        apps = self._get_install_apps()
        if self.__start_app(apps, packageName, args):
            return True
        else:
            # 如果第一次尝试失败，重新加载应用列表
            self.install_apps = get_all_installed_apps()
            apps = self.install_apps
            return self.__start_app(apps, packageName, args)

    def text(self, objects, text, is_clear):
        control = None
        obj = None
        if isinstance(objects, list):
            for index in range(0, len(objects)):
                temp = objects[index]
                if temp.__contains__('control'):
                    if isinstance(temp['control'],
                                  (EditControl, DataItemControl, CustomControl, DocumentControl, ComboBoxControl)):
                        obj = temp
                        break
            if obj is not None:
                control = obj['control']
            if isinstance(control, Control):
                uiauto.Click(control.BoundingRectangle.xcenter(), control.BoundingRectangle.ycenter())
        elif isinstance(objects, dict):
            if objects.__contains__('control'):
                control = objects['control']
                if isinstance(control, Control):
                    control.Click()
                    uiauto.Click(control.BoundingRectangle.xcenter(), control.BoundingRectangle.ycenter())
        else:
            return False
        if control:
            if is_clear:
                uiauto.SendKeys('{Ctrl}a{Delete}')
            uiauto.SendKeys(text)
            return True
        else:
            return False

    def get_bounds_rect(self, selector):
        bounds = selector.get('@bounds')
        if isinstance(bounds, str):
            bounds_temp = list(map(int, re.findall(r'\d+', bounds)))
            # 解析为左上角(x1,y1)和右下角(x2,y2)
            x1, y1, x2, y2 = bounds_temp
            return {
                'left': int(x1),
                'top': int(y1),
                'right': int(x2),
                'bottom': int(y2)
            }
        return None

    def touch(self, obj: dict):
        if obj.__contains__('control'):
            control = obj['control']
            touch_able = obj['@clickable']
            if touch_able:
                if isinstance(control, (MenuControl, MenuBarControl, MenuItemControl)):
                    rect = self.get_bounds_rect(obj)
                    if rect:
                        uiauto.Click(int((rect.get('left') + rect.get('right')) / 2),
                                     int((rect.get('top') + rect.get('bottom')) / 2))
                        return True
                elif isinstance(control, Control):
                    control.Click()
                    return True
            else:
                rect = self.get_bounds_rect(obj)
                if rect:
                    uiauto.Click(int((rect.get('left') + rect.get('right')) / 2),
                                 int((rect.get('top') + rect.get('bottom')) / 2))
                    return True
        return False

    def get_display_width(self) -> int:
        screenWidth, screenHeight = GetScreenSize()
        screen_size = screenWidth
        return screen_size

    def _get_display_height(self) -> int:
        screenWidth, screenHeight = GetScreenSize()
        screen_size = screenHeight
        return screen_size

    def get_children_count(self, objects):
        if isinstance(objects, dict):
            obj = objects.get('control', None)
        else:
            return 0
        if obj is not None and isinstance(obj, Control):
            return len(obj.GetChildren())
        return 0

    def is_exists(self, selector, timeout):
        start_time = int(time.time())
        count = 0
        target = selector['control']
        if not isinstance(target, Control):
            raise ValueError("参数异常")
        if target.Exists(timeout):
            return True
        else:
            raise TargetNotFoundError("target %s is not found")

    def mouse_right_click(self, x, y):
        uiauto.RightClick(x, y)
        return True

    def mouse_middle_click(self, x, y):
        uiauto.MiddleClick(x, y)
        return True

    def mouse_double_click(self, x, y):
        uiauto.SetCursorPos(x, y)
        uiauto.mouse_event(MouseEventFlag.LeftDown, 0, 0, 0, 0)
        uiauto.mouse_event(MouseEventFlag.LeftDown, 0, 0, 0, 0)
        return True

    def touch_right_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            touch_able = obj['@clickable']
            if touch_able:
                if isinstance(control, Control):
                    control.RightClick()
                    return True
            else:
                rect = self.get_bounds_rect(obj)
                if rect:
                    uiauto.RightClick(int((rect.get('left') + rect.get('right')) / 2),
                                      int((rect.get('top') + rect.get('bottom')) / 2))
                    return True
        return False

    def touch_middle_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            if isinstance(control, Control):
                control.MiddleClick()
                return True
        return False

    def touch_double_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            if isinstance(control, Control):
                control.DoubleClick()
                return True
        return False

    def preload_win_automator(self, shell_cmd, args: (str, dict)):
        """
            执行Shell命令并返回标准化结果
            :param shell_cmd: 基础命令（如"python script.py"）
            :param args: 参数，支持字符串或字典格式（字典自动转换为CLI参数）
            :return: 包含状态码、输出、错误信息的字典
            """
        # 参数解析与安全拼接
        arg_str = ""
        if isinstance(args, dict):
            for key, value in args.items():
                if isinstance(value, bool) and value:  # 布尔类型仅True时添加标识[2]
                    arg_str += f" --{key}"
                elif not isinstance(value, bool):
                    arg_str += f" --{key} {shlex.quote(str(value))}"  # 防止命令注入[3][8]
        elif isinstance(args, str):
            arg_str = f" {args.strip()}"

        full_cmd = f"{shell_cmd.strip()}{arg_str}"
        # 执行命令并捕获结果
        try:
            result = subprocess.run(
                full_cmd,
                shell=True,  # 支持管道和复杂命令[2][3]
                check=True,  # 非零状态码触发异常[2]
                text=True,  # 返回字符串而非字节流[2]
                capture_output=True,  # 同时捕获stdout/stderr[2]
                timeout=30,  # 默认30秒超时
                universal_newlines=True  # 统一换行符处理[3]
            )
            return {
                "status": "success",
                "code": result.returncode,
                "output": result.stdout.strip(),
                "error": result.stderr.strip()
            }
        except subprocess.CalledProcessError as e:
            return {
                "status": "error",
                "code": e.returncode,
                "output": e.stdout.strip(),
                "error": e.stderr.strip()
            }
        except subprocess.TimeoutExpired as e:
            return {
                "status": "timeout",
                "code": -1,
                "error": str(e)
            }


automator_context_service = UiAutoDumpService()

if __name__ == '__main__':
    import os

    os.system(
        'start msedge /incognito ' + 'https://www.taobao.com')
    automator_context_service = automator_context_service.main()
    for index in range(0, 100):
        # print(automator_context_service.read_ui_dumps())
        selectors = automator_context_service.find_elements_by_text("免费注册")
        print(selectors)
        if len(selectors) > 0:
            json_object = json.dumps(automator_context_service.dump(), ensure_ascii=False)
            control = selectors[0]['control']
            if isinstance(control, Control):
                control.Click()
                break
        time.sleep(1)

    for index in range(0, 100):
        selectors = automator_context_service.find_elements_by_desc("请输入你的手机号码")
        print(selectors)
        if len(selectors) > 0:
            control = selectors[0]['control']
            if isinstance(control, EditControl):
                control.Click()
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("123344112123")
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("444229292929")
                break
        time.sleep(1)

    for index in range(0, 100):
        selectors = automator_context_service.find_elements_by_text("输入校验码")
        print(selectors)
        if len(selectors) > 0:
            control = selectors[0]['control']
            if isinstance(control, EditControl):
                control.Click()
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("1231")

                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("4567")
                break
        time.sleep(1)
