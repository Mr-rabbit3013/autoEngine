#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cython 编译配置 - Desktop Client SDK
参考 AutoAi-Core 的打包逻辑进行优化
"""
from setuptools import setup, find_packages
from Cython.Build import cythonize
from wheel.bdist_wheel import bdist_wheel as _bdist_wheel
import os
import zipfile
import shutil

def get_all_py_files(root_dir):
    """
    递归获取所有需要编译的 Python 文件
    参考 AutoAi-Core 的打包逻辑，自动扫描并排除不需要编译的文件
    """
    py_files = []
    exclude_patterns = [
        '__pycache__',
        'uiautomation',  # 排除 uiautomation 目录（独立包）
        'build',
        'dist',
        '.git',
        'bin',
    ]
    
    for root, dirs, files in os.walk(root_dir):
        # 排除特殊目录（修改 dirs 列表会影响后续遍历）
        dirs[:] = [d for d in dirs if d not in exclude_patterns]
        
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
                
                if should_exclude:
                    continue
                
                # 检查是否是空的 __init__.py（在打包阶段，空的 __init__.py 不需要编译）
                if file == '__init__.py':
                    try:
                        if os.path.getsize(file_path) == 0:
                            continue  # 跳过空的 __init__.py
                    except OSError:
                        continue  # 如果无法获取文件大小，跳过
                
                py_files.append(rel_path)
    
    return py_files


class bdist_wheel_filtered(_bdist_wheel):
    """
    自定义 bdist_wheel 命令，在打包时过滤掉所有非空的 .py 文件
    保留空的 __init__.py 文件（用于标识包结构，确保 .so 文件能被正确打包）
    """
    def run(self):
        # 先执行原始的打包命令
        _bdist_wheel.run(self)
        
        # 获取生成的 wheel 文件路径
        # bdist_wheel 会将文件输出到 dist_dir，默认为 'dist'
        dist_dir = getattr(self, 'dist_dir', 'dist')
        if not os.path.isabs(dist_dir):
            dist_dir = os.path.join(os.getcwd(), dist_dir)
        
        # 查找最新生成的 wheel 文件（按修改时间排序）
        import glob
        wheel_files = glob.glob(os.path.join(dist_dir, '*.whl'))
        if not wheel_files:
            print("⚠️  警告：未找到生成的 wheel 文件，跳过 .py 文件过滤")
            return
        
        # 按修改时间排序，处理最新的文件
        wheel_files.sort(key=os.path.getmtime, reverse=True)
        
        # 只处理最新的 wheel 文件（通常是刚生成的）
        wheel_file = wheel_files[0]
        print(f"\n🔍 处理 wheel 文件: {wheel_file}")
        self._remove_py_files_from_wheel(wheel_file)
    
    def _remove_py_files_from_wheel(self, wheel_file):
        """
        从 wheel 文件中移除非空的 .py 文件
        保留空的 __init__.py 文件（用于标识包结构）
        """
        import tempfile
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        try:
            # 解压 wheel 文件
            with zipfile.ZipFile(wheel_file, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            # 查找并删除非空的 .py 文件（保留空的 __init__.py）
            py_files_removed = []
            empty_init_kept = []
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    if file.endswith('.py'):
                        file_path = os.path.join(root, file)
                        rel_path = os.path.relpath(file_path, temp_dir)
                        
                        # 检查文件大小
                        file_size = os.path.getsize(file_path)
                        
                        # 如果是空的 __init__.py，保留它
                        if file == '__init__.py' and file_size == 0:
                            empty_init_kept.append(rel_path)
                            continue
                        
                        # 其他所有 .py 文件都删除（包括非空的 __init__.py 和 __main__.py）
                        py_files_removed.append(rel_path)
                        os.remove(file_path)
                        print(f"  ✓ 已移除: {rel_path} ({file_size} 字节)")
            
            if py_files_removed:
                print(f"\n✅ 从 wheel 包中移除了 {len(py_files_removed)} 个非空的 .py 文件")
            if empty_init_kept:
                print(f"✅ 保留了 {len(empty_init_kept)} 个空的 __init__.py 文件（用于包结构）")
            
            if py_files_removed:
                # 重新打包 wheel 文件
                with zipfile.ZipFile(wheel_file, 'w', zipfile.ZIP_DEFLATED) as zip_ref:
                    for root, dirs, files in os.walk(temp_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, temp_dir)
                            zip_ref.write(file_path, arcname)
                print(f"✅ 已重新打包 wheel 文件（只保留空的 __init__.py，不包含任何源码）")
            else:
                print("✅ wheel 包中未发现需要移除的 .py 文件")
        except Exception as e:
            print(f"❌ 处理 wheel 文件时出错: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # 清理临时目录
            shutil.rmtree(temp_dir, ignore_errors=True)


# 获取所有需要编译的 Python 文件
cython_modules = get_all_py_files('auto_engine_client')

# 显示编译信息（参考 AutoAi-Core 的简洁风格）
if cython_modules:
    print(f"找到 {len(cython_modules)} 个 Python 文件需要编译")
    if len(cython_modules) <= 20:
        for i, module in enumerate(cython_modules, 1):
            print(f"  {i}. {module}")
    else:
        for i, module in enumerate(cython_modules[:10], 1):
            print(f"  {i}. {module}")
        print(f"  ... 以及其他 {len(cython_modules) - 10} 个文件")
else:
    print("⚠️  警告：未找到需要编译的 Python 文件")

# 使用 Cython 编译扩展模块（参考 AutoAi-Core 的配置）
ext_modules = cythonize(
    cython_modules,
    compiler_directives={
        'language_level': 3,  # Python 3 模式
        'always_allow_keywords': True,  # 允许关键字参数
    },
    build_dir='build/cython_temp',  # Cython 中间文件目录
)

setup(
    name='AutoEngineRobot',
    version='0.0.35',
    author='autoengine',
    author_email='autoengine-server@autoengineagent.com',
    description='RPA Framework - Desktop Client SDK (Cython Compiled)',
    long_descriptio='RPA Framework compiled with Cython for performance and security',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://www.autoengineagents.com',
    keywords=['automation', 'desktop', 'rpa', 'cython'],
    
    # 自动发现包，排除测试和临时目录（参考 AutoAi-Core 的配置方式）
    packages=find_packages(exclude=[
        'tests',
        'build',
        'dist',
        'desktop_client_original',
        'desktop_client_original.*',
        'desktop_client_encrypted',
        'desktop_client_encrypted.*',
        'desktop_client_backup',
        'desktop_client_backup.*',
        'auto_engine_uiautomation',
        'auto_engine_uiautomation.*',
    ]),
    
    # 包数据配置（参考 AutoAi-Core 的简洁配置）
    # 包含所有编译后的二进制文件
    package_data={
        '': [
            '**/*.so',      # Linux/Mac 编译产物
            '**/*.pyd',     # Windows 编译产物
            '**/*.dll',     # Windows 动态库
            '**/*.dylib',   # Mac 动态库
        ],
        'auto_engine_client': [
            '**/*.so',
            '**/*.pyd',
        ],
    },
    include_package_data=True,  # 包含 MANIFEST.in 中定义的文件
    python_requires='>=3.7',
    
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: Apache Software License',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Operating System :: POSIX :: Linux',
        'Operating System :: MacOS',
        'Operating System :: Microsoft :: Windows',
    ],
    
    # 依赖项（参考 AutoAi-Core 的配置方式）
    install_requires=[],
    
    # Cython 编译的扩展模块
    ext_modules=ext_modules,
    
    # 使用自定义的 bdist_wheel 命令来过滤 .py 文件
    cmdclass={
        'bdist_wheel': bdist_wheel_filtered,
    },
    
    zip_safe=False,
)
