from setuptools import setup, find_packages
import os

# 打包配置 - 使用 Pyarmor 加密后的代码
setup(
    name='engine_core',  # 包名
    version='0.0.34',  # 版本号
    author='qiutian',  # 作者
    author_email='your_email@example.com',  # 作者邮箱（可选）
    url="https://rpa.qiutian.cn",  # 项目主页
    description="A core engine for automation and RPA.",  # 简短描述
    long_description_content_type='text/markdown',  # 描述格式
    keywords=['automation', 'android', 'rpa'],  # 关键字
    packages=find_packages(exclude=['tests', 'build', 'dist']),  # 自动发现包
    package_data={
        '': ["**/*.py", "**/*.pyc"],  # 包含加密后的 Python 文件
    },
    include_package_data=False,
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
