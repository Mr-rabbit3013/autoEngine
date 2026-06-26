from setuptools import setup, find_packages
from Cython.Build import cythonize
import os

# 打包配置
setup(
    name='engine_core',  # 包名
    version='0.0.34',  # 版本号
    author='qiutian',  # 作者
    author_email='your_email@example.com',  # 作者邮箱（可选）
    url="https://rpa.qiutian.cn",  # 项目主页
    description="A core engine for automation and RPA.",  # 简短描述
    long_description_content_type='text/markdown',  # 描述格式
    keywords=['automation', 'android', 'rpa'],  # 关键字
    packages=find_packages(exclude=['tests',]),  # 自动发现包，排除测试目录
    include_package_data=False,  # 包含 package_data 中定义的文件
    python_requires='>=3.6',  # Python 版本要求
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'License :: OSI Approved :: MIT License',  # 许可证（可选）
        'Operating System :: OS Independent',  # 跨平台支持
    ],
    install_requires=[],  # 依赖项（如果有）
    # script_args=["build_ext", "--build-lib", "dist"],
    zip_safe=False,  # 不支持压缩安装
)
