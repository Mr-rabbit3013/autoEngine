#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
EngineCore 纯 Python 打包 - 不加密、不使用 C++/Cython 编译
"""
from setuptools import setup, find_packages

setup(
    name='engine_core',
    version='0.0.34',
    author='qiutian',
    author_email='your_email@example.com',
    url="https://rpa.qiutian.cn",
    description="A core engine for automation and RPA (Plain Python, No Cython).",
    long_description_content_type='text/markdown',
    keywords=['automation', 'android', 'rpa'],
    packages=find_packages(exclude=['tests']),
    include_package_data=True,
    python_requires='>=3.6',
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    install_requires=[],
    zip_safe=False,
)
