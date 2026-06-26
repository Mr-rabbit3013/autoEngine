#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
robot_start 启动器包 setup
独立的机器人启动器
"""
from setuptools import setup

setup(
    name='bee-robot-starter',
    version='1.0.0',
    description='Robot Starter for AutoEngine Robot',
    long_description='Command-line starter for AutoEngine Robot System',
    long_description_content_type='text/markdown',
    author='AutoEngine Team',
    author_email='support@example.com',
    url='https://www.example.com',
    
    # 包配置 - robot_start 作为一个独立的包
    packages=['robot_start'],
    
    # 包含 __main__.py
    package_data={
        'robot_start': ['__main__.py'],
    },
    
    # 依赖
    install_requires=[
    ],
    
    # Python 版本要求
    python_requires='>=3.7',
    
    # 分类信息
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: Apache Software License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    
    # 入口点 - 创建命令行工具
    entry_points={
        'console_scripts': [
            'bee-robot=robot_start.__main__:main',
        ],
    },
    
    # 关键词
    keywords='robot starter automation rpa',
    
    # License
    license='Apache License 2.0',
    
    # Zip safe
    zip_safe=False,
)

