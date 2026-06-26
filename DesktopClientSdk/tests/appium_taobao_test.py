# -*- coding:utf-8 -*-
# Time:2026/3/12
# Author:自动生成
# FileName:appium_taobao_test.py
# SoftWare:PyCharm
"""
Appium 手机端应用测试用例：
1. 通过 ADB 连接本地 Android 设备
2. 测试应用操作：点击、获取元素节点、应用信息获取等
3. 演示如何使用 Appium 进行移动端自动化测试

使用前准备：
- 启动 Appium Server，例如：
    appium --address 127.0.0.1 --port 4723
- 确保 adb 能识别到设备：adb devices
- 根据你的设备与浏览器类型，调整 desired_caps
"""

import json
import os
import re
import subprocess
import time
from pathlib import Path
from pprint import pprint

from auto_engine_client.drivers.appium_impl import EngineAppiumClient, ensure_appium_environment
from auto_engine_client.api.by_selector import BySelector
from auto_engine_client.api.appium import get_android_device_config, get_android_device_list


def _load_android_sdk_env_from_local_config() -> bool:
    """
    从配置文件加载 Android SDK 环境变量
    :return: 是否成功加载
    """
    config_path = Path(__file__).resolve().parent / "auto_engine_appium_config.json"
    if not config_path.exists():
        print(f"警告: 配置文件不存在: {config_path}")
        return False
    
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"警告: 读取配置文件失败: {e}")
        return False
    
    if not isinstance(data, dict):
        print("警告: 配置文件格式错误")
        return False

    sdk_root = (
        data.get("android_sdk_root")
        or data.get("ANDROID_SDK_ROOT")
        or data.get("ANDROID_HOME")
    )
    
    if not isinstance(sdk_root, str):
        print("警告: 配置文件中未找到 Android SDK 路径")
        return False
    
    sdk_root = os.path.expanduser(sdk_root.strip())
    
    if not sdk_root:
        print("警告: Android SDK 路径为空")
        return False
    
    if not os.path.isdir(sdk_root):
        print(f"警告: Android SDK 路径不存在: {sdk_root}")
        print("请检查 auto_engine_appium_config.json 中的 android_sdk_root 配置")
        return False

    # 设置环境变量（必须在 Appium 初始化之前）
    os.environ["ANDROID_SDK_ROOT"] = sdk_root
    os.environ["ANDROID_HOME"] = sdk_root
    
    # 将 SDK 的 platform-tools 和 tools 添加到 PATH
    platform_tools_path = os.path.join(sdk_root, "platform-tools")
    tools_path = os.path.join(sdk_root, "tools")
    
    if os.path.isdir(platform_tools_path):
        os.environ["PATH"] = platform_tools_path + os.pathsep + os.environ.get("PATH", "")
        print(f"已将 platform-tools 添加到 PATH: {platform_tools_path}")
    
    if os.path.isdir(tools_path):
        os.environ["PATH"] = tools_path + os.pathsep + os.environ.get("PATH", "")
        print(f"已将 tools 添加到 PATH: {tools_path}")
    
    print(f"✓ 已设置 Android SDK 环境变量: {sdk_root}")
    print(f"  ANDROID_HOME = {sdk_root}")
    print(f"  ANDROID_SDK_ROOT = {sdk_root}")
    
    return True


def print_section(title: str):
    """打印分隔线，用于区分不同的测试部分"""
    print(f"\n{'='*50}")
    print(f"  {title}")
    print(f"{'='*50}")


def find_app_package_and_activity(keyword: str = "", udid: str = None) -> list:
    """
    查找已安装应用的包名和启动 Activity
    
    :param keyword: 搜索关键词（如 "同城游"、"掼蛋"、"tcy" 等）
    :param udid: 设备序列号（可选）
    :return: 匹配的应用列表，每项包含 package 和 main_activity
    """
    adb_cmd = ["adb"]
    if udid:
        adb_cmd.extend(["-s", udid])
    
    # 获取所有第三方应用包名
    adb_cmd.extend(["shell", "pm", "list", "packages", "-3"])
    
    try:
        result = subprocess.run(
            adb_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            print(f"adb 命令执行失败: {result.stderr}")
            return []
        
        # 解析包名列表
        all_packages = []
        for line in result.stdout.splitlines():
            if line.startswith("package:"):
                package = line.split(":", 1)[1].strip()
                all_packages.append(package)
        
        # 根据关键词过滤
        if keyword:
            matched_packages = [pkg for pkg in all_packages if keyword.lower() in pkg.lower()]
        else:
            matched_packages = all_packages
        
        print(f"\n找到 {len(matched_packages)} 个匹配的应用:")
        
        # 获取每个应用的主 Activity
        app_list = []
        for package in matched_packages:
            print(f"\n  包名: {package}")
            
            # 获取应用的启动 Activity
            dumpsys_cmd = ["adb"]
            if udid:
                dumpsys_cmd.extend(["-s", udid])
            dumpsys_cmd.extend(["shell", "dumpsys", "package", package])
            
            try:
                dumpsys_result = subprocess.run(
                    dumpsys_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=10
                )
                
                main_activity = None
                if dumpsys_result.returncode == 0:
                    # 查找 MAIN Activity
                    output = dumpsys_result.stdout
                    
                    # 方法1：查找 MAIN action 和 LAUNCHER category
                    lines = output.splitlines()
                    for i, line in enumerate(lines):
                        if 'android.intent.action.MAIN' in line:
                            # 向上查找 activity 声明
                            for j in range(i, max(0, i-20), -1):
                                if lines[j].strip().startswith('Activity'):
                                    match = re.search(r'([\w.]+)/([\w.]+)', lines[j])
                                    if match:
                                        main_activity = match.group(2)
                                        break
                            if main_activity:
                                break
                    
                    # 方法2：如果没找到，查找 Launchable Activity
                    if not main_activity:
                        match = re.search(r'Launchable\s+activity:\s+<([\w.]+)>', output)
                        if match:
                            main_activity = match.group(1)
                
                if main_activity:
                    print(f"  主 Activity: {main_activity}")
                    app_list.append({
                        "package": package,
                        "activity": main_activity
                    })
                else:
                    print(f"  主 Activity: 未找到")
                    
            except Exception as e:
                print(f"  获取 Activity 失败: {e}")
        
        return app_list
        
    except Exception as e:
        print(f"查找应用失败: {e}")
        return []


def get_current_app_info(udid: str = None) -> dict:
    """
    获取当前前台应用的包名和 Activity
    
    :param udid: 设备序列号（可选）
    :return: 包含 package 和 activity 的字典
    """
    adb_cmd = ["adb"]
    if udid:
        adb_cmd.extend(["-s", udid])
    adb_cmd.extend(["shell", "dumpsys", "window", "|", "grep", "mCurrentFocus"])
    
    try:
        # Windows 系统使用 findstr
        if os.name == 'nt':
            adb_cmd = ["adb"]
            if udid:
                adb_cmd.extend(["-s", udid])
            adb_cmd.extend(["shell", "dumpsys", "window"])
            
            result = subprocess.run(
                adb_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    if 'mCurrentFocus' in line:
                        # 解析类似: mCurrentFocus=Window{... com.tcy.guandan/.MainActivity}
                        match = re.search(r'([\w.]+)/\.([\w.]+)', line)
                        if match:
                            package = match.group(1)
                            activity = match.group(2)
                            return {"package": package, "activity": activity}
        else:
            # Linux/Mac 使用 grep
            result = subprocess.run(
                " ".join(adb_cmd),
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                match = re.search(r'([\w.]+)/\.([\w.]+)', result.stdout)
                if match:
                    return {
                        "package": match.group(1),
                        "activity": match.group(2)
                    }
    except Exception as e:
        print(f"获取当前应用信息失败: {e}")
    
    return {}


def test_device_info():
    """测试设备信息获取"""
    print_section("测试设备信息获取")
    
    # 获取设备列表
    try:
        device_list = get_android_device_list()
        print("可用设备列表:")
        for i, device in enumerate(device_list, 1):
            print(f"  {i}. UDID: {device.get('udid', 'N/A')}")
            print(f"     状态: {device.get('state', 'N/A')}")
            print(f"     型号: {device.get('model', 'N/A')}")
            print(f"     产品: {device.get('product', 'N/A')}")
        
        if device_list:
            # 获取第一个设备的详细配置
            first_device_udid = device_list[0].get('udid')
            if first_device_udid:
                device_config = get_android_device_config(udid=first_device_udid)
                print("\n设备详细配置:")
                pprint(device_config)
    except Exception as e:
        print(f"获取设备信息失败: {e}")


def test_app_interaction(client: EngineAppiumClient):
    """测试应用交互功能"""
    print_section("测试应用交互功能")
    
    # 1. 获取屏幕尺寸
    try:
        width = client.get_display_width()
        height = client.get_display_height()
        print(f"屏幕尺寸: {width} x {height}")
    except Exception as e:
        print(f"获取屏幕尺寸失败: {e}")
    
    # 2. 截图
    try:
        screenshot_path = "appium_screenshot.png"
        success = client.snapshot(screenshot_path)
        if success:
            print(f"截图成功: {screenshot_path}")
        else:
            print("截图失败")
    except Exception as e:
        print(f"截图失败: {e}")
    
    # 3. 获取页面元素树
    try:
        dump_path = client.dump("appium_dump.json")
        if dump_path:
            print(f"元素树导出成功: {dump_path}")
            # 读取并显示部分内容
            with open(dump_path, 'r', encoding='utf-8') as f:
                dump_data = json.load(f)
            print(f"元素树节点数量: {len(dump_data)}")
            if dump_data:
                print("第一个节点的部分信息:")
                pprint(dump_data[0])
        else:
            print("元素树导出失败")
    except Exception as e:
        print(f"导出元素树失败: {e}")


def test_element_operations(client: EngineAppiumClient):
    """测试元素操作"""
    print_section("测试元素操作")
    
    # 尝试查找并操作元素
    try:
        # 创建一个选择器来查找元素
        selector = BySelector()
        # 可以尝试查找常见的游戏界面元素
        selector.mText = "开始"  # 查找包含"开始"文本的元素（如"开始游戏"）
        
        # 检查元素是否存在
        exists = client.exists(selector, timeout=5.0)
        print(f"包含'开始'的元素是否存在: {exists}")
        
        if exists:
            # 获取元素数量
            count = client.get_selector_count(selector, timeout=5.0)
            print(f"找到 {count} 个匹配元素")
            
            # 获取元素文本
            text = client.get_text(selector, timeout=5.0)
            print(f"元素文本内容: {text}")
            
            # 获取元素属性
            prop_value = client.get_property(selector, "text", timeout=5.0)
            print(f"元素text属性: {prop_value}")
        else:
            print("未找到包含'开始'的元素，尝试查找其他元素...")
            
            # 尝试查找其他可能的元素
            selector2 = BySelector()
            selector2.mText = "游戏"  # 查找包含"游戏"的元素
            
            exists2 = client.exists(selector2, timeout=5.0)
            print(f"包含'游戏'的元素是否存在: {exists2}")
            
            if exists2:
                text2 = client.get_text(selector2, timeout=5.0)
                print(f"元素文本内容: {text2}")
            
    except Exception as e:
        print(f"元素操作失败: {e}")


def test_navigation(client: EngineAppiumClient):
    """测试导航功能"""
    print_section("测试导航功能")
    
    # 测试返回、主页、最近任务等功能
    try:
        print("测试返回按钮...")
        back_result = client.back()
        print(f"返回操作结果: {back_result}")
        
        time.sleep(1)
        
        print("测试主页按钮...")
        home_result = client.home()
        print(f"主页操作结果: {home_result}")
        
        time.sleep(1)
        
        print("测试最近任务按钮...")
        recent_result = client.recent()
        print(f"最近任务操作结果: {recent_result}")
        
    except Exception as e:
        print(f"导航功能测试失败: {e}")


def test_gestures(client: EngineAppiumClient):
    """测试手势操作"""
    print_section("测试手势操作")
    
    try:
        # 获取屏幕中心坐标
        width = client.get_display_width()
        height = client.get_display_height()
        center_x = width // 2
        center_y = height // 2
        
        print(f"屏幕中心坐标: ({center_x}, {center_y})")
        
        # 测试滑动操作
        print("测试向上滑动...")
        swipe_result = client.swipe(
            center_x, center_y + 200,  # 起点
            center_x, center_y - 200,  # 终点
            50  # 步数
        )
        print(f"滑动操作结果: {swipe_result}")
        
        time.sleep(1)
        
        # 测试点击坐标
        print(f"测试点击中心坐标 ({center_x}, {center_y})...")
        click_result = client.click_location(center_x, center_y, 1, None)
        print(f"点击操作结果: {click_result}")
        
    except Exception as e:
        print(f"手势操作测试失败: {e}")


def main():
    """主测试函数"""
    print("开始 Appium 手机端应用测试...")
    
    # 1. 测试设备信息获取
    test_device_info()
    
    # 2. 查找目标应用信息
    print_section("查找目标应用")
    
    # 获取设备列表
    device_list = get_android_device_list()
    udid = device_list[0].get('udid') if device_list else None
    
    # 先尝试从配置文件读取
    app_config_path = Path(__file__).resolve().parent / "appium_app_config.json"
    selected_app = None
    choice = "1"  # 默认值
    
    if app_config_path.exists():
        try:
            with open(app_config_path, 'r', encoding='utf-8') as f:
                app_config = json.load(f)
            
            if app_config.get('appPackage') and app_config.get('appActivity'):
                print(f"✓ 从配置文件读取应用信息:")
                print(f"  应用名称: {app_config.get('appName', '未知')}")
                print(f"  包名: {app_config['appPackage']}")
                print(f"  Activity: {app_config['appActivity']}")
                print(f"  备注: {app_config.get('note', '')}")
                
                selected_app = {
                    "package": app_config['appPackage'],
                    "activity": app_config['appActivity']
                }
                
                try:
                    use_config = input("\n使用此配置? (y/n，默认y): ").strip().lower() or 'y'
                except EOFError:
                    use_config = 'y'
                
                if use_config == 'y':
                    print("✓ 使用配置文件中的应用信息")
                else:
                    selected_app = None
                    print("\n切换到手动配置...")
        except Exception as e:
            print(f"读取配置文件失败: {e}")
            selected_app = None
    
    # 如果没有从配置文件读取，提供三种配置方式
    if selected_app is None:
        print("\n你可以选择以下方式配置应用:")
        print("  1. 自动查找应用（搜索关键词）")
        print("  2. 手动输入包名和 Activity")
        print("  3. 打开应用后自动获取当前应用信息\n")
        
        try:
            choice = input("请选择方式 (1/2/3，默认1): ").strip() or "1"
        except EOFError:
            choice = "1"
    
    if choice == "2":
        # 手动输入配置
        print("\n请输入应用配置:")
        print("提示: 包名格式如 com.uc108.mobile.hagd.samsung")
        print("提示: Activity 格式如 com.tcy365.m.hallhomemodule.ui.SplashActivity")
        
        try:
            package = input("包名 (appPackage): ").strip()
            if not package:
                print("包名不能为空，使用自动查找...")
                choice = "1"
            else:
                activity = input("Activity (appActivity): ").strip()
                if not activity:
                    # 如果没有输入 Activity，尝试使用默认的 SplashActivity
                    print("未输入 Activity，尝试使用常见的启动 Activity...")
                    activity = "com.tcy365.m.hallhomemodule.ui.SplashActivity"
                
                selected_app = {
                    "package": package,
                    "activity": activity
                }
                print(f"\n✓ 手动配置成功:")
                print(f"  包名: {selected_app['package']}")
                print(f"  Activity: {selected_app['activity']}")
        except EOFError:
            print("\n输入失败，切换到自动查找...")
            choice = "1"
    
    if choice == "3":
        # 手动打开应用后自动获取
        print("\n请在手机上手动打开'同城游掼蛋'应用")
        try:
            input("打开后按回车键继续...")
        except EOFError:
            pass
        
        current_app = get_current_app_info(udid=udid)
        if current_app:
            print(f"\n✓ 检测到当前应用:")
            print(f"  包名: {current_app['package']}")
            print(f"  Activity: {current_app['activity']}")
            selected_app = current_app
        else:
            print("\n✗ 未能检测到当前应用，切换到自动查找...")
            choice = "1"
    
    if choice == "1" or selected_app is None:
        # 自动搜索应用
        print("\n正在搜索已安装的第三方应用...")
        
        # 尝试多个关键词
        keywords = ["tcy", "guandan", "uc108", "hagd", "掼蛋"]
        for keyword in keywords:
            print(f"\n尝试搜索关键词: {keyword}")
            apps = find_app_package_and_activity(keyword=keyword, udid=udid)
            if apps:
                selected_app = apps[0] if len(apps) == 1 else None
                if len(apps) > 1:
                    print(f"\n找到 {len(apps)} 个应用，请选择:")
                    for i, app in enumerate(apps, 1):
                        print(f"  {i}. {app['package']}")
                    
                    try:
                        app_choice = int(input("\n请输入序号 (默认1): ") or "1")
                        selected_app = apps[app_choice - 1]
                    except (ValueError, IndexError, EOFError):
                        selected_app = apps[0]
                break
        
        if not selected_app:
            print("\n✗ 未找到匹配的应用")
            print("\n建议:")
            print("  1. 使用方式2手动输入包名和 Activity")
            print("  2. 运行 'adb shell pm list packages -3' 查看所有已安装应用")
            return
    
    # 3. 加载 Android SDK 环境配置（必须在 Appium 初始化之前）
    print_section("配置 Android SDK 环境")
    sdk_loaded = _load_android_sdk_env_from_local_config()
    
    if not sdk_loaded:
        print("\n错误: 未能成功加载 Android SDK 环境变量")
        print("请确保:")
        print("  1. auto_engine_appium_config.json 文件存在")
        print("  2. 文件中包含正确的 android_sdk_root 路径")
        print("  3. 该路径指向有效的 Android SDK 安装目录")
        print("\n示例配置:")
        print('{')
        print('  "android_sdk_root": "C:/Users/admin/AppData/Local/Android/Sdk"')
        print('}')
        return
    
    # 验证环境变量是否已设置
    android_home = os.environ.get("ANDROID_HOME")
    android_sdk_root = os.environ.get("ANDROID_SDK_ROOT")
    print(f"\n环境变量验证:")
    print(f"  ANDROID_HOME: {android_home or '未设置'}")
    print(f"  ANDROID_SDK_ROOT: {android_sdk_root or '未设置'}")
    
    if not (android_home or android_sdk_root):
        print("\n错误: 环境变量未正确设置，Appium 将无法启动")
        return
    
    # Appium Server 配置
    appium_host = "127.0.0.1"
    appium_port = 4723
    
    # 确保 Appium 环境就绪
    print_section("检查 Appium 环境")
    
    # 重要提示：如果 Appium Server 已经运行但没有环境变量，需要重启
    print("\n⚠️  重要提示:")
    print("如果 Appium Server 之前已经启动，但当时没有设置 ANDROID_HOME 环境变量，")
    print("则需要先关闭它，然后让脚本自动启动新的 Appium Server。")
    print()
    
    # 创建 Appium 客户端
    client = EngineAppiumClient()
    
    # 配置 desired capabilities - 用于启动"同城游掼蛋"应用
    desired_caps = {
        "platformName": "Android",
        "platformVersion": "12",          # 设备系统版本，会自动检测
        "deviceName": "Android Device",   # 设备名称，会自动检测
        "automationName": "UiAutomator2",
        # "appPackage": selected_app['package'],  # 应用包名
        # "appActivity": selected_app['activity'],  # 启动Activity
        "appPackage": "com.uc108.mobile.hagd.samsung",  # 应用包名
        "appActivity": "com.tcy365.m.hallhomemodule.ui.SplashActivity",  # 启动Activity
        "noReset": True,                  # 不重置应用状态
        "fullReset": False,               # 不完全重置
        "newCommandTimeout": 300,
        "autoGrantPermissions": True,     # 自动授予权限
        "unicodeKeyboard": True,          # 支持 Unicode 输入
        "resetKeyboard": True             # 重置输入法
    }

    print(f"\ndesired_caps 配置:")
    print(f"  appPackage: {desired_caps['appPackage']}")
    print(f"  appActivity: {desired_caps['appActivity']}")

    try:
        # 初始化 Appium 客户端
        print_section("初始化 Appium 客户端")
        print("正在连接 Appium Server...")
        print(f"  Server 地址: http://{appium_host}:{appium_port}/wd/hub")
        print(f"  应用包名: {desired_caps.get('appPackage', 'N/A')}")
        
        client.init_appium(
            remote_url=f"http://{appium_host}:{appium_port}/wd/hub",
            desired_caps=desired_caps,
        )
        print("✓ Appium 客户端初始化成功")
        
        # 等待应用启动
        print("等待应用启动...")
        time.sleep(5)
        
        # 2. 测试应用交互功能
        test_app_interaction(client)
        
        # 3. 测试元素操作
        test_element_operations(client)
        
        # 4. 测试导航功能
        test_navigation(client)
        
        # 5. 测试手势操作
        test_gestures(client)
        
        # 6. 测试启动其他应用（可选）
        print_section("测试启动其他应用")
        try:
            # 尝试启动设置应用
            print("尝试启动设置应用...")
            start_result = client.start_app("com.android.settings", "com.android.settings.Settings")
            print(f"启动设置应用结果: {start_result}")
            time.sleep(3)
        except Exception as e:
            print(f"启动其他应用失败: {e}")
        
        print("\n所有测试完成!")
        
    except Exception as e:
        print(f"\n✗ 测试过程中出现错误: {e}")
        print("\n可能的原因:")
        print("  1. Android SDK 环境变量未正确设置")
        print("  2. Appium Server 未启动或端口被占用")
        print("  3. 设备未连接或未被 adb 识别")
        print("  4. desired_caps 中的应用包名或 Activity 不正确")
        print("\n建议的排查步骤:")
        print("  1. 运行 'adb devices' 确认设备已连接")
        print("  2. 运行 'appium' 确认 Appium Server 正常启动")
        print("  3. 检查 auto_engine_appium_config.json 中的 SDK 路径")
        import traceback
        traceback.print_exc()
    finally:
        # 关闭 driver
        print("关闭 Appium 客户端...")
        client.stop_webdriver()
        print("测试结束")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Appium 测试失败: {e}")
        import traceback
        traceback.print_exc()

