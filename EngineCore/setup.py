from setuptools import setup, find_packages
from Cython.Build import cythonize
import os

# 定义需要编译为 .so 的 .py 文件
cython_modules = [
    'engine_core/engine_impl/beans/engine_function_type.py',
    'engine_core/engine_impl/beans/response_type.py',
    'engine_core/engine_impl/beans/action_done_proto_model.py',

    'engine_core/engine_impl/generated/py_java_ttypes.py',
    'engine_core/engine_impl/generated/py_remote_java.py',
    'engine_core/engine_impl/generated/java_remote_python.py',
    'engine_core/engine_impl/generated/engine_processor.py',

    'engine_core/engine_impl/drivers/driver_observatble/user_controller_driver_listener.py',
    'engine_core/engine_impl/drivers/driver_observatble/system_controller_driver_listener.py',
    'engine_core/engine_impl/drivers/driver_observatble/robot_controller_driver_listener.py',
    'engine_core/engine_impl/drivers/driver_observatble/__init__.py',

    'engine_core/engine_impl/drivers/__init__.py',
    'engine_core/engine_impl/drivers/websocket_driver.py',

    'engine_core/engine_impl/bridge_client_core.py',
    'engine_core/engine_impl/cloud_rpa_route_impl.py',
    'engine_core/engine_impl/engine_context_impl.py',
    'engine_core/engine_impl/engine_client_adapter.py',
    'engine_core/engine_impl/engine_func_remote_call.py',
    'engine_core/engine_impl/engine_sdk_ext_impl.py',
    'engine_core/engine_impl/engine_remote_impl.py',
    'engine_core/engine_impl/client_devices_manager_impl.py',
    'engine_core/engine_impl/app.py',

]
# 使用 Cython 编译扩展模块
ext_modules = cythonize(
    cython_modules,
    compiler_directives={'language_level': 3},  # Python 3 模式
    build_dir='build/linux',
)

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
    packages=find_packages(exclude=['tests',
                                    'engine_core.engine_impl',
                                    'engine_core.engine_impl.beans',
                                    'engine_core.engine_impl.drivers',
                                    'engine_core.engine_impl.drivers.driver_observatble',
                                    'engine_core.engine_impl.generated']),  # 自动发现包，排除测试目录
    package_data={
        '': ["**/*.so"],  # 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.beans': ["**/*.so"],  # 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.generated': ["**/*.so"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.drivers': ["**/*.so"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.drivers.driver_observatble': ["**/*.so"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl': ["**/*.so"],  # 包含 engine_impl 下的所有 .so 文件
    },
    exclude_package_data={
        'engine_core.engine_impl.beans': ["**/*.py"],  # 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.generated': ["**/*.py"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.drivers': ["**/*.py"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl.drivers.driver_observatble': ["**/*.py"],  # 包含 engin# 包含 engine_impl 下的所有 .so 文件
        'engine_core.engine_impl': ["**/*.py"],  # 包含 engine_impl 下的所有 .so 文件
    },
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
    ext_modules=ext_modules,  # Cython 编译的扩展模块
    # script_args=["build_ext", "--build-lib", "dist"],
    zip_safe=False,  # 不支持压缩安装
)
