#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: autobee
# @Date: 2025/10/13
# @Last Modified by:  autobee
# @Last Modified time: 2025/10/13
# @File: setup2.py - 加密打包脚本
from setuptools import setup, find_packages
import os
import shutil
import subprocess
import sys

# -------------------------- 配置区 --------------------------
SOURCE_DIR = "engine_api"         # 需要加密的源目录
TEMP_ENCRYPT_DIR = "encrypted"    # 临时目录
OUTPUT_DIR = "encryptDist"        # 加密输出目录
# -----------------------------------------------------------


def get_pyarmor_cmd():
    """获取pyarmor命令"""
    # 尝试多种方式查找pyarmor
    possible_cmds = [
        "pyarmor",  # 在PATH中
        os.path.expanduser("~/Library/Python/3.9/bin/pyarmor"),  # macOS用户安装路径
        os.path.expanduser("~/.local/bin/pyarmor"),  # Linux用户安装路径
    ]
    
    for cmd in possible_cmds:
        try:
            result = subprocess.run(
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
        # 提取版本号（如 "8.5.10" 或 "7.7.4"）
        import re
        match = re.search(r'(\d+)\.', version_str)
        if match:
            major_version = int(match.group(1))
            return major_version, version_str
        return None, version_str
    except:
        return None, None


def check_env():
    """检查环境：pyarmor是否安装、目录权限是否正常"""
    print("=== 开始环境检查 ===")
    # 1. 检查pyarmor是否安装
    pyarmor_cmd = get_pyarmor_cmd()
    if pyarmor_cmd is None:
        raise RuntimeError(
            f"❌ 未找到pyarmor命令！\n"
            f"请执行命令安装：{sys.executable} -m pip install pyarmor"
        )
    
    major_version, version_str = get_pyarmor_version(pyarmor_cmd)
    if major_version is None:
        raise RuntimeError("无法获取pyarmor版本信息")
    print(f"✅ pyarmor已安装（版本：{version_str}，命令：{pyarmor_cmd}）")
    
    # 2. 检查目录权限
    for dir_path in [TEMP_ENCRYPT_DIR]:
        if os.path.exists(dir_path):
            if not os.access(dir_path, os.W_OK):
                raise PermissionError(f"❌ 目录无写入权限：{dir_path}")
        else:
            # 尝试创建目录测试权限
            try:
                os.makedirs(dir_path, exist_ok=True)
                print(f"✅ 目录创建成功：{dir_path}")
            except OSError as e:
                raise PermissionError(f"❌ 目录创建失败（权限不足）：{dir_path}，错误：{e}")
    print("=== 环境检查通过 ===")
    return pyarmor_cmd, major_version


def copy_files_to_temp():
    """复制整个源目录到临时目录"""
    print("\n=== 开始复制整个项目 ===")
    # 清除旧临时目录
    if os.path.exists(TEMP_ENCRYPT_DIR):
        shutil.rmtree(TEMP_ENCRYPT_DIR)
        print(f"已清除旧临时目录：{TEMP_ENCRYPT_DIR}")

    # 检查源目录是否存在
    if not os.path.exists(SOURCE_DIR):
        raise FileNotFoundError(f"❌ 源目录不存在：{SOURCE_DIR}")

    # 复制整个目录到临时目录
    dst = os.path.join(TEMP_ENCRYPT_DIR, SOURCE_DIR)
    shutil.copytree(SOURCE_DIR, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
    print(f"✅ 已复制整个目录：{SOURCE_DIR} -> {dst}")

    # 检查临时目录是否有内容
    temp_dir = os.path.join(TEMP_ENCRYPT_DIR, SOURCE_DIR)
    if not os.path.isdir(temp_dir):
        raise FileNotFoundError(f"❌ 临时目录中无目录：{temp_dir}")
    print("=== 项目复制完成 ===")


def run_pyarmor_encrypt(pyarmor_cmd, major_version):
    """执行pyarmor加密，打印详细错误日志"""
    print(f"\n=== 开始加密（输出目录：{OUTPUT_DIR}）===")
    
    # 先清理输出目录
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
        print(f"已清除旧输出目录：{OUTPUT_DIR}")
    
    # 根据版本使用不同的命令
    if major_version >= 8:
        # PyArmor 8.x/9.x 使用 gen 命令
        encrypt_cmd = [
            pyarmor_cmd,
            "gen",
            "-O", OUTPUT_DIR,
            "-r",
            os.path.join(TEMP_ENCRYPT_DIR, SOURCE_DIR)
        ]
    else:
        # PyArmor 7.x 使用 obfuscate 命令
        encrypt_cmd = [
            pyarmor_cmd,
            "obfuscate",
            "--output", OUTPUT_DIR,
            "--recursive",
            os.path.join(TEMP_ENCRYPT_DIR, SOURCE_DIR)
        ]
    
    print(f"执行命令：{' '.join(encrypt_cmd)}")

    try:
        result = subprocess.run(
            encrypt_cmd,
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8"  # 处理中文输出
        )
        print(f"✅ 加密成功！\npyarmor输出：{result.stdout}")
    except subprocess.CalledProcessError as e:
        # 关键：打印详细错误日志
        error_msg = (
            f"❌ pyarmor加密失败（返回码：{e.returncode}）\n"
            f"命令：{' '.join(encrypt_cmd)}\n"
            f"pyarmor错误输出：\n{e.stderr}\n"
            f"pyarmor标准输出：\n{e.stdout}"
        )
        raise RuntimeError(error_msg)
    except Exception as e:
        raise RuntimeError(f"❌ 加密过程异常：{str(e)}")


def clean_temp_dir():
    """清理临时目录"""
    if os.path.exists(TEMP_ENCRYPT_DIR):
        shutil.rmtree(TEMP_ENCRYPT_DIR)
        print(f"\n✅ 已清理临时目录：{TEMP_ENCRYPT_DIR}")


def encrypt_with_pyarmor():
    """完整加密流程：环境检查 -> 复制文件 -> 加密 -> 清理"""
    try:
        pyarmor_cmd, major_version = check_env()
        copy_files_to_temp()
        run_pyarmor_encrypt(pyarmor_cmd, major_version)
    finally:
        # 无论成功/失败，都清理临时目录
        clean_temp_dir()


# -------------------------- 打包逻辑 --------------------------
if __name__ == "__main__":
    # 先执行加密
    try:
        encrypt_with_pyarmor()
    except Exception as e:
        print(f"\n❌ 加密流程终止：{str(e)}")
        sys.exit(1)

    # 加密成功后，执行打包
    print("\n=== 开始打包 ===")
    setup(
        name='engine_api',
        version='0.0.34',
        author='autobee',
        author_email='autobee-server@autobeeagent.com',
        description='RPA Framework',
        long_description='RPA Framework',
        long_description_content_type='text/markdown',
        license='Apache License 2.0',
        url='https://www.autobeeagents.com',
        project_urls={
            "Homepage": "https://www.autobeeagent.com",
        },
        keywords=['automation', 'android', 'rpa'],
        # 从加密后的dist目录读取包
        packages=find_packages(where=OUTPUT_DIR),
        package_dir={'': OUTPUT_DIR},
        package_data={
            '': ['*.so', '*.pyd', '*.dll', '*.dylib'],  # 包含加密后的二进制文件
            'engine_api': ['**/*'],
        },
        include_package_data=True,
        python_requires='>=3.6',
        classifiers=[
            'Programming Language :: Python :: 3.6',
            'Programming Language :: Python :: 3.7',
            'Programming Language :: Python :: 3.8',
            'Programming Language :: Python :: 3.9',
            'License :: OSI Approved :: Apache Software License',
            'Operating System :: OS Independent',
        ],
        install_requires=[],
        zip_safe=False,
    )
    print(f"✅ 打包完成！whl包文件在 dist 目录下")

