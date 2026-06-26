# -*- coding:utf-8 -*-
# Time:2024/1/23 14:59
# Author:秋田
# FileName:setup.py.py
# SoftWare:PyCharm


from distutils.core import setup
from setuptools import find_packages

setup(
    name='engine_android_bridge',
    version='0.0.1',
    author='sephyioth',
    homepage="https://rpa.sephyioth.cn",
    author_email='xxxx@sephyioth.cn',
    description='RPA Framework',
    long_description='RPA Framework',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://rpa.sephyioth.cn',
    keywords=['automation', 'android', 'rpa'],
    packages=find_packages(exclude=['']),
    package_data={
        'engine_impl': ["*.so"],
        'zakuimpl.windows_uiautomation.uiautomation.bin': [],
        '': ["*.dll"],
    },
    include_package_data=True,
    python_requires='>=3',
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
    ],
    install_requires=[],
)
