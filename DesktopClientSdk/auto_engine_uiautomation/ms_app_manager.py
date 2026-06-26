import re
import winreg
import os
import ctypes
from pathlib import Path


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def safe_path(path):
    if path and " " in path and not (path.startswith('"') and path.endswith('"')):
        return f'"{path}"'
    return path


def get_system_apps_paths():
    # 常见系统应用路径
    system_apps = {
        "记事本": [
            {'path': r"C:\Windows\System32\notepad.exe", 'exe': 'notepad'},
            {'path': r"C:\Windows\notepad.exe", 'exe': 'notepad'},
        ],
        "画图": [
            {'path': r"C:\Windows\System32\mspaint.exe", 'exe': 'mspaint'}
        ],
        "计算器": [
            {'path': r"C:\Windows\System32\calc.exe", 'exe': 'calc'}
        ],
        "命令提示符": [
            {'path': r"C:\Windows\System32\cmd.exe", 'exe': 'cmd'}
        ],
        "记录": [
            {'path': r"C:\Windows\System32\notepad.exe", 'exe': 'notepad'}
        ]
    }

    return system_apps


def get_system_apps():
    system_apps = []
    system_paths = get_system_apps_paths()

    for name, paths in system_paths.items():
        for path_info in paths:
            path = path_info['path']
            exe = path_info.get('exe', name.lower())

            if os.path.exists(path):
                system_apps.append({
                    "Name": name,
                    "ExePath": path,
                    "StartCommand": f"start {exe}",
                    "InstallLocation": os.path.dirname(path),
                    "UninstallString": None,
                    "Publisher": "Microsoft",
                    "Version": None
                })
                break

    return system_apps


def extract_exe_path(command_or_path):
    if not command_or_path:
        return None

    parts = command_or_path.strip().split(" ")
    exe_path = parts[0].strip('"')

    if os.path.isfile(exe_path):
        return exe_path

    program_files = os.environ.get('ProgramFiles', 'C:\\Program Files')
    program_files_x86 = os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')

    for root in [program_files, program_files_x86]:
        full_path = os.path.join(root, exe_path)
        if os.path.isfile(full_path):
            return full_path

    return None


def get_installed_apps_from_registry():
    registry_paths = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
    ]

    installed_apps = []
    browser_paths = {
        "Microsoft Edge": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
        ],
        "Google Chrome": [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
        ],
        "Firefox": [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe"
        ]
    }

    def extract_exe_path(uninstall_string):
        if not uninstall_string:
            return None

        # 尝试从卸载字符串中提取可执行文件路径
        exe_match = re.search(r'"([^"]+\.exe)"', uninstall_string, re.IGNORECASE)
        if exe_match:
            return exe_match.group(1)
        return None

    def safe_path(path):
        return f'"{path}"' if path else ''

    def get_browser_path(app_name):
        # 检查常见浏览器的默认安装路径
        for browser, paths in browser_paths.items():
            if browser.lower() in app_name.lower():
                for path in paths:
                    if os.path.exists(path):
                        return path
        return None

    def extract_app_info(subkey):
        try:
            app_info = {
                "Name": "",
                "UninstallString": None,
                "InstallLocation": None,
                "Publisher": None,
                "Version": None,
                "StartCommand": None,
                "ExePath": None
            }

            value_count = winreg.QueryInfoKey(subkey)[1]
            for j in range(value_count):
                try:
                    value_name, value_data, _ = winreg.EnumValue(subkey, j)
                    if value_name == "DisplayName":
                        app_info["Name"] = value_data
                    elif value_name == "UninstallString":
                        app_info["UninstallString"] = value_data
                    elif value_name == "InstallLocation":
                        app_info["InstallLocation"] = value_data
                    elif value_name == "Publisher":
                        app_info["Publisher"] = value_data
                    elif value_name == "DisplayVersion":
                        app_info["Version"] = value_data
                except Exception as e:
                    print(f"Error reading value: {e}")

            # 尝试获取可执行文件路径
            if not app_info["ExePath"]:
                # 首先尝试从卸载字符串提取
                app_info["ExePath"] = extract_exe_path(app_info["UninstallString"])

                # 如果未找到，尝试获取浏览器默认路径
                if not app_info["ExePath"]:
                    app_info["ExePath"] = get_browser_path(app_info["Name"])

                # 如果仍未找到，尝试从安装位置推断
                if not app_info["ExePath"] and app_info["InstallLocation"]:
                    possible_exe = os.path.join(app_info["InstallLocation"],
                                                f"{app_info['Name']}.exe")
                    if os.path.exists(possible_exe):
                        app_info["ExePath"] = possible_exe

            # 生成启动命令
            if app_info["ExePath"]:
                # 对浏览器和常见应用特殊处理
                if "edge" in app_info["Name"].lower():
                    app_info["StartCommand"] = f'start msedge'
                elif "chrome" in app_info["Name"].lower():
                    app_info["StartCommand"] = f'start chrome'
                elif "firefox" in app_info["Name"].lower():
                    app_info["StartCommand"] = f'start firefox'
                else:
                    app_info["StartCommand"] = f'start /max "" {safe_path(app_info["ExePath"])}'

            return app_info if app_info["Name"] or app_info["ExePath"] else None
        except Exception as e:
            print(f"Error extracting app info: {e}")
            return None

    # 后续代码保持不变
    for registry_path in registry_paths:
        try:
            reg_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry_path)
            subkey_count = winreg.QueryInfoKey(reg_key)[0]
            for i in range(subkey_count):
                try:
                    subkey_name = winreg.EnumKey(reg_key, i)
                    with winreg.OpenKey(reg_key, subkey_name) as subkey:
                        app_info = extract_app_info(subkey)
                        if app_info:
                            installed_apps.append(app_info)
                except Exception as e:
                    print(f"Error processing subkey: {e}")
        except Exception as e:
            print(f"Error accessing registry path {registry_path}: {e}")

    return installed_apps


def get_installed_apps_from_appdata():
    # 保持原有实现，但可以添加类似的路径检测和启动命令生成逻辑
    appdata_local = os.path.join(os.environ['LOCALAPPDATA'])
    installed_apps = []

    browser_paths = {
        "msedge": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
        ],
        "chrome": [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
        ],
        "firefox": [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe"
        ]
    }

    for root, dirs, files in os.walk(appdata_local):
        for file in files:
            if file.lower().endswith('.exe'):
                full_path = os.path.join(root, file)
                app_name = Path(full_path).stem

                # 特殊处理浏览器启动命令
                start_command = f'start /max "" {safe_path(full_path)}'
                for browser_name, paths in browser_paths.items():
                    if browser_name in file.lower():
                        if browser_name == 'msedge':
                            start_command = 'start msedge'
                        elif browser_name == 'chrome':
                            start_command = 'start chrome'
                        elif browser_name == 'firefox':
                            start_command = 'start firefox'
                        break

                installed_apps.append({
                    "Name": app_name or '',
                    "ExePath": full_path,
                    "StartCommand": start_command,
                    "InstallLocation": root,
                    "UninstallString": None,
                    "Publisher": None,
                    "Version": None
                })

    return installed_apps


def get_all_installed_apps():
    registry_apps = get_installed_apps_from_registry()
    appdata_apps = get_installed_apps_from_appdata()
    system_apps = get_system_apps()
    return registry_apps + appdata_apps + system_apps


if __name__ == "__main__":
    if not is_admin():
        print("警告：此脚本可能需要管理员权限才能访问所有注册表项。")

    apps = get_all_installed_apps()

    # 打印结果
    for app in apps:
        if app['Name'] or app['ExePath']:
            print("-" * 50)
            print(f"应用名称: {app['Name']}")
            print(f"启动命令: {app['StartCommand']}")
            print(f"启动 EXE 路径: {app['ExePath']}")
            print(f"卸载命令: {app['UninstallString']}")
            print(f"安装路径: {app['InstallLocation']}")
            print(f"开发者: {app['Publisher']}")
            print(f"版本: {app['Version']}")

    # 特别检查 WPS
    wps_apps = [app for app in apps if app['Name'] and 'WPS' in app['Name']]
    if wps_apps:
        print("\n找到的 WPS 相关应用:")
        for app in wps_apps:
            print(f"- {app['Name']} (路径: {app['ExePath']})")
    else:
        print("\n未找到 WPS 相关应用。")
