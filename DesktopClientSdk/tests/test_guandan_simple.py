# -*- coding:utf-8 -*-
"""
同城游掼蛋 Appium 自动化测试脚本

功能：
1. 自动设置 Android SDK 环境变量
2. 启动 Appium Server
3. 连接同城游掼蛋应用
4. 执行基本操作测试（截图、元素查找、点击等）

使用前准备：
1. 安装 Appium: npm install -g appium
2. 安装 UiAutomator2 driver: appium driver install uiautomator2
3. 连接 Android 设备: adb devices
4. 安装同城游掼蛋应用到手机
"""

import os
import sys
import time
import subprocess
from pathlib import Path

# 设置 Android SDK 环境变量（必须在导入 Appium 之前）
ANDROID_SDK_PATH = "C:/Users/admin/AppData/Local/Android/Sdk"
os.environ["ANDROID_HOME"] = ANDROID_SDK_PATH
os.environ["ANDROID_SDK_ROOT"] = ANDROID_SDK_PATH

# 将 platform-tools 添加到 PATH
platform_tools = os.path.join(ANDROID_SDK_PATH, "platform-tools")
if os.path.exists(platform_tools):
    os.environ["PATH"] = platform_tools + os.pathsep + os.environ.get("PATH", "")

from appium import webdriver
from appium.options.android import UiAutomator2Options


def check_adb_devices():
    """检查 ADB 设备连接"""
    print("\n" + "="*60)
    print("检查设备连接")
    print("="*60)
    
    try:
        result = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        devices = []
        for line in result.stdout.splitlines()[1:]:
            if line.strip() and "device" in line:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "device":
                    devices.append(parts[0])
        
        if devices:
            print(f"✓ 找到 {len(devices)} 个设备:")
            for i, device in enumerate(devices, 1):
                print(f"  {i}. {device}")
            return devices[0]  # 返回第一个设备
        else:
            print("✗ 未找到已连接的设备")
            print("请确保:")
            print("  1. 手机已通过 USB 连接")
            print("  2. 已开启 USB 调试模式")
            print("  3. 运行 'adb devices' 能看到设备")
            return None
            
    except Exception as e:
        print(f"✗ ADB 检查失败: {e}")
        return None


def start_appium_server(host="127.0.0.1", port=4723):
    """启动 Appium Server"""
    print("\n" + "="*60)
    print("启动 Appium Server")
    print("="*60)
    
    # 检查端口是否已被占用
    try:
        result = subprocess.run(
            f"netstat -ano | findstr :{port}",
            shell=True,
            capture_output=True,
            text=True
        )
        
        if "LISTENING" in result.stdout:
            print(f"✓ Appium Server 已在端口 {port} 运行")
            return True
        else:
            print(f"正在启动 Appium Server (端口 {port})...")
            
    except Exception as e:
        print(f"检查端口状态失败: {e}")
    
    # 启动 Appium
    try:
        # 准备环境变量
        env = os.environ.copy()
        env["ANDROID_HOME"] = ANDROID_SDK_PATH
        env["ANDROID_SDK_ROOT"] = ANDROID_SDK_PATH
        
        # 启动 Appium 进程
        subprocess.Popen(
            ["appium", "--address", host, "--port", str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # 等待 Appium 启动
        print("等待 Appium Server 启动...")
        for i in range(10):
            time.sleep(1)
            try:
                import urllib.request
                with urllib.request.urlopen(f"http://{host}:{port}/status", timeout=2) as resp:
                    if resp.status == 200:
                        print(f"✓ Appium Server 启动成功 (http://{host}:{port})")
                        return True
            except:
                print(f"  等待中... ({i+1}/10)")
        
        print("✗ Appium Server 启动超时")
        return False
        
    except Exception as e:
        print(f"✗ 启动 Appium Server 失败: {e}")
        return False


def create_driver(device_id=None):
    """创建 Appium WebDriver"""
    print("\n" + "="*60)
    print("初始化 Appium Driver")
    print("="*60)
    
    # 配置 Desired Capabilities
    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.automation_name = "UiAutomator2"
    options.device_name = "Android Device"
    
    # 同城游掼蛋应用配置
    options.app_package = "com.uc108.mobile.hagd.samsung"
    options.app_activity = "com.tcy365.m.hallhomemodule.ui.SplashActivity"
    
    # 其他配置
    options.no_reset = True
    options.full_reset = False
    options.new_command_timeout = 300
    options.auto_grant_permissions = True
    options.unicode_keyboard = True
    options.reset_keyboard = True
    
    # 如果指定了设备 ID
    if device_id:
        options.udid = device_id
    
    # 创建 Driver
    try:
        print("正在连接 Appium Server...")
        driver = webdriver.Remote(
            "http://127.0.0.1:4723",
            options=options
        )
        print("✓ Driver 创建成功")
        return driver
    except Exception as e:
        print(f"✗ Driver 创建失败: {e}")
        return None


def test_basic_operations(driver):
    """测试基本操作"""
    print("\n" + "="*60)
    print("执行测试操作")
    print("="*60)
    
    try:
        # 1. 等待应用启动
        print("\n[1] 等待应用启动...")
        time.sleep(5)
        print("  ✓ 应用已启动")
        
        # 2. 获取屏幕尺寸
        print("\n[2] 获取屏幕信息...")
        screen_size = driver.get_window_size()
        width = screen_size['width']
        height = screen_size['height']
        print(f"  ✓ 屏幕尺寸: {width} x {height}")
        
        # 3. 截图
        print("\n[3] 截图...")
        screenshot_path = "screenshot_01.png"
        driver.save_screenshot(screenshot_path)
        print(f"  ✓ 截图已保存: {screenshot_path}")
        
        # 4. 获取页面源（XML）
        print("\n[4] 获取页面元素树...")
        try:
            page_source = driver.page_source
            # 保存到文件
            with open("page_source.xml", "w", encoding="utf-8") as f:
                f.write(page_source)
            print(f"  ✓ 页面源已保存: page_source.xml")
            
            # 统计元素数量
            element_count = page_source.count("<node")
            print(f"  ✓ 页面元素数量: {element_count}")
        except Exception as e:
            print(f"  ⚠ 获取页面源失败: {e}")
        
        # 5. 尝试查找元素
        print("\n[5] 查找界面元素...")
        
        # 查找包含"开始"的元素
        try:
            elements = driver.find_elements(by="xpath", value="//*[contains(@text, '开始')]")
            print(f"  ✓ 找到 {len(elements)} 个包含'开始'的元素")
            
            if elements:
                print(f"    第一个元素的文本: {elements[0].text}")
        except Exception as e:
            print(f"  ⚠ 查找元素失败: {e}")
        
        # 6. 点击屏幕中心（示例操作）
        print("\n[6] 点击屏幕中心...")
        center_x = width // 2
        center_y = height // 2
        driver.tap([(center_x, center_y)])
        print(f"  ✓ 已点击坐标: ({center_x}, {center_y})")
        
        # 7. 再次截图
        print("\n[7] 再次截图...")
        time.sleep(2)
        screenshot_path = "screenshot_02.png"
        driver.save_screenshot(screenshot_path)
        print(f"  ✓ 截图已保存: {screenshot_path}")
        
        # 8. 返回桌面
        print("\n[8] 返回桌面...")
        driver.press_keycode(3)  # HOME 键
        time.sleep(2)
        print("  ✓ 已返回桌面")
        
        print("\n" + "="*60)
        print("✓ 所有测试操作完成")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ 测试过程中出错: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "#"*60)
    print("#" + " "*58 + "#")
    print("#     同城游掼蛋 - Appium 自动化测试" + " "*17 + "#")
    print("#" + " "*58 + "#")
    print("#"*60)
    
    driver = None
    
    try:
        # 1. 检查设备
        device_id = check_adb_devices()
        if not device_id:
            print("\n✗ 未找到设备，测试终止")
            return
        
        # 2. 启动 Appium Server
        if not start_appium_server():
            print("\n✗ Appium Server 启动失败，测试终止")
            return
        
        # 3. 创建 Driver
        driver = create_driver(device_id)
        if not driver:
            print("\n✗ Driver 创建失败，测试终止")
            return
        
        # 4. 执行测试
        success = test_basic_operations(driver)
        
        if success:
            print("\n✓ 测试成功完成！")
            print("\n生成的文件:")
            print("  - screenshot_01.png (初始截图)")
            print("  - screenshot_02.png (操作后截图)")
            print("  - page_source.xml (页面元素树)")
        else:
            print("\n✗ 测试过程中出现错误")
            
    except KeyboardInterrupt:
        print("\n\n⚠ 用户中断测试")
    except Exception as e:
        print(f"\n\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 清理资源
        if driver:
            print("\n正在关闭 Driver...")
            try:
                driver.quit()
                print("✓ Driver 已关闭")
            except:
                pass
        
        print("\n" + "="*60)
        print("测试结束")
        print("="*60)


if __name__ == "__main__":
    main()
