# -*- coding:utf-8 -*-
"""
同城游掼蛋 Appium 测试脚本

前提条件：
1. Appium Server 已在命令行启动：appium
2. Android 设备已连接：adb devices
3. 同城游掼蛋应用已安装在手机上

运行方式：
python test_guandan.py
"""

import os
import time
from appium import webdriver
from appium.options.android import UiAutomator2Options


def main():
    print("="*60)
    print("同城游掼蛋 - Appium 自动化测试")
    print("="*60)
    
    driver = None
    
    try:
        # ========== 1. 配置连接参数 ==========
        print("\n[1] 配置 Appium 连接参数...")
        
        # 选择连接方式
        print("\n请选择连接方式:")
        print("  1. 连接到当前前台应用（需要先手动打开应用）")
        print("  2. 自动启动同城游掼蛋应用")
        
        try:
            choice = input("\n请选择 (1/2，默认1): ").strip() or "1"
        except:
            choice = "1"
        
        options = UiAutomator2Options()
        options.platform_name = "Android"
        options.automation_name = "UiAutomator2"
        options.device_name = "Android Device"
        
        if choice == "2":
            # 方式二：自动启动应用
            print("\n使用自动启动模式")
            options.app_package = "com.uc108.mobile.hagd.samsung"
            options.app_activity = "com.jumper.samsungaccount.certification.IdCardActivity"
            print(f"  应用包名: {options.app_package}")
            print(f"  启动 Activity: {options.app_activity}")
        else:
            # 方式一：连接到当前应用
            print("\n使用当前应用模式")
            print("  提示: 请确保同城游掼蛋应用已在手机上打开")
        
        # 其他配置
        options.no_reset = True
        options.full_reset = False
        options.new_command_timeout = 300
        options.auto_grant_permissions = True
        
        print("  ✓ 配置完成")
        print(f"    应用包名: {options.app_package}")
        print(f"    启动 Activity: {options.app_activity}")
        
        # ========== 2. 连接 Appium Server ==========
        print("\n[2] 连接 Appium Server (http://127.0.0.1:4723)...")
        
        try:
            driver = webdriver.Remote(
                "http://127.0.0.1:4723",
                # "http://127.0.0.1:4723/wd/hub",
                options=options
            )
            print("  ✓ 连接成功")
            
            # 获取当前应用信息
            current_package = driver.current_package
            current_activity = driver.current_activity
            print(f"  ✓ 当前应用: {current_package}")
            print(f"  ✓ 当前 Activity: {current_activity}")
            
        except Exception as e:
            print(f"\n✗ 连接失败: {e}")
            print("\n可能的原因:")
            print("  1. Appium Server 未启动或端口不对（默认 4723）")
            print("  2. 设备未连接（运行 'adb devices' 检查）")
            print("  3. UiAutomator2 driver 未安装")
            print("  4. 如果选择方式1，确保手机上已打开应用")
            print("  5. 如果选择方式2，检查 appPackage 和 appActivity 是否正确")
            print("\n建议:")
            print("  - 确认 Appium 正在运行: 在命令行看是否有日志输出")
            print("  - 确认设备已连接: adb devices")
            print("  - 重新选择方式2（自动启动应用）试试")
            return
        
        # ========== 3. 等待应用启动 ==========
        print("\n[3] 等待应用启动...")
        time.sleep(5)
        print("  ✓ 应用已启动")
        
        # ========== 4. 获取屏幕信息 ==========
        print("\n[4] 获取屏幕信息...")
        screen_size = driver.get_window_size()
        width = screen_size['width']
        height = screen_size['height']
        print(f"  ✓ 屏幕尺寸: {width} x {height}")
        
        # ========== 5. 截图 ==========
        print("\n[5] 截图保存...")
        screenshot_path = "guandan_screenshot.png"
        driver.save_screenshot(screenshot_path)
        print(f"  ✓ 截图已保存: {screenshot_path}")
        
        # ========== 6. 获取页面元素树 ==========
        print("\n[6] 获取页面元素树...")
        try:
            page_source = driver.page_source
            
            # 保存到文件
            xml_path = "guandan_page_source.xml"
            with open(xml_path, "w", encoding="utf-8") as f:
                f.write(page_source)
            
            # 统计元素数量
            element_count = page_source.count("<node")
            
            print(f"  ✓ 页面元素树已保存: {xml_path}")
            print(f"  ✓ 元素数量: {element_count}")
            
        except Exception as e:
            print(f"  ⚠ 获取页面源失败: {e}")
        
        # ========== 7. 查找界面元素 ==========
        print("\n[7] 查找界面元素...")

        elements = driver.find_elements(
            by="xpath",
            value=f"//*[contains(@text, '确定')]"
        )
        element = elements[0] if elements else None
        if element:
            print(f"  ✓ 找到元素: {element.text}")
            element.click()
        else:
            print("  - 未找到元素")
        a = input("\n按任意键继续...")
        input_name_elements = driver.find_element(
            by="xpath",
            value="//*[contains(@hint, '真实姓名')]"
        )
        input_name_element = input_name_elements[0] if input_name_elements else None
        if input_name_element:
            print(f"  ✓ 找到元素: {input_name_element.text}")
            input_name_element.click()
        else:
            print("  - 未找到元素")

        submit_elements = driver.find_elements(
            by="xpath",
            value=f"//*[contains(@text, '提交审核')]"
        )
        submit_element = submit_elements[0] if submit_elements else None

        # 查找包含特定文本的元素
        search_texts = ["开始", "游戏", "登录", "注册"]
        
        for text in search_texts:
            try:
                elements = driver.find_elements(
                    by="xpath",
                    value=f"//*[contains(@text, '{text}')]"
                )
                
                if elements:
                    print(f"  ✓ 找到 {len(elements)} 个包含'{text}'的元素")
                    # 打印第一个元素的文本
                    if elements[0].text:
                        print(f"    文本: {elements[0].text}")
                else:
                    print(f"  - 未找到包含'{text}'的元素")
                    
            except Exception as e:
                print(f"  - 查找'{text}'失败: {e}")
        
        # ========== 8. 根据 resource-id 查找元素 ==========
        print("\n[8] 根据 resource-id 查找元素...")
        try:
            # 查找特定 resource-id 的元素（需要根据实际页面调整）
            elements = driver.find_elements(
                by="id",
                value="com.uc108.mobile.hagd.samsung:id/*"
            )
            print(f"  ✓ 找到 {len(elements)} 个元素")
        except Exception as e:
            print(f"  ⚠ 查找失败（这是正常的，需要根据实际页面调整）: {e}")
        
        # ========== 9. 点击操作示例 ==========
        print("\n[9] 点击屏幕中心...")
        center_x = width // 2
        center_y = height // 2
        
        try:
            driver.tap([(center_x, center_y)])
            print(f"  ✓ 已点击坐标: ({center_x}, {center_y})")
            time.sleep(2)
            
            # 再次截图
            screenshot_path2 = "guandan_after_click.png"
            driver.save_screenshot(screenshot_path2)
            print(f"  ✓ 点击后截图已保存: {screenshot_path2}")
            
        except Exception as e:
            print(f"  ⚠ 点击失败: {e}")
        
        # ========== 10. 滑动操作示例 ==========
        print("\n[10] 滑动操作示例...")
        try:
            # 从下往上滑动
            start_x = width // 2
            start_y = int(height * 0.8)
            end_y = int(height * 0.2)
            
            driver.swipe(start_x, start_y, start_x, end_y, 500)
            print(f"  ✓ 滑动完成: ({start_x}, {start_y}) -> ({start_x}, {end_y})")
            time.sleep(2)
            
        except Exception as e:
            print(f"  ⚠ 滑动失败: {e}")
        
        # ========== 测试完成 ==========
        print("\n" + "="*60)
        print("✓ 测试完成！")
        print("="*60)
        print("\n生成的文件:")
        print("  1. guandan_screenshot.png - 初始截图")
        print("  2. guandan_page_source.xml - 页面元素树")
        print("  3. guandan_after_click.png - 点击后截图")
        print("\n提示:")
        print("  - 查看 XML 文件可以了解页面结构")
        print("  - 根据元素信息可以编写更精确的自动化脚本")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # 清理资源
        if driver:
            print("\n正在关闭连接...")
            try:
                driver.quit()
                print("✓ 连接已关闭")
            except:
                pass
        
        print("\n测试结束")


if __name__ == "__main__":
    main()
