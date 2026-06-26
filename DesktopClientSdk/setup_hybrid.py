#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
混合编译配置 - Cython编译 + PyArmor加密
- models/, runtime/, utils/, execute/, ext_modules/, clients/, communications/ 用 Cython 编译成 .so
- drivers/ 用 PyArmor 加密
- 其他保持原样
"""
import sys
import os
import shutil
import subprocess
from setuptools import setup, find_packages
from Cython.Build import cythonize

# -------------------------- 配置区 --------------------------
SOURCE_DIR = "desktop_client"
BUILD_LIB_DIR = "build/lib"
ENCRYPT_TEMP_DIR = "build/encrypt_temp"
ENCRYPTED_OUTPUT_DIR = "build/encrypted"

# 需要用 Cython 编译的文件夹
CYTHON_DIRS = [
    'models',
    'runtime', 
    'utils',
    'execute',
    'ext_modules',
    'clients',
    'communications'
]

# Cython 编译时需要排除的子目录
CYTHON_EXCLUDE_PATHS = [
    'clients/callback',  # 回调接口，不编译（外部需要继承使用）
    'communications/observables',  # 可观察对象接口，不编译
]

# 需要用 PyArmor 加密的文件夹
ENCRYPT_DIRS = [
    'drivers'  # 注意：drivers/automation_impl/uiautomation/ 会在加密后单独复制（不加密）
]

# 不需要加密的子目录（在加密目录中排除）
ENCRYPT_EXCLUDE_DIRS = [
    'automation_impl/uiautomation'  # UIAutomation 模块保持原样
]

# 保持原样的文件（通常是 __init__.py）
KEEP_AS_IS = ['__init__.py']
# -----------------------------------------------------------


def get_pyarmor_cmd():
    """获取pyarmor命令"""
    possible_cmds = [
        "pyarmor",
        os.path.expanduser("~/Library/Python/3.9/bin/pyarmor"),
        os.path.expanduser("~/.local/bin/pyarmor"),
    ]
    
    for cmd in possible_cmds:
        try:
            subprocess.run(
                [cmd, "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            return cmd
        except:
            continue
    return None


def get_pyarmor_version(pyarmor_cmd):
    """获取pyarmor版本"""
    try:
        result = subprocess.run(
            [pyarmor_cmd, "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        version_str = result.stdout.strip()
        import re
        match = re.search(r'(\d+)\.', version_str)
        if match:
            major_version = int(match.group(1))
            return major_version, version_str
        return None, version_str
    except:
        return None, None


def get_cython_files():
    """获取需要用 Cython 编译的 Python 文件"""
    cython_files = []
    
    for cython_dir in CYTHON_DIRS:
        dir_path = os.path.join(SOURCE_DIR, cython_dir)
        if not os.path.exists(dir_path):
            print(f"⚠️  警告：目录不存在：{dir_path}")
            continue
            
        for root, dirs, files in os.walk(dir_path):
            dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git']]
            
            for file in files:
                if file.endswith('.py'):
                    # __init__.py 保持原样
                    if file in KEEP_AS_IS:
                        continue
                    
                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, '.')
                    
                    # 检查是否在排除列表中
                    should_exclude = False
                    for exclude_path in CYTHON_EXCLUDE_PATHS:
                        exclude_full = os.path.join(SOURCE_DIR, exclude_path)
                        if file_path.startswith(exclude_full):
                            should_exclude = True
                            break
                    
                    if not should_exclude:
                        cython_files.append(rel_path)
    
    return cython_files


def prepare_encrypt_files():
    """准备需要加密的文件"""
    print("\n=== 准备需要加密的文件 ===")
    
    # 清理临时目录
    if os.path.exists(ENCRYPT_TEMP_DIR):
        shutil.rmtree(ENCRYPT_TEMP_DIR)
    os.makedirs(ENCRYPT_TEMP_DIR, exist_ok=True)
    
    # 复制需要加密的文件夹
    for encrypt_dir in ENCRYPT_DIRS:
        src_path = os.path.join(SOURCE_DIR, encrypt_dir)
        if not os.path.exists(src_path):
            print(f"⚠️  警告：目录不存在：{src_path}")
            continue
        
        dst_path = os.path.join(ENCRYPT_TEMP_DIR, encrypt_dir)
        shutil.copytree(
            src_path, 
            dst_path,
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo')
        )
        print(f"✓ 已复制需要加密的目录：{src_path} -> {dst_path}")
    
    print("=== 文件准备完成 ===")


def run_pyarmor_encrypt(pyarmor_cmd, major_version):
    """执行 PyArmor 加密"""
    print(f"\n=== 开始 PyArmor 加密 ===")
    
    # 清理输出目录
    if os.path.exists(ENCRYPTED_OUTPUT_DIR):
        shutil.rmtree(ENCRYPTED_OUTPUT_DIR)
    os.makedirs(ENCRYPTED_OUTPUT_DIR, exist_ok=True)
    
    # 对每个需要加密的文件夹单独执行加密
    for encrypt_dir in ENCRYPT_DIRS:
        src_dir = os.path.join(ENCRYPT_TEMP_DIR, encrypt_dir)
        if not os.path.exists(src_dir):
            continue
        
        out_dir = os.path.join(ENCRYPTED_OUTPUT_DIR, encrypt_dir)
        
        if major_version >= 8:
            # PyArmor 8.x/9.x
            encrypt_cmd = [
                pyarmor_cmd,
                "gen",
                "-O", out_dir,
                "-r",
                src_dir
            ]
        else:
            # PyArmor 7.x
            encrypt_cmd = [
                pyarmor_cmd,
                "obfuscate",
                "--output", out_dir,
                "--recursive",
                src_dir
            ]
        
        print(f"执行加密命令：{' '.join(encrypt_cmd)}")
        
        try:
            result = subprocess.run(
                encrypt_cmd,
                capture_output=True,
                text=True,
                check=True,
                encoding="utf-8"
            )
            print(f"✓ 加密成功：{encrypt_dir}")
        except subprocess.CalledProcessError as e:
            print(f"❌ 加密失败：{encrypt_dir}")
            print(f"错误输出：\n{e.stderr}")
            raise
    
    print("=== PyArmor 加密完成 ===")


def copy_encrypted_to_build():
    """将加密后的文件复制到构建目录"""
    print("\n=== 复制加密文件到构建目录 ===")
    
    dest_base = os.path.join(BUILD_LIB_DIR, SOURCE_DIR)
    
    for encrypt_dir in ENCRYPT_DIRS:
        src_dir = os.path.join(ENCRYPTED_OUTPUT_DIR, encrypt_dir)
        if not os.path.exists(src_dir):
            continue
        
        dst_dir = os.path.join(dest_base, encrypt_dir)
        
        # 如果目标目录存在，先删除
        if os.path.exists(dst_dir):
            shutil.rmtree(dst_dir)
        
        # 复制加密后的文件
        shutil.copytree(src_dir, dst_dir)
        print(f"✓ 已复制加密文件：{src_dir} -> {dst_dir}")
    
    print("=== 加密文件复制完成 ===")


def copy_non_compiled_files():
    """复制不需要编译的文件（如 __init__.py）"""
    print("\n=== 复制不需要编译的文件 ===")
    
    dest_base = os.path.join(BUILD_LIB_DIR, SOURCE_DIR)
    os.makedirs(dest_base, exist_ok=True)
    
    # 复制根目录的 __init__.py
    for filename in KEEP_AS_IS:
        src_file = os.path.join(SOURCE_DIR, filename)
        if os.path.exists(src_file):
            dst_file = os.path.join(dest_base, filename)
            shutil.copy2(src_file, dst_file)
            print(f"✓ 已复制：{src_file} -> {dst_file}")
    
    # 复制各个子目录中的 __init__.py
    for root, dirs, files in os.walk(SOURCE_DIR):
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', 'build', 'dist']]
        
        for file in files:
            if file in KEEP_AS_IS:
                src_file = os.path.join(root, file)
                rel_path = os.path.relpath(src_file, SOURCE_DIR)
                dst_file = os.path.join(dest_base, rel_path)
                
                # 确保目标目录存在
                os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                
                # 只复制不在加密目录和编译目录中的文件
                in_encrypt_dir = any(rel_path.startswith(d) for d in ENCRYPT_DIRS)
                in_cython_dir = any(rel_path.startswith(d) for d in CYTHON_DIRS)
                
                if not in_encrypt_dir and not in_cython_dir:
                    if not os.path.exists(dst_file):
                        shutil.copy2(src_file, dst_file)
                        print(f"✓ 已复制：{src_file}")
    
    print("=== 文件复制完成 ===")


def copy_other_dirs():
    """复制其他不需要编译或加密的目录"""
    print("\n=== 复制其他目录 ===")
    
    dest_base = os.path.join(BUILD_LIB_DIR, SOURCE_DIR)
    
    # 获取所有需要处理的目录
    all_dirs = set(CYTHON_DIRS + ENCRYPT_DIRS)
    
    # 遍历源目录，找到其他目录
    for item in os.listdir(SOURCE_DIR):
        src_path = os.path.join(SOURCE_DIR, item)
        
        # 跳过文件和特殊目录
        if not os.path.isdir(src_path):
            continue
        if item in ['__pycache__', '.git', 'build', 'dist']:
            continue
        
        # 如果不在编译或加密列表中，直接复制
        if item not in all_dirs:
            dst_path = os.path.join(dest_base, item)
            
            if os.path.exists(dst_path):
                shutil.rmtree(dst_path)
            
            shutil.copytree(
                src_path,
                dst_path,
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo')
            )
            print(f"✓ 已复制目录：{src_path} -> {dst_path}")
    
    print("=== 其他目录复制完成 ===")


# ========================= 主流程 =========================

print("==========================================")
print("开始混合编译打包")
print("==========================================")

# 步骤 1: 获取需要 Cython 编译的文件
cython_modules = get_cython_files()
print(f"\n找到 {len(cython_modules)} 个文件需要 Cython 编译")
for i, module in enumerate(cython_modules[:5], 1):
    print(f"  {i}. {module}")
if len(cython_modules) > 5:
    print(f"  ... 以及其他 {len(cython_modules) - 5} 个文件")

# 步骤 2: 使用 Cython 编译
print("\n=== 开始 Cython 编译 ===")
ext_modules = cythonize(
    cython_modules,
    compiler_directives={
        'language_level': 3,
        'always_allow_keywords': True,
    },
    build_dir='build/cython_temp',
)
print("=== Cython 配置完成 ===")

# 步骤 3: 准备和执行 PyArmor 加密
print("\n=== 检查 PyArmor 环境 ===")
pyarmor_cmd = get_pyarmor_cmd()
if pyarmor_cmd is None:
    print("❌ 未找到 pyarmor，跳过加密步骤")
    print(f"提示：安装 pyarmor：{sys.executable} -m pip install pyarmor")
    encrypt_enabled = False
else:
    major_version, version_str = get_pyarmor_version(pyarmor_cmd)
    print(f"✓ 找到 pyarmor {version_str}")
    encrypt_enabled = True

# 配置 setup
# 注意：由于已在 build-hybrid.sh 中删除了编译目录中的 .py 文件（保留 __init__.py）
# 这里只需要指定包含哪些文件类型即可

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
    packages=find_packages(exclude=['tests', 'build', 'dist']),
    package_data={
        # 包含所有二进制文件
        '': ['**/*.so', '**/*.pyd', '**/*.dll', '**/*.dylib'],
        # 包含所有 Python 文件（__init__.py 和未编译的模块）
        '': ['**/*.py'],
    },
    exclude_package_data={
        # 排除编译中间文件
        '': ['**/*.pyc', '**/*.pyo', '**/*.pyx', '**/*.c', '**/*.cpp'],
    },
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
    ext_modules=ext_modules,
    zip_safe=False,
)

print("\n==========================================")
print("混合编译配置完成")
print("==========================================")

