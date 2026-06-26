# -*- coding:utf-8 -*-
# Time:7/2/25 PM3:29
# Author:秋田
# FileName:execute_local_script_mode.py
# SoftWare:PyCharm
import importlib
import json
import os
import sys
import tempfile

from auto_engine_client.client_context import SyncAutoContext
from auto_engine_client.execute.insatall_runtime import install_libraries
from auto_engine_client.runtime import ensure_packages_no_change
from auto_engine_client.utils import generate_plugin_code_hash


class ExecutePluginConfig(object):
    cloud_engine_core = None


execute_plugin_config = ExecutePluginConfig()


def init_execute_plugin_config(engine_core=None):
    execute_plugin_config.cloud_engine_core = engine_core
    sys.path.append(os.path.join(tempfile.gettempdir(), 'AutoAi'))


def __handler_native_plugin(plugin_name, context=None):
    # TEST CODE
    # logger.info('will_run_method')
    # module = importlib.import_module('auto_engine_client.api.automator')
    # module.open_url("https://www.taobao.com")
    try:
        module_obj = importlib.import_module(f"{plugin_name}")
        if module_obj is None:
            return {'code': 1, 'message': "un load module ", 'data': {}}

        method = getattr(module_obj, "main")
        sync_auto_context = SyncAutoContext(execute_plugin_config.cloud_engine_core)
        for context_key in context.keys():
            sync_auto_context.setattr(context_key, context.get(context_key, None))
        if method:
            result = method(sync_auto_context)
            if isinstance(result, dict):
                return result
            else:
                return {'code': 0, 'message': 'done', 'data': result}
        else:
            return {'code': 1, 'message': 'no such method', 'data': {}}
    except ImportError as e:
        return {'code': 1, 'message': str(e), 'data': {}}
    except BaseException as e:
        return {'code': 1, 'message': str(e), 'data': {}}


def invoke_native_plugin_execute(plugin_name, context):
    if context is None:
        context = {}
    return __handler_native_plugin(plugin_name, context)


def save_plugin_execute_to_location(plugin_code, plugin_env=None):
    """
    保存插件代码到临时文件

    Args:
        plugin_code (str): 插件代码
        plugin_env (list, optional): 依赖库列表

    Returns:
        str: 插件ID（基于哈希）
    """
    try:
        # 检查并安装依赖
        if plugin_env:
            pass
            # check_and_install_dependencies(plugin_env)
        # 生成插件哈希ID
        plugin_id = generate_plugin_code_hash(plugin_code)
        # 创建AutoAi文件夹
        temp_dir = os.path.join(tempfile.gettempdir(), 'AutoAi')
        os.makedirs(temp_dir, exist_ok=True)
        # 生成插件文件路径
        plugin_filename = f"{plugin_id}.py"
        plugin_path = os.path.join(temp_dir, plugin_filename)
        # 写入插件代码
        with open(plugin_path, 'w', encoding='utf-8') as f:
            f.write(plugin_code)
        print(f"插件已保存: {plugin_path}")
        return plugin_id

    except Exception as e:
        print(f"保存插件失败: {e}")
        return None


def is_has_plugin_code(plugin_id: str):
    """

    是否插件code存在本地
    :param plugin_id:
    :return:
    """
    # 创建AutoAi文件夹
    temp_dir = os.path.join(tempfile.gettempdir(), 'AutoAi')
    os.makedirs(temp_dir, exist_ok=True)
    # 生成插件文件路径
    plugin_filename = f"{plugin_id}.py"
    plugin_path = os.path.join(temp_dir, plugin_filename)
    # 1. 检查文件是否存在
    if not os.path.exists(plugin_path):
        return False
    # 2. 读取文件内容并计算哈希
    try:
        with open(plugin_path, 'r', encoding='utf-8') as f:
            plugin_code = f.read()
    except (IOError, UnicodeDecodeError) as e:
        return False
    # 3. 生成哈希并验证
    calculated_hash = generate_plugin_code_hash(plugin_code)
    # 4. 返回结果
    return plugin_id == calculated_hash


def sync_remote_plugin_to_desktop_robot(python_code: str, runtime_environment: str) -> bool:
    """
    同步插件到本地
    :param python_code: 要同步的Python代码字符串
    :param runtime_environment: 运行时环境（本函数中未使用，保留参数）
    :return: 成功返回True，失败返回False
    """
    temp_dir = os.path.join(tempfile.gettempdir(), 'AutoAi')
    try:
        # 确保目标目录存在
        os.makedirs(temp_dir, exist_ok=True)

        # 生成唯一插件ID和文件路径
        plugin_id = generate_plugin_code_hash(python_code)
        plugin_path = os.path.join(temp_dir, f"{plugin_id}.py")

        # 使用临时文件进行原子写入操作
        with tempfile.NamedTemporaryFile(
                mode='wb',
                dir=temp_dir,
                delete=False,
                suffix='.tmp',
                prefix=f"{plugin_id}_"
        ) as tmp_file:
            # 将代码写入临时文件
            tmp_file.write(python_code.encode('utf-8'))
            tmp_file.flush()  # 确保数据刷入磁盘
            os.fsync(tmp_file.fileno())  # 强制同步元数据

        # 原子替换操作（跨平台安全）
        os.replace(tmp_file.name, plugin_path)

    except Exception as e:
        # 错误处理：清理残留文件并返回失败
        if 'tmp_file' in locals():
            try:
                os.unlink(tmp_file.name)
            except Exception:
                pass
        return False
    try:
        install_libraries(runtime_environment)
    except Exception as e:
        return False
    return True


def ensure_packages_change(runtime_envs: list):
    try:
        if isinstance(runtime_envs, str):
            runtime_envs = json.loads(runtime_envs)
        ensure_packages_no_change(runtime_envs)
    except BaseException as e:
        print(e)


def switch_engine(engine_type: str):
    """
    切换当前使用的引擎
    
    :param engine_type: 引擎类型，'webdriver' / 'automator' / 'automation' / 'appium' / 'phone'
    :return: 返回字典格式 {'code': 0, 'message': 'done', 'data': True/False}
    """
    try:
        from auto_engine_client.clients.engine_manager import EngineManager, EngineType
        from auto_engine_client.cloud_engine_context import logger
        
        # 统一引擎类型名称
        normalized_engine_type = engine_type.lower()
        if normalized_engine_type == 'automation':
            normalized_engine_type = 'automator'
        elif normalized_engine_type == 'phone':
            normalized_engine_type = 'appium'
        
        # 获取引擎管理器并切换引擎
        manager = EngineManager.get_instance()
        
        if normalized_engine_type == 'webdriver':
            success = manager.set_engine(EngineType.WEBDRIVER)
        elif normalized_engine_type == 'automator':
            success = manager.set_engine(EngineType.AUTOMATOR)
        elif normalized_engine_type == 'appium':
            success = manager.set_engine(EngineType.APPIUM)
        else:
            logger.error(f'不支持的引擎类型: {engine_type}')
            return {'code': 1, 'message': f'不支持的引擎类型: {engine_type}', 'data': False}
        
        if success:
            logger.info(f'引擎切换成功: {normalized_engine_type}')
            return {'code': 0, 'message': 'done', 'data': True}
        else:
            logger.error(f'切换引擎失败: {normalized_engine_type}')
            return {'code': 1, 'message': f'切换引擎失败: {normalized_engine_type}', 'data': False}
    except Exception as e:
        from auto_engine_client.cloud_engine_context import logger
        logger.error(f'切换引擎异常: {e}')
        return {'code': 1, 'message': str(e), 'data': False}


if __name__ == '__main__':
    from experience_desktop_app.configs import AutoAiPaths

    sys.path.append(AutoAiPaths.get_capabilities_dir())
    current_plugin_name = 'PcFUdIgy'
    current_envs = 'desktop'
    current_context_vars = {"input_image_path": "20240913195829.jpg", 'output_image_path': 'output.png'}
    temp_dir = os.path.join(tempfile.gettempdir(), 'AutoAi')
    print(temp_dir)
    # invoke_native_plugin_execute(current_plugin_name, current_context_vars)
    # 示例插件代码
    sample_plugin = """
    def hello_world():
        print("Hello, AutoAi Plugin!")
        return "Plugin executed successfully!"
    """

    # 示例依赖库
    dependencies = ['numpy', 'opencv-python']

    # 保存并获取插件ID
    plugin_id = save_plugin_execute_to_location(sample_plugin, dependencies)
    print(f"生成的插件ID: {plugin_id}")
