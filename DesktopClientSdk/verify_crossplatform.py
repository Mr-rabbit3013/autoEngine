#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证跨平台加密打包是否成功
"""

import sys
import platform

def verify_imports():
    """验证关键模块是否可以正常导入"""
    print("=" * 60)
    print("验证跨平台加密打包")
    print("=" * 60)
    print(f"Python 版本: {sys.version}")
    print(f"操作系统: {platform.system()} {platform.release()}")
    print(f"架构: {platform.machine()}")
    print("=" * 60)
    
    test_modules = [
        "desktop_client",
        "desktop_client.cloud_engine_core",
        "desktop_client.cloud_engine_context",
        "desktop_client.clients.engine_manager",
        "desktop_client.drivers.automation_impl.automator_client_impl",
        "desktop_client.drivers.webdriver_impl.webdriver_impl",
        "desktop_client.models",
        "desktop_client.utils",
    ]
    
    success_count = 0
    failed_modules = []
    
    for module_name in test_modules:
        try:
            __import__(module_name)
            print(f"✅ {module_name}")
            success_count += 1
        except Exception as e:
            print(f"❌ {module_name}: {e}")
            failed_modules.append((module_name, str(e)))
    
    print("=" * 60)
    print(f"导入测试结果: {success_count}/{len(test_modules)} 成功")
    
    if failed_modules:
        print("\n失败的模块:")
        for module, error in failed_modules:
            print(f"  - {module}")
            print(f"    错误: {error}")
        print("=" * 60)
        return False
    else:
        print("✅ 所有模块导入成功！跨平台支持正常工作")
        print("=" * 60)
        return True

if __name__ == "__main__":
    success = verify_imports()
    sys.exit(0 if success else 1)

