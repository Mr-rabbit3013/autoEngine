# -*- coding:utf-8 -*-
# Time:2/6/25 PM3:18
# Author:秋田
# FileName:execute_script_mode.py
# SoftWare:PyCharm
import importlib
import tempfile
from dataclasses import dataclass
from pathlib import Path

from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.ext_modules.automator_ext_module import find_auto_dict_by_child_has_key, find_auto_dict_by_key, \
    find_dict_by_key, find_dict_by_child_has_key
from auto_engine_client.models.run_script_model import RunScriptModel
from auto_engine_client.utils.run_script import NormalResponse, Logger
from auto_engine_client.utils.class_utils import get_module_and_classname
from auto_engine_client.runtime.limited_size_dict import LimitedSizeDict
from auto_engine_client.utils.text_utills import TextUtils
from auto_engine_client.utils.zip_utils import to_zip, base64_zip_file


@dataclass
class Rect:
    x: int
    y: int
    width: int
    height: int

    # def __repr__(self):
    #     return {"x":self.x, "y":self.y, "width":self.width, "height":self.height}


@dataclass
class OcrSelectorModel:
    text: str
    rect: Rect

    def __repr__(self):
        return f"OcrSelectorModel(text='{self.text}', rect={self.rect})"


ERROR_METHOD_HAS_DOING = 1
ERROR_METHOD_DONE_ERROR = -2
# 定义常量
KEY_RUN_SCRIPT_FUNCTION = "runScript"
KEY_RUN_CALL_FUNCTION = "callMethod"
KEY_RUN_NATIVE_FUNCTION = "invokeNativeMethod"
KEY_RUN_ON_UI_NATIVE_FUNCTION = "invokeUINativeMethod"

KEY_RUN_AUTO_SCRIPT_FUNCTION = "runAutoScript"
KEY_RUN_AUTO_CALL_FUNCTION = "callAutoMethod"

# Appium（移动端）协议：与 web/automation 三端区分的 action key
KEY_RUN_APPIUM_SCRIPT_FUNCTION = "runAppiumScript"
KEY_RUN_APPIUM_CALL_FUNCTION = "callAppiumMethod"

KEY_RUN_WIN_SCRIPT_FUNCTION = 'runWinScript'


def get_single_remote_obj(module_name, class_name, method_name):
    logger.info(f'get_single_remote_obj class{class_name}, args{method_name}')
    try:
        module = importlib.import_module(module_name)
        if not TextUtils.isEmpty(class_name):
            module = getattr(module, class_name)
        method = getattr(module, method_name)
        if method:
            result = method()
            return result
        else:
            return 'no such method'
    except ImportError:
        raise BaseException('not support class')
    except BaseException as e:
        raise e


def create_new_remote_obj(module_name, class_name, args):
    logger.info(f'create_new_remote_obj class{class_name}, args{args}')
    try:
        module = importlib.import_module(module_name)
        cls_module = getattr(module, class_name)
        method = getattr(cls_module, '__init__')
        if method:
            result = cls_module()
            return result
        else:
            return 'no such method'
    except ImportError:
        raise BaseException('not support class')
    except BaseException as e:
        raise e


def dump_page(path):
    from auto_engine_client.api.web.automator import dump
    result_path = dump(path)

    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip([result_path], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件

    return base64_string


def dump_auto_page(path):
    from auto_engine_client.api.app.automator import dump
    result_path = dump(path)

    # 使用系统临时目录创建临时ZIP文件
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        zip_path = Path(temp_file.name)  # 获取临时文件路径

    # 创建ZIP文件
    to_zip([result_path], zip_path)

    # 读取ZIP文件并转换为Base64
    base64_string = base64_zip_file(zip_path)
    print(f"DUMPS zip path: {zip_path}")
    print(f"DUMPS zip base64: {base64_string}")

    # 清理临时文件
    zip_path.unlink()  # 删除临时ZIP文件

    return base64_string


def find_node_by_key_impl(text):
    return find_dict_by_key(text)


def find_node_by_child_has_key_impl(text):
    return find_dict_by_child_has_key(text)


def find_auto_node_by_key_impl(text):
    return find_auto_dict_by_key(text)


def find_auto_node_by_child_has_key_impl(text):
    return find_auto_dict_by_child_has_key(text)


exchange_method_map = {
    'dump': 'dump_page',
    'find_node_by_key': "find_node_by_key_impl",
    "find_node_by_child_has_key": "find_node_by_child_has_key_impl"
}

exchange_auto_method_map = {
    'dump': 'dump_auto_page',
    'find_node_by_key': "find_auto_node_by_key_impl",
    "find_node_by_child_has_key": "find_auto_node_by_child_has_key_impl"
}

exchange_win_method_map = {
}


class ExecuteScript(object):

    def __init__(self):
        # 记录缓存
        self.limited_size_dict = LimitedSizeDict(maxlen=1000)

    def handler_model(self, model: RunScriptModel, object_dict: dict = None):
        if model is None:
            return NormalResponse()
        try:
            if model.actionId.strip() in self.limited_size_dict.keys():
                logger.info(f"handler_model message will break : {model.actionId}")
                return NormalResponse(ERROR_METHOD_HAS_DOING, "在执行中", None)
            else:
                logger.info(f"handler_model message will put in key : {model.actionId} :")

            result = self.limited_size_dict.update({model.actionId: model})
            logger.info(
                f"handler_model message will put in key : {model.actionId} : {result} map size {len(self.limited_size_dict)}")
            if model.action == KEY_RUN_SCRIPT_FUNCTION:
                return self.__handler_automator_script(model, object_dict)
            elif model.action == KEY_RUN_AUTO_SCRIPT_FUNCTION:
                return self.__handler_auto_automator_script(model, object_dict)
            elif model.action == KEY_RUN_APPIUM_SCRIPT_FUNCTION:
                return self.__handler_appium_automator_script(model, object_dict)
            elif model.action == KEY_RUN_WIN_SCRIPT_FUNCTION:
                return self.__handler_win_script(model, object_dict)
            elif model.action == KEY_RUN_NATIVE_FUNCTION:
                return self.__handler_native_function(model, object_dict)
            elif model.action == KEY_RUN_CALL_FUNCTION:
                return self.__handler_selector_method(model, object_dict)
            elif model.action == KEY_RUN_AUTO_CALL_FUNCTION:
                return self.__handler_auto_selector_method(model, object_dict)
            elif model.action == KEY_RUN_APPIUM_CALL_FUNCTION:
                # Appium 的 selector 调用仍复用 auto selector 的解析/反射逻辑
                return self.__handler_auto_selector_method(model, object_dict)
            elif model.action == KEY_RUN_ON_UI_NATIVE_FUNCTION:
                return NormalResponse()
            return NormalResponse()
        except Exception as e:
            response = NormalResponse()
            response.code = ERROR_METHOD_DONE_ERROR
            response.message = str(e)
            return response

    def __handler_automator_script(self, model, object_dict):
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module = importlib.import_module('auto_engine_client.api.web.automator')
            if model.data.method in exchange_method_map.keys():
                module = importlib.import_module('auto_engine_client.execute.execute_script_mode')
                method = getattr(module, exchange_method_map.get(model.data.method))
            else:
                method = getattr(module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e

    def __handler_appium_automator_script(self, model, object_dict):
        """
        Appium 版脚本执行：
        - 直接调用 `auto_engine_client.api.appium.automator` 下的方法
        - 不像 web 端那样做 dump/find 的 exchange_method_map 映射（Appium 端 dump/snapshot/dump_tree 由其自身 API 完成）
        """
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module = importlib.import_module("auto_engine_client.api.appium.automator")
            method = getattr(module, model.data.method, None)
            if method:
                return method(*args)
            return "no such method"
        except ImportError:
            raise BaseException("not support class")
        except BaseException as e:
            raise e

    @staticmethod
    def __handler_native_function(model, object_dict):
        # TEST CODE
        # logger.info('will_run_method')
        # module = importlib.import_module('auto_engine_client.api.automator')
        # module.open_url("https://www.taobao.com")
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            if TextUtils.isEmpty(model.data.packageName):
                cls_module = importlib.import_module(f"{model.data.className}")
            else:
                module_obj = importlib.import_module(f"{model.data.packageName}")
                if TextUtils.isEmpty(model.data.className):
                    cls_module = module_obj
                else:
                    cls_module = getattr(module_obj, model.data.className)
            if TextUtils.isEmpty(model.data.obj) is False:
                if model.data.obj in object_dict.keys():
                    cls_module = object_dict.get(model.data.obj)
            method = getattr(cls_module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e

    @staticmethod
    def __handler_selector_method(model, object_dict):
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module_name, class_name = get_module_and_classname(model.data.className)
            module = importlib.import_module(module_name)
            cls_module = getattr(module, class_name)
            if TextUtils.isEmpty(model.data.obj) is False:
                cls_module = object_dict.get(model.data.obj)
            method = getattr(cls_module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e

    @staticmethod
    def __handler_auto_selector_method(model, object_dict):
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module_name, class_name = get_module_and_classname(model.data.className)
            module = importlib.import_module(module_name)
            cls_module = getattr(module, class_name)
            if not TextUtils.isEmpty(model.data.obj):
                cls_module = object_dict.get(model.data.obj)
            method = getattr(cls_module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e

    @staticmethod
    def __handler_auto_automator_script(model, object_dict):
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module = importlib.import_module('auto_engine_client.api.app.automator')
            if model.data.method in exchange_auto_method_map.keys():
                module = importlib.import_module('auto_engine_client.execute.execute_script_mode')
                method = getattr(module, exchange_auto_method_map.get(model.data.method))
            else:
                method = getattr(module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e

    @staticmethod
    def __handler_win_script(model, object_dict):
        try:
            p_objs = model.parse_objects(object_dict)
            args = tuple(p_objs)
            module = importlib.import_module('auto_engine_client.api.windows')
            if model.data.method in exchange_win_method_map.keys():
                module = importlib.import_module('auto_engine_client.execute.execute_script_mode')
                method = getattr(module, exchange_win_method_map.get(model.data.method))
            else:
                method = getattr(module, model.data.method)
            if method:
                result = method(*args)
                return result
            else:
                return 'no such method'
        except ImportError:
            raise BaseException('not support class')
        except BaseException as e:
            raise e


execute_script_model = ExecuteScript()

if __name__ == '__main__':
    print(execute_script_model.handler_model('', None))
