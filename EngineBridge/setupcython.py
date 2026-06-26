#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cython 编译配置 - 用于将 engine_bridge 目录编译为二进制文件
保护源代码不被客户直接访问
"""
from setuptools import setup, find_packages
from Cython.Build import cythonize
import os
import glob

def get_all_py_files(root_dir):
    """递归获取所有需要编译的 Python 文件"""
    py_files = []
    exclude_patterns = [
        # 排除子目录中的 setup.py
        '/setup.py',
        '__pycache__',
    ]
    
    for root, dirs, files in os.walk(root_dir):
        # 排除 __pycache__ 目录
        dirs[:] = [d for d in dirs if d != '__pycache__']
        
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, '.')
                
                # 检查是否需要排除
                should_exclude = False
                for pattern in exclude_patterns:
                    if pattern in rel_path:
                        should_exclude = True
                        break
                
                if not should_exclude:
                    py_files.append(rel_path)
    
    return py_files

def find_packages_without_init(base_dir):
    """查找所有包，即使没有 __init__.py 文件（基于目录结构）"""
    packages = []
    base_path = os.path.abspath(base_dir)
    
    for root, dirs, files in os.walk(base_dir):
        # 排除不需要的目录
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', 'build', 'dist', 'tests']]
        
        # 检查目录中是否有 .so 文件或其他 Python 相关文件
        has_python_files = any(
            f.endswith(('.so', '.pyd', '.dll', '.dylib', '.py', '.pyc'))
            for f in files
        )
        
        if has_python_files:
            rel_path = os.path.relpath(root, '.')
            if rel_path.startswith(base_dir):
                pkg_name = rel_path.replace(os.sep, '.')
                packages.append(pkg_name)
    
    return sorted(set(packages))

def get_package_data_dict():
    """动态生成 package_data 字典，包含所有 .so 文件"""
    package_data = {
        '': ["**/*.so", "**/*.pyd", "**/*.dll", "**/*.dylib"],  # 通用模式
    }
    
    # 查找所有包并添加 .so 文件模式
    base_dir = 'engine_bridge'
    if os.path.exists(base_dir):
        for root, dirs, files in os.walk(base_dir):
            # 检查是否有 .so 文件
            so_files = [f for f in files if f.endswith(('.so', '.pyd', '.dll', '.dylib'))]
            if so_files:
                # 计算包名
                rel_path = os.path.relpath(root, '.')
                if rel_path.startswith(base_dir):
                    pkg_name = rel_path.replace(os.sep, '.')
                    if pkg_name not in package_data:
                        package_data[pkg_name] = ["**/*.so", "**/*.pyd", "**/*.dll", "**/*.dylib"]
    
    return package_data

# 获取所有需要编译的 Python 文件
cython_modules = get_all_py_files('engine_bridge')

print(f"找到 {len(cython_modules)} 个 Python 文件需要编译:")
for i, module in enumerate(cython_modules[:10], 1):  # 只打印前10个作为示例
    print(f"  {i}. {module}")
if len(cython_modules) > 10:
    print(f"  ... 以及其他 {len(cython_modules) - 10} 个文件")

# 使用 Cython 编译扩展模块
ext_modules = cythonize(
    cython_modules,
    compiler_directives={
        'language_level': 3,  # Python 3 模式
        'always_allow_keywords': True,  # 允许关键字参数
    },
    build_dir='build',
)

# 尝试使用 find_packages，如果失败则使用自定义函数
try:
    found_packages = find_packages(exclude=[
        'tests', 
        'build', 
        'dist',
        'encrypted',
        'encryptDist',
        '*.tests',
        '*.tests.*',
    ])
    # 如果找不到包（可能因为删除了所有 .py 文件），使用自定义函数
    if not found_packages:
        found_packages = find_packages_without_init('engine_bridge')
        print(f"使用自定义包查找函数，找到 {len(found_packages)} 个包")
except:
    found_packages = find_packages_without_init('engine_bridge')
    print(f"使用自定义包查找函数，找到 {len(found_packages)} 个包")

# 打包配置
setup(
    name='enginebridge',  # 包名
    version='0.0.33',  # 版本号
    author='qiutian',  # 作者
    author_email='your_email@example.com',  # 作者邮箱
    url="https://rpa.qiutian.cn",  # 项目主页
    description="Engine Bridge with Cython compiled code for protection.",  # 描述
    long_description="RPA Framework - Engine Bridge",
    long_description_content_type='text/markdown',
    keywords=['automation', 'android', 'rpa', 'bridge'],
    license='Apache License 2.0',
    packages=found_packages,
    package_data=get_package_data_dict(),  # 动态生成 package_data
    exclude_package_data={
        '': ["**/*.py", "**/*.pyc", "**/*.pyx", "**/*.c", "**/*.cpp"],  # 排除原始 Python 文件和中间文件
    },
    include_package_data=True,  # 启用 MANIFEST.in 文件控制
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
    install_requires=[
        # 在这里添加项目的依赖
    ],
    ext_modules=ext_modules,  # Cython 编译的扩展模块
    zip_safe=False,  # 不支持压缩安装
)

