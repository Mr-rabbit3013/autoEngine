import re
import winreg
import os
import ctypes
import warnings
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

    # 已知应用的特殊处理映射
    known_apps = {
        "微信": ["WeChat.exe", "WeChatApp.exe"],
        "WeChat": ["WeChat.exe", "WeChatApp.exe"],
        "QQ": ["QQ.exe", "QQScLauncher.exe"],
        "QQ音乐": ["QQMusic.exe", "QQMusicClient.exe"],
        "QQMusic": ["QQMusic.exe", "QQMusicClient.exe"],
        "爱奇艺": ["QyClient.exe", "QyClientMain.exe", "iQIYI.exe"],
        "iQIYI": ["QyClient.exe", "QyClientMain.exe", "iQIYI.exe"],
        "钉钉": ["DingTalk.exe"],
        "DingTalk": ["DingTalk.exe"],
        "WPS": ["wps.exe", "wpsoffice.exe"],
        "WPS Office": ["wps.exe", "wpsoffice.exe"],
    }
    
    # 需要排除的辅助程序名称模式
    exclude_patterns = ['uninstall', 'uninst', '卸载', 'autopoweroff', 'update', 'updater', 
                       'crash', 'log', 'helper', 'helper', 'launcher', 'installer']

    def is_uninstaller(exe_path):
        """检测是否是卸载程序或辅助程序"""
        if not exe_path:
            return False
        exe_name = os.path.basename(exe_path).lower()
        return any(pattern in exe_name for pattern in exclude_patterns)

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

    def find_main_exe_in_directory(install_location, app_name):
        """在安装目录中查找主程序"""
        if not install_location:
            return None
        # 清理路径中的引号
        install_location = install_location.strip().strip('"')
        if not os.path.isdir(install_location):
            return None
        
        # 首先尝试已知应用的特殊处理
        for known_name, exe_names in known_apps.items():
            if known_name.lower() in app_name.lower():
                for exe_name in exe_names:
                    exe_path = os.path.join(install_location, exe_name)
                    if os.path.exists(exe_path):
                        return exe_path
        
        # 尝试常见的启动程序名称
        common_names = [
            app_name + ".exe",
            app_name.replace(" ", "").replace("-", "") + ".exe",
            "Launcher.exe",
            "Main.exe",
            "App.exe",
        ]
        
        # 也尝试在子目录中查找（如 bin, app, 等）
        search_dirs = [install_location]
        for subdir in ["bin", "app", "application", "exe", "launcher"]:
            subdir_path = os.path.join(install_location, subdir)
            if os.path.isdir(subdir_path):
                search_dirs.append(subdir_path)
        
        for search_dir in search_dirs:
            for name in common_names:
                exe_path = os.path.join(search_dir, name)
                if os.path.exists(exe_path) and not is_uninstaller(exe_path):
                    return exe_path
        
        # 如果都没找到，遍历目录查找所有 .exe 文件，排除卸载程序
        try:
            found_exes = []
            for root, dirs, files in os.walk(install_location):
                # 跳过一些明显不是主程序的目录
                skip_dirs = ['uninstall', '卸载', 'update', 'updater', 'temp', 'tmp', 'crash', 'log', 'logs']
                dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
                
                for file in files:
                    if file.lower().endswith('.exe') and not is_uninstaller(file):
                        exe_path = os.path.join(root, file)
                        # 优先选择根目录或常见目录中的 exe
                        if root == install_location:
                            return exe_path  # 根目录的最优先
                        elif os.path.basename(root).lower() in ['bin', 'app', 'application', 'exe']:
                            found_exes.insert(0, exe_path)  # 常见目录次优先
                        else:
                            found_exes.append(exe_path)  # 其他目录最后
            
            # 如果找到了，返回优先级最高的
            if found_exes:
                return found_exes[0]
        except Exception as e:
            # 静默处理异常，不影响主流程
            pass
        
        return None

    def extract_install_location_from_uninstall(uninstall_string):
        """从卸载字符串中提取安装目录"""
        if not uninstall_string:
            return None
        # 提取路径部分
        path_match = re.search(r'["\']?([^"\']+\.exe)', uninstall_string, re.IGNORECASE)
        if path_match:
            exe_path = path_match.group(1)
            install_dir = os.path.dirname(exe_path)
            if os.path.isdir(install_dir):
                return install_dir
        return None
    
    def get_app_path_from_registry(app_name):
        """从注册表的 App Paths 中获取应用路径"""
        try:
            app_paths_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
            
            # 首先尝试直接匹配
            app_name_variants = [
                app_name + ".exe",
                app_name.replace(" ", "").replace("-", "") + ".exe",
                app_name.replace(" ", "").replace("-", "").lower() + ".exe",
            ]
            
            # 添加已知应用的英文名变体
            name_mapping = {
                "爱奇艺": ["iQIYI.exe", "QyClient.exe"],
                "QQ音乐": ["QQMusic.exe"],
                "微信": ["WeChat.exe"],
            }
            for chinese_name, exe_names in name_mapping.items():
                if chinese_name in app_name:
                    app_name_variants.extend(exe_names)
            
            # 尝试 HKEY_LOCAL_MACHINE
            for variant in app_name_variants:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                      f"{app_paths_key}\\{variant}") as key:
                        path_value, _ = winreg.QueryValueEx(key, "")
                        if os.path.exists(path_value) and not is_uninstaller(path_value):
                            return path_value
                except:
                    continue
            
            # 尝试 HKEY_CURRENT_USER
            for variant in app_name_variants:
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                                      f"{app_paths_key}\\{variant}") as key:
                        path_value, _ = winreg.QueryValueEx(key, "")
                        if os.path.exists(path_value) and not is_uninstaller(path_value):
                            return path_value
                except:
                    continue
            
            # 遍历所有 App Paths 键，尝试匹配应用名称
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, app_paths_key) as app_paths_key_obj:
                    subkey_count = winreg.QueryInfoKey(app_paths_key_obj)[0]
                    for i in range(subkey_count):
                        try:
                            subkey_name = winreg.EnumKey(app_paths_key_obj, i)
                            # 检查子键名称是否与应用名称相关
                            if app_name.lower() in subkey_name.lower() or subkey_name.lower().replace(".exe", "") in app_name.lower():
                                with winreg.OpenKey(app_paths_key_obj, subkey_name) as subkey:
                                    try:
                                        path_value, _ = winreg.QueryValueEx(subkey, "")
                                        if os.path.exists(path_value) and not is_uninstaller(path_value):
                                            return path_value
                                    except:
                                        continue
                        except:
                            continue
            except:
                pass
                
        except Exception:
            pass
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
                        # 清理路径中的引号
                        app_info["InstallLocation"] = value_data.strip().strip('"') if value_data else None
                    elif value_name == "Publisher":
                        app_info["Publisher"] = value_data
                    elif value_name == "DisplayVersion":
                        app_info["Version"] = value_data
                except Exception as e:
                    print(f"Error reading value: {e}")

            # 如果安装路径为空，尝试从卸载字符串中提取
            if not app_info["InstallLocation"] and app_info["UninstallString"]:
                app_info["InstallLocation"] = extract_install_location_from_uninstall(app_info["UninstallString"])

            # 尝试获取可执行文件路径
            if not app_info["ExePath"]:
                # 首先尝试从注册表的 App Paths 获取（最可靠）
                app_info["ExePath"] = get_app_path_from_registry(app_info["Name"])

                # 如果未找到，尝试获取浏览器默认路径
                if not app_info["ExePath"]:
                    app_info["ExePath"] = get_browser_path(app_info["Name"])

                # 如果仍未找到，尝试从安装位置查找
                if not app_info["ExePath"] and app_info["InstallLocation"]:
                    main_exe = find_main_exe_in_directory(app_info["InstallLocation"], app_info["Name"])
                    if main_exe:
                        app_info["ExePath"] = main_exe

                # 如果仍未找到，尝试从卸载字符串提取（但需要验证不是卸载程序）
                if not app_info["ExePath"]:
                    extracted_path = extract_exe_path(app_info["UninstallString"])
                    if extracted_path and not is_uninstaller(extracted_path):
                        app_info["ExePath"] = extracted_path
                    
                # 最后尝试简单的名称匹配
                if not app_info["ExePath"] and app_info["InstallLocation"]:
                    possible_exe = os.path.join(app_info["InstallLocation"],
                                                f"{app_info['Name']}.exe")
                    if os.path.exists(possible_exe) and not is_uninstaller(possible_exe):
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

    def collect_from_key(hive, registry_path):
        try:
            reg_key = winreg.OpenKey(hive, registry_path)
        except OSError:
            return
        try:
            subkey_count = winreg.QueryInfoKey(reg_key)[0]
            for i in range(subkey_count):
                try:
                    subkey_name = winreg.EnumKey(reg_key, i)
                    with winreg.OpenKey(reg_key, subkey_name) as subkey:
                        app_info = extract_app_info(subkey)
                        if app_info:
                            installed_apps.append(app_info)
                except Exception:
                    pass
        finally:
            try:
                winreg.CloseKey(reg_key)
            except Exception:
                pass

    for registry_path in registry_paths:
        try:
            collect_from_key(winreg.HKEY_LOCAL_MACHINE, registry_path)
        except Exception as e:
            print(f"Error accessing registry path {registry_path}: {e}")

    # 每用户安装的应用（无需管理员权限）
    hkcu_uninstall = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    try:
        collect_from_key(winreg.HKEY_CURRENT_USER, hkcu_uninstall)
    except Exception as e:
        print(f"Error accessing HKCU Uninstall: {e}")

    return installed_apps


def get_installed_apps_from_appdata():
    """从 AppData\\Local 常见应用目录扫描 exe，仅扫描 Programs、WindowsApps，避免全盘 walk 超时/权限问题。"""
    appdata_local = os.environ.get("LOCALAPPDATA", "")
    if not appdata_local or not os.path.isdir(appdata_local):
        return []

    # 仅扫描常见应用目录，避免全盘 walk 导致超时
    search_roots = [
        os.path.join(appdata_local, "Programs"),
        os.path.join(appdata_local, "Microsoft", "WindowsApps"),
    ]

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
    seen_paths = set()  # 去重

    for search_root in search_roots:
        if not os.path.isdir(search_root):
            continue
        try:
            for root, dirs, files in os.walk(search_root, onerror=lambda _: None):
                for file in files:
                    if not file.lower().endswith(".exe"):
                        continue
                    full_path = os.path.join(root, file)
                    if full_path in seen_paths:
                        continue
                    seen_paths.add(full_path)
                    app_name = Path(full_path).stem
                    start_command = f'start /max "" {safe_path(full_path)}'
                    for browser_name in browser_paths:
                        if browser_name in file.lower():
                            if browser_name == "msedge":
                                start_command = "start msedge"
                            elif browser_name == "chrome":
                                start_command = "start chrome"
                            elif browser_name == "firefox":
                                start_command = "start firefox"
                            break
                    installed_apps.append({
                        "Name": app_name or "",
                        "ExePath": full_path,
                        "StartCommand": start_command,
                        "InstallLocation": root,
                        "UninstallString": None,
                        "Publisher": None,
                        "Version": None,
                    })
        except (PermissionError, OSError):
            continue

    return installed_apps


def get_all_installed_apps():
    """获取已安装应用列表。各子来源独立 try-except，任一失败不影响其他，避免权限/超时导致全失败。"""
    all_apps = []
    try:
        all_apps.extend(get_installed_apps_from_registry())
    except PermissionError as e:
        warnings.warn(f"读取注册表受限(可能需管理员): {e}，已跳过注册表应用列表")
    except Exception as e:
        warnings.warn(f"获取注册表应用列表失败: {e}，已跳过")
    try:
        all_apps.extend(get_installed_apps_from_appdata())
    except PermissionError as e:
        warnings.warn(f"读取 AppData 受限: {e}，已跳过 AppData 应用列表")
    except Exception as e:
        warnings.warn(f"获取 AppData 应用列表失败: {e}，已跳过")
    try:
        all_apps.extend(get_system_apps())
    except Exception as e:
        warnings.warn(f"获取系统应用列表失败: {e}，已跳过")
    return all_apps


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
