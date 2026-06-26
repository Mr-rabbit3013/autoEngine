#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证 Cython 构建 - 检查编译产物是否在正确位置
"""

import os
import sys
from pathlib import Path

def check_source_clean():
    """检查源代码目录是否干净"""
    print("=" * 60)
    print("检查 1: 源代码目录是否干净")
    print("=" * 60)
    
    desktop_client = Path('desktop_client')
    issues = []
    
    # 检查 .so 文件
    so_files = list(desktop_client.rglob('*.so'))
    if so_files:
        issues.append(f"发现 {len(so_files)} 个 .so 文件")
        for f in so_files[:5]:
            print(f"  ⚠️  {f}")
    
    # 检查 .pyd 文件
    pyd_files = list(desktop_client.rglob('*.pyd'))
    if pyd_files:
        issues.append(f"发现 {len(pyd_files)} 个 .pyd 文件")
        for f in pyd_files[:5]:
            print(f"  ⚠️  {f}")
    
    # 检查 .c 文件
    c_files = list(desktop_client.rglob('*.c'))
    if c_files:
        issues.append(f"发现 {len(c_files)} 个 .c 文件")
        for f in c_files[:5]:
            print(f"  ⚠️  {f}")
    
    if issues:
        print("\n❌ 源代码目录不干净:")
        for issue in issues:
            print(f"  - {issue}")
        print("\n建议运行: ./clean.sh")
        return False
    else:
        print("\n✅ 源代码目录干净！")
        return True


def check_build_directory():
    """检查 build 目录是否包含编译产物"""
    print("\n" + "=" * 60)
    print("检查 2: build 目录中的编译产物")
    print("=" * 60)
    
    build_lib = Path('build/lib/desktop_client')
    
    if not build_lib.exists():
        print("⚠️  build/lib/desktop_client/ 不存在")
        print("   (如果还未编译，这是正常的)")
        return None
    
    # 统计文件
    py_files = len(list(build_lib.rglob('*.py')))
    so_files = len(list(build_lib.rglob('*.so')))
    pyd_files = len(list(build_lib.rglob('*.pyd')))
    
    print(f"\nbuild/lib/desktop_client/ 文件统计:")
    print(f"  .py  文件: {py_files} (应该只有 __init__.py)")
    print(f"  .so  文件: {so_files}")
    print(f"  .pyd 文件: {pyd_files}")
    
    compiled_count = so_files + pyd_files
    if compiled_count > 0:
        print(f"\n✅ build 目录包含 {compiled_count} 个编译文件")
        return True
    else:
        print("\n⚠️  build 目录中没有编译文件")
        return False


def check_dist_directory():
    """检查 dist 目录是否有 wheel 包"""
    print("\n" + "=" * 60)
    print("检查 3: dist 目录中的 wheel 包")
    print("=" * 60)
    
    dist = Path('dist')
    
    if not dist.exists():
        print("⚠️  dist 目录不存在")
        return None
    
    whl_files = list(dist.glob('*.whl'))
    
    if whl_files:
        print(f"\n✅ 找到 {len(whl_files)} 个 wheel 包:")
        for whl in whl_files:
            size = whl.stat().st_size / 1024 / 1024  # MB
            print(f"  - {whl.name} ({size:.2f} MB)")
        return True
    else:
        print("\n⚠️  dist 目录中没有 wheel 包")
        return False


def main():
    print("\n")
    print("🔍 Cython 构建验证")
    print("")
    
    # 检查
    source_clean = check_source_clean()
    build_ok = check_build_directory()
    dist_ok = check_dist_directory()
    
    # 总结
    print("\n" + "=" * 60)
    print("验证总结")
    print("=" * 60)
    
    all_good = True
    
    if source_clean:
        print("✅ 源代码目录: 干净（无编译产物）")
    else:
        print("❌ 源代码目录: 有编译产物污染")
        all_good = False
    
    if build_ok is True:
        print("✅ build 目录: 包含编译产物")
    elif build_ok is False:
        print("⚠️  build 目录: 无编译文件")
    else:
        print("⚠️  build 目录: 不存在")
    
    if dist_ok is True:
        print("✅ dist 目录: 已生成 wheel 包")
    elif dist_ok is False:
        print("⚠️  dist 目录: 未生成 wheel 包")
    else:
        print("⚠️  dist 目录: 不存在")
    
    print("\n" + "=" * 60)
    
    if all_good:
        print("✅ 验证通过！构建配置正确。")
        return 0
    else:
        print("❌ 验证失败：源代码目录被污染")
        print("\n解决方案:")
        print("  1. 运行 ./clean.sh 清理")
        print("  2. 重新运行 ./build.sh 编译")
        return 1


if __name__ == '__main__':
    sys.exit(main())

