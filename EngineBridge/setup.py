# -*- coding:utf-8 -*-
# Time:2024/1/23 14:59
# Author:秋田
# FileName:setup.py.py
# SoftWare:PyCharm
from distutils.core import setup

from Cython.Build import cythonize
from setuptools import find_packages

setup(
    name='engineBridge',
    version='0.0.34',
    author='autobee',
    homepage="https://www.autobeeagent.com",
    author_email='autobee-server@autobeeagent.com',
    description='RPA Framework',
    long_description='RPA Framework',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://www.autobeeagents.com',
    keywords=['automation', 'android', 'rpa'],
    packages=find_packages(exclude=['']),
    package_data={
        'bk_cloud_rpa_java.cloud_rpa_impl': ["*.so"],
        'zakuimpl.windows_uiautomation.uiautomation.bin': [],
        '': ["*.so"],
    },
    include_package_data=True,
    python_requires='>=3',
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
    ],
    install_requires=[]
)
