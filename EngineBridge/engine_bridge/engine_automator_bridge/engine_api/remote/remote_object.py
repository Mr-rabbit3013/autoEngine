# -*- coding:utf-8 -*-
# Time:2/12/25 AM9:26
# Author:秋田
# FileName:remote_object.py
# SoftWare:PyCharm
from functools import wraps

from engine_bridge.cloud_bridge import TextUtils
from engine_core import RemoteEnvObject
from engine_core import parse_remote_params, create_new_remote_obj_impl, get_single_remote_obj_impl


class RemoteObject(RemoteEnvObject):
    """
    远程对象类，用于封装与 Java 对象交互的逻辑。

    该类继承自 JObject，并提供了创建、获取和操作远程 Java 对象的方法。
    它适用于需要在 Python 环境中与 Java 对象进行交互的场景。
    """

    def __init__(self, package_name='', cls_name='', is_new_obj=False, init_func='', is_user_obj=True):
        super().__init__(package_name, cls_name)
        # 避免重复赋值
        self.remote_obj_point = ''  # 如果有明确用途，请添加注释解释
        try:
            if is_new_obj:
                self.create_new_remote_object(package_name, cls_name)
            else:
                if not init_func:
                    raise ValueError("init_func must be provided when is_new_obj is False")
                self.get_remote_instance(package_name, cls_name, init_func)
        except Exception as e:
            # 根据实际需求处理异常，例如记录日志或重新抛出
            print(f"Error during initialization: {e}")
            raise

    def create_new_remote_object(self, *args, **kwargs):
        if len(args) < 2:
            raise ValueError("At least two arguments are required: package_name and cls_name")
        package_name = args[0]
        cls_name = args[1]
        param_types, param_values = parse_remote_params(args[2:])
        if len(param_types) != len(param_values):
            raise ValueError("Mismatched lengths of param_types and param_values")
        params = {
            'parameters': [{'type': param_types[i], 'value': param_values[i]} for i in range(len(param_types))]
        }
        remote_obj_point = create_new_remote_obj_impl(package_name, cls_name, params)
        if isinstance(remote_obj_point, RemoteEnvObject):
            if f"{package_name}.{cls_name}" == remote_obj_point.remote_class_name:
                remote_obj_point = remote_obj_point.remote_obj_point
            else:
                raise RuntimeError(
                    f"Failed to create object for class {cls_name} with parameters {remote_obj_point.remote_class_name}")
        if not remote_obj_point or TextUtils.isEmpty(remote_obj_point):
            raise RuntimeError(f"Failed to create object for class {cls_name} with parameters {params}")
        self.__dict__.update({
            "remote_obj_point": remote_obj_point,
            "remote_class_name": cls_name,
            "remote_package_name": package_name
        })
        return remote_obj_point

    def get_remote_instance(self, package_name, cls_name, method_name, *args, **kwargs):
        # 检查参数是否足够
        try:
            remote_obj_point = get_single_remote_obj_impl(package_name, cls_name, method_name)
        except Exception as e:
            raise RuntimeError(f"Failed to create object: {e}")
        if isinstance(remote_obj_point, RemoteEnvObject):
            if f"{package_name}.{cls_name}" == remote_obj_point.remote_class_name:
                remote_obj_point = remote_obj_point.remote_obj_point
            else:
                raise RuntimeError(
                    f"Failed to create object for class {cls_name} with parameters {remote_obj_point.remote_class_name}")
        if remote_obj_point is None or not remote_obj_point.strip():
            raise RuntimeError(f"create object error by: {cls_name}")
        self.remote_obj_point = remote_obj_point
        self.remote_class_name = cls_name
        self.remote_package_name = package_name
        return remote_obj_point

    def get_java_obj_point(self):
        return self.remote_obj_point

    def append_attr(self, key, value):
        self.__setattr__(key, value)


def called_remote_function(obj):
    """
    step route init
    @error_callback : 错误回调
    @error_done_step_route : 错误需要装载的route
    @raise_step_exception :  错误节点
    @func_error_replay_time : 重试次数
    @is_error_will_reload_route : 错误处理后是否需要重载错误节点
    """

    @wraps(obj)
    def wrapper(*args, **kwargs):
        from engine_core import called_java_function_impl
        return called_java_function_impl(obj, *args, **kwargs)

    return wrapper


def called_remote_in_main_looper_function(obj):
    """
        step route init
        @error_callback : 错误回调
        @error_done_step_route : 错误需要装载的route
        @raise_step_exception :  错误节点
        @func_error_replay_time : 重试次数
        @is_error_will_reload_route : 错误处理后是否需要重载错误节点
        """

    @wraps(obj)
    def wrapper(*args, **kwargs):
        from engine_core import called_java_in_main_looper_function_impl
        return called_java_in_main_looper_function_impl(obj, *args, **kwargs)

    return wrapper


def invoke_native_ui_method(obj: str = None, packageName: str = None, className: str = None, methodName: str = None,
                            parameterTypes: list = None,
                            params: list = None, isCoats: bool = True) -> str:
    """
           obj: 对象
           className: 类名
           methodName: 方法名
           parameterTypes: 参数类型
           params: 参数
           # https://gist.github.com/xingstarx/16284f98749022092afb7188ea08f7f7
           """
    """
     {
        "action": "invokeUINativeMethod",
        "actionId": "abcd",
        "traceId": "efgh",
        "timestamp": "1684900969602",
        "data": {
            "method": "start",
            "parameters": [
                {
                    "type": "java.lang.String",
                    "value": "123"
                },
                {
                    "type": "int",
                    "value": "7"
                }
            ],
            "obj": null,
            "className": "com.engine.retry",
            "version": "1.0"
        }
    }
    """
    from engine_core import invoke_native_ui_method_impl
    return invoke_native_ui_method_impl(obj=obj, className=className, packageName=packageName, methodName=methodName,
                                        parameterTypes=parameterTypes,
                                        params=params, isCoats=isCoats)


def invoke_native_method(obj: str = None, packageName: str = None, className: str = None, methodName: str = None,
                         parameterTypes: list = None,
                         params: list = None, isCoats: bool = True) -> str:
    """
    obj: 对象
    className: 类名
    methodName: 方法名
    parameterTypes: 参数类型
    params: 参数
    # https://gist.github.com/xingstarx/16284f98749022092afb7188ea08f7f7
    """
    """
     {
        "action": "invokeNativeMethod",
        "actionId": "abcd",
        "traceId": "efgh",
        "timestamp": "1684900969602",
        "data": {
            "method": "start",
            "parameters": [
                {
                    "type": "java.lang.String",
                    "value": "123"
                },
                {
                    "type": "int",
                    "value": "7"
                }
            ],
            "obj": null,
            "className": "com.engine.retry",
            "version": "1.0"
        }
    }
    """
    from engine_core import invoke_native_method_impl
    return invoke_native_method_impl(obj=obj, className=className, packageName=packageName, methodName=methodName,
                                     parameterTypes=parameterTypes,
                                     params=params, isCoats=isCoats)
