#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证构建过程是否保持源代码目录干净
"""

import os
import sys
from pathlib import Path

def check_source_directory_clean():
    """检查源代码目录是否干净（无编译产物）"""
    print("=" * 60)
    print("验证源代码目录是否干净")
    print("=" * 60)
    
    desktop_client = Path('desktop_client')
    
    if not desktop_client.exists():
        print("❌ 错误: desktop_client 目录不存在!")
        return False
    
    issues = []
    
    # 检查 .so 文件
    so_files = list(desktop_client.rglob('*.so'))
    if so_files:
        issues.append(f"发现 {len(so_files)} 个 .so 文件")
        for f in so_files[:5]:  # 只显示前5个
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
    
    # 检查 .cpp 文件
    cpp_files = list(desktop_client.rglob('*.cpp'))
    if cpp_files:
        issues.append(f"发现 {len(cpp_files)} 个 .cpp 文件")
        for f in cpp_files[:5]:
            print(f"  ⚠️  {f}")
    
    if issues:
        print("\n❌ 源代码目录不干净:")
        for issue in issues:
            print(f"  - {issue}")
        print("\n建议运行: ./clean.sh")
        return False
    else:
        print("\n✅ 源代码目录干净，无编译产物！")
        return True


def check_build_directory():
    """检查构建目录是否存在且包含编译产物"""
    print("\n" + "=" * 60)
    print("验证构建目录")
    print("=" * 60)
    
    build_lib = Path('build_lib/desktop_client')
    
    if not build_lib.exists():
        print("⚠️  构建目录 build_lib/desktop_client/ 不存在")
        print("   (如果还未编译，这是正常的)")
        return None
    
    # 统计文件
    py_files = len(list(build_lib.rglob('*.py')))
    so_files = len(list(build_lib.rglob('*.so')))
    pyd_files = len(list(build_lib.rglob('*.pyd')))
    
    print(f"\n构建目录文件统计:")
    print(f"  .py  文件: {py_files}")
    print(f"  .so  文件: {so_files}")
    print(f"  .pyd 文件: {pyd_files}")
    
    compiled_count = so_files + pyd_files
    if compiled_count > 0:
        print(f"\n✅ 构建目录包含 {compiled_count} 个编译文件")
        return True
    else:
        print("\n⚠️  构建目录中没有编译文件")
        return False


def check_dist_directory():
    """检查 dist 目录是否存在 wheel 包"""
    print("\n" + "=" * 60)
    print("验证分发包")
    print("=" * 60)
    
    dist = Path('dist')
    
    if not dist.exists():
        print("⚠️  dist 目录不存在")
        print("   (如果还未打包，这是正常的)")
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
    
    # 检查源代码目录
    source_clean = check_source_directory_clean()
    
    # 检查构建目录
    build_ok = check_build_directory()
    
    # 检查分发包
    dist_ok = check_dist_directory()
    
    # 总结
    print("\n" + "=" * 60)
    print("验证总结")
    print("=" * 60)
    
    if source_clean:
        print("✅ 源代码目录: 干净")
    else:
        print("❌ 源代码目录: 有编译产物污染")
    
    if build_ok is True:
        print("✅ 构建目录: 正常")
    elif build_ok is False:
        print("⚠️  构建目录: 无编译文件")
    else:
        print("⚠️  构建目录: 不存在")
    
    if dist_ok is True:
        print("✅ 分发包: 已生成")
    elif dist_ok is False:
        print("⚠️  分发包: 未生成")
    else:
        print("⚠️  分发包: dist 目录不存在")
    
    print("\n" + "=" * 60)
    
    # 返回状态
    if source_clean and (build_ok is not False) and (dist_ok is not False):
        print("✅ 验证通过！")
        return 0
    elif not source_clean:
        print("❌ 验证失败：源代码目录不干净")
        return 1
    else:
        print("⚠️  部分检查未通过（可能还未构建）")
        return 0


if __name__ == '__main__':
    sys.exit(main())

