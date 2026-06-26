#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Plain Python setup - 无加密打包，包名 auto_engine_desktop，版本 1.0.0
"""
from setuptools import setup, find_packages

setup(
    name='auto_engine_desktop',
    version='1.0.0',
    author='auto-engine',
    homepage="https://www.example.com",
    author_email='support@example.com',
    description='RPA Framework - Desktop Client SDK (Plain Python, No Encryption)',
    long_description='RPA Framework without encryption for Docker/VM environments',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://www.example.com',
    keywords=['automation', 'desktop', 'rpa'],

    # 包配置
    packages=find_packages(exclude=[
        'tests', 'build', 'dist',
        'desktop_client_original', 'desktop_client_encrypted', 'desktop_client_backup',
        'auto_engine_uiautomation', 'auto_engine_uiautomation.*'
    ]),

    # 包含所有文件
    package_data={
        '': [
            '**/*.py', '**/*.pyc', '**/*.pyo',
            '**/*.so', '**/*.pyd', '**/*.dll', '**/*.dylib',
            'resources/*',
            'resources/**/*',
            'drivers/automation_impl/uiautomation/bin/*',
        ],
    },
    include_package_data=True,

    # 必要依赖（不含 bee-uiautomation）
    install_requires=[
        'requests>=2.32.0',
        'psutil>=5.9.0',
        'oss2',
    ],
    # 非必要依赖：需要 Windows UI 自动化时安装 pip install auto_engine_desktop[uiautomation]
    extras_require={
        'uiautomation': ['bee-uiautomation>=1.0.0'],
    },

    # Python 版本
    python_requires='>=3.7',

    # 分类
    classifiers=[
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],

    zip_safe=False,
)

