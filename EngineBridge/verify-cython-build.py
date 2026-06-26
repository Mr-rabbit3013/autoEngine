#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证 engineBridge Cython 编译是否成功的测试脚本
"""

import os
import sys
from pathlib import Path

def count_files(directory, extension):
    """统计指定扩展名的文件数量"""
    count = 0
    for root, dirs, files in os.walk(directory):
        # 排除 __pycache__ 和特殊目录
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', 'build', 'dist']]
        for file in files:
            if file.endswith(extension):
                count += 1
    return count

def main():
    print("=" * 60)
    print("Engine Bridge Cython 编译验证")
    print("=" * 60)
    
    engine_bridge_path = Path(__file__).parent / 'engine_bridge'
    
    if not engine_bridge_path.exists():
        print("❌ 错误: engine_bridge 目录不存在!")
        return False
    
    # 统计文件
    py_count = count_files(engine_bridge_path, '.py')
    so_count = count_files(engine_bridge_path, '.so')
    pyd_count = count_files(engine_bridge_path, '.pyd')
    c_count = count_files(engine_bridge_path, '.c')
    
    print(f"\n文件统计:")
    print(f"  .py  文件: {py_count}")
    print(f"  .so  文件: {so_count}")
    print(f"  .pyd 文件: {pyd_count}")
    print(f"  .c   文件: {c_count} (应该为 0)")
    
    # 检查编译状态
    compiled_count = so_count + pyd_count
    if compiled_count > 0:
        print(f"\n✅ 检测到 {compiled_count} 个编译后的文件")
        
        if c_count > 0:
            print(f"⚠️  警告: 发现 {c_count} 个 .c 文件，建议清理")
        
        if py_count > 20:
            print(f"⚠️  警告: 仍有 {py_count} 个 .py 文件（可能包括 __init__.py）")
        
    else:
        print("\n❌ 未检测到编译后的文件，可能尚未编译")
        return False
    
    # 尝试导入模块
    print(f"\n尝试导入模块...")
    try:
        sys.path.insert(0, str(engine_bridge_path.parent))
        import engine_bridge
        print(f"✅ 成功导入 engine_bridge")
        
        # 尝试导入子模块
        submodules_to_test = [
            ('engine_bridge.cloud_bridge', 'cloud_bridge'),
            ('engine_bridge.engine_android_bridge', 'engine_android_bridge'),
            ('engine_bridge.engine_automator_bridge', 'engine_automator_bridge'),
            ('engine_bridge.engine_webdriver_bridge', 'engine_webdriver_bridge'),
        ]
        
        for module_name, display_name in submodules_to_test:
            try:
                __import__(module_name)
                print(f"✅ 成功导入 {display_name}")
            except Exception as e:
                print(f"⚠️  导入 {display_name} 失败: {e}")
            
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 60)
    print("✅ 验证完成!")
    print("=" * 60)
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

