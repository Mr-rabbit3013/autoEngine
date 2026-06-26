#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
auto_engine_uiautomation 独立包 setup
打包 DesktopClientSdk/auto_engine_uiautomation 目录为独立 Python 包，内含 Windows UI Automation 及 Automator 等驱动。
"""
from setuptools import setup, find_packages
import os

# 读取 README
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README_UIAUTOMATION.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return 'Windows UI Automation and Automator driver package'

# 仅打包 auto_engine_uiautomation 及其子包（含 auto_engine_uiautomation.uiautomation 等）
PACKAGE_ROOT = os.path.dirname(os.path.abspath(__file__))
packages = find_packages(where=PACKAGE_ROOT, include=['auto_engine_uiautomation', 'auto_engine_uiautomation.*'])

setup(
    name='auto-engine-uiautomation',
    version='1.0.0',
    description='Windows UI Automation and Automator driver package',
    long_description=read_readme(),
    long_description_content_type='text/markdown',
    author='AutoEngine Team',
    author_email='support@example.com',
    url='https://github.com/auto-engine/auto-engine',

    # 包配置：打包 auto_engine_uiautomation 目录为根包
    packages=packages,
    package_dir={'': PACKAGE_ROOT},
    package_data={
        'auto_engine_uiautomation.uiautomation': ['bin/*.dll'],
    },
    include_package_data=True,

    # 依赖
    install_requires=[
        'comtypes>=1.1.0',
        'six>=1.10.0',
        'pycaw',
        'pywin32',
    ],

    # Python 版本要求
    python_requires='>=3.7',

    # 分类信息
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Operating System :: Microsoft :: Windows',
        'Topic :: Software Development :: Testing',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],

    keywords='ui automation windows testing uiautomation automator',

    license='MIT',

    zip_safe=False,
)
