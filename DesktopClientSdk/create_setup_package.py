#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 setup_package.py 脚本
用于从 build/lib 目录打包 wheel
"""

import os

SETUP_CONTENT = '''from setuptools import setup
import os
import glob

def find_all_packages(base_dir):
    """手动查找所有包（包含 __init__.py 的目录）"""
    packages = []
    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', '__MACOSX']]
        
        if '__init__.py' in files:
            rel_path = os.path.relpath(root, base_dir)
            if rel_path == '.':
                pkg = 'desktop_client'
            else:
                pkg = rel_path.replace(os.sep, '.')
            
            if pkg.startswith('desktop_client') or pkg == 'desktop_client':
                packages.append(pkg)
    
    return sorted(packages)

# 查找所有包
packages = find_all_packages('lib')

print("=" * 50)
print(f"找到 {len(packages)} 个包:")
for i, pkg in enumerate(packages[:10]):
    print(f"  {i+1}. {pkg}")
if len(packages) > 10:
    print(f"  ... 以及其他 {len(packages) - 10} 个包")

# 统计文件
so_files = glob.glob('lib/**/*.so', recursive=True)
pyd_files = glob.glob('lib/**/*.pyd', recursive=True)
dll_files = glob.glob('lib/**/*.dll', recursive=True)
py_files = glob.glob('lib/**/*.py', recursive=True)

print(f"\\nlib 目录中的文件统计:")
print(f"  - .so 文件: {len(so_files)}")
print(f"  - .pyd 文件: {len(pyd_files)}")
print(f"  - .dll 文件: {len(dll_files)}")
print(f"  - .py 文件: {len(py_files)}")
print(f"  - 二进制文件总数: {len(so_files) + len(pyd_files) + len(dll_files)}")

# 显示示例文件
if so_files:
    print(f"\\n示例 .so 文件（前 5 个）:")
    for f in so_files[:5]:
        print(f"  - {f}")
if pyd_files:
    print(f"\\n示例 .pyd 文件（前 5 个）:")
    for f in pyd_files[:5]:
        print(f"  - {f}")

# 构建每个包的 package_data
package_data = {}
for pkg in packages:
    pkg_path = os.path.join('lib', pkg.replace('.', os.sep))
    
    if not os.path.isdir(pkg_path):
        continue
    
    files_in_pkg = []
    for root, dirs, filenames in os.walk(pkg_path):
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git']]
        for filename in filenames:
            if filename.endswith(('.so', '.pyd', '.dll', '.dylib', '.py')):
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, pkg_path)
                files_in_pkg.append(rel_path)
    
    if files_in_pkg:
        package_data[pkg] = files_in_pkg

print(f"\\n为 {len(package_data)} 个包配置了 package_data")

# 显示几个包的配置示例
pkg_examples = list(package_data.keys())[:3]
for pkg in pkg_examples:
    print(f"\\n{pkg}: {len(package_data[pkg])} 个文件")
    for f in package_data[pkg][:5]:
        print(f"    - {f}")
    if len(package_data[pkg]) > 5:
        print(f"    ... 以及其他 {len(package_data[pkg]) - 5} 个文件")

print("=" * 50)
print("\\n开始打包...\\n")

setup(
    name='bkAutoRobot',
    version='0.0.34',
    author='auto-engine',
    author_email='support@example.com',
    description='RPA Framework - Desktop Client SDK (Hybrid Build)',
    long_description='RPA Framework - Desktop Client SDK with Cython compiled + PyArmor encrypted',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://www.example.com',
    keywords=['automation', 'desktop', 'rpa'],
    packages=packages,
    package_dir={'': 'lib'},
    package_data=package_data,
    include_package_data=False,
    python_requires='>=3.6',
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'License :: OSI Approved :: Apache Software License',
        'Operating System :: OS Independent',
    ],
    zip_safe=False,
)
'''

def main():
    output_file = 'build/setup_package.py'
    
    # 确保 build 目录存在
    os.makedirs('build', exist_ok=True)
    
    # 写入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(SETUP_CONTENT)
    
    print(f"✓ {output_file} 已创建")

if __name__ == '__main__':
    main()

