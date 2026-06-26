import sys
import os
from setuptools import setup, find_packages
from wheel.bdist_wheel import bdist_wheel as _bdist_wheel

# 自定义 bdist_wheel 命令，标记为平台特定
class bdist_wheel(_bdist_wheel):
    def finalize_options(self):
        _bdist_wheel.finalize_options(self)
        # 由于包含 PyArmor 运行时二进制文件，这是一个平台特定的包
        self.root_is_pure = False
        
    def get_tag(self):
        # 获取平台特定的标签
        python, abi, plat = _bdist_wheel.get_tag(self)
        # 保持 Python 版本为 py3（支持所有 Python 3.x）
        # 但标记为平台特定（因为包含二进制文件）
        return python, abi, plat

# 确保包含所有 PyArmor 运行时文件
def get_package_data():
    package_data = {
        '': [
            # Python 文件（包括加密后的）
            '*.py', '*.pyc', '*.pyo',
        ],
        'desktop_client': [
            # PyArmor 运行时 - 顶层
            'pyarmor_runtime_*/*',
            'pyarmor_runtime_*/**/*',
            # 所有动态库
            '*.so', '*.pyd', '*.dll', '*.dylib',
        ],
    }
    
    # 为每个子模块添加 PyArmor 运行时
    submodules = ['api', 'client_context', 'clients', 'communications', 'drivers', 
                  'enums', 'error', 'execute', 'ext_modules', 'listeners', 
                  'logger', 'models', 'utils']
    
    for module in submodules:
        package_key = f'auto_engine_client.{module}'
        package_data[package_key] = [
            'pyarmor_runtime_*/*',
            'pyarmor_runtime_*/**/*',
            '*.so', '*.pyd', '*.dll', '*.dylib',
        ]
    
    # UIAutomation 特殊处理
    package_data['auto_engine_client.drivers.automation_impl.uiautomation'] = [
        'bin/*',
        'bin/**/*',
    ]
    
    return package_data

setup(
    name='AutoEngineRobot',
    version='0.0.34',
    author='autoengine',
    homepage="https://www.autoengineagent.com",
    author_email='autoengine-server@autoengineagent.com',
    description='RPA Framework - PyArmor Encrypted',
    long_description='RPA Framework with PyArmor encryption',
    long_description_content_type='text/markdown',
    license='Apache License 2.0',
    url='https://www.autoengineagents.com',
    keywords=['automation', 'desktop', 'rpa'],
    packages=find_packages(exclude=['tests', 'build', 'dist', 'desktop_client_original', 'desktop_client_encrypted', 'desktop_client_backup', 'auto_engine_uiautomation', 'auto_engine_uiautomation.*']),
    package_data={
        '': [
            # Python 文件（包括加密后的）
            '**/*.py', '**/*.pyc', '**/*.pyo',
            # PyArmor 运行时文件
            '**/pyarmor_runtime_*/*',
            '**/pyarmor_runtime_*/**/*',
            # DLL 和动态库
            '**/*.so', '**/*.pyd', '**/*.dll', '**/*.dylib',
            # 资源文件
            'resources/*.qrc',
            'resources/*.html',
            'resources/*.css',
            'resources/*.js',
            'resources/*.*',
            'resources/chat/*.html',
            'resources/chat/*.css',
            'resources/chat/*.js',
            'resources/templates/*.html',
            'resources/templates/*.css',
            'resources/templates/*.js',
            'resources/welcome/*.html',
            'resources/welcome/*.css'
            'resources/welcome/*.js',
            # UIAutomation bin 目录
            'drivers/automation_impl/uiautomation/bin/*',
            'drivers/automation_impl/uiautomation/bin/**/*',
        ],
    },
    include_package_data=True,
    python_requires='>=3.6',
    classifiers=[
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    install_requires=[
        'requests>=2.32.0',  # HTTP 请求库，robot_launcher.py 使用
        'psutil>=5.9.0',     # 系统资源监控，robot_launcher.py 使用（跨平台内存监控）
        # WebSocket-only：已移除相关依赖
        'oss2'
    ],
    zip_safe=False,
)
