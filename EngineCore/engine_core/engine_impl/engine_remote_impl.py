# -*- coding:utf-8 -*-
# Time:2024/2/4 14:30
# Author:秋田
# FileName:engine_remote_impl.py
# SoftWare:PyCharm
# SoftWare:PyCharm
import json
from types import SimpleNamespace

from engine_core.engine_impl.engine_client_adapter import DriverAdapter

from engine_bridge.cloud_bridge.data_cast import remote_data_to_native, native_data_to_remote
from engine_core.engine_impl.beans.engine_function_type import RunFunctionBean
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


def notify_user_message(action_id, data):
    '''
    发送用户请求

    :param message:
    :return:
    '''
    from engine_core.client_devices_manager import client_device_manager
    if client_device_manager.engine_user_clients:
        for engine_client_key in client_device_manager.engine_clients.keys():
            driver = client_device_manager.engine_user_clients.get(engine_client_key)
            if isinstance(driver, DriverAdapter):
                return driver.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
    return None


def invoke_user_method_impl(obj: str = None, className: str = None, packageName=None, methodName: str = None,
                            parameterTypes: list = None,
                            params: list = None, isCoats=True):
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
    from engine_core.engine_impl.beans.response_type import Response

    func_info = RunFunctionBean(methodName)
    func_info.setObj(obj)
    func_info.set_class_name(className)
    func_info.set_package_name(packageName)

    for type, value in zip(parameterTypes, params):
        func_info.add_parameter(native_data_to_remote(value).__dict__)
    from engine_core.engine_impl.engine_func_remote_call import generate_script_params

    action_id, data = generate_script_params("invokeNativeMethod", cloud_rpa_context.traceId,
                                             func_info)
    cloud_rpa_context.logger.info("[generate_script_params],action_id={},data={}", action_id,
                                  data)
    pyCmd = notify_user_message(action_id, data)
    cloud_rpa_context.logger.info("[call_remote_res],action_id={},pyCmd={}", action_id, pyCmd)
    response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
    if response.code != 0:
        raise Exception("函数:{},执行失败，失败原因：{}".format(response.data.value, response.message))
    return remote_data_to_native(parameters_dto=response.data)


def invoke_native_method_impl(obj: str = None, className: str = None, packageName=None, methodName: str = None,
                              parameterTypes: list = None,
                              params: list = None, isCoats=True):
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
    from engine_core.engine_impl.beans.response_type import Response

    func_info = RunFunctionBean(methodName)
    func_info.setObj(obj)
    func_info.set_class_name(className)
    func_info.set_package_name(packageName)

    for type, value in zip(parameterTypes, params):
        func_info.add_parameter(native_data_to_remote(value).__dict__)
    from engine_core.engine_impl.engine_func_remote_call import generate_script_params, engine_back_value_decorator

    action_id, data = generate_script_params("invokeNativeMethod", cloud_rpa_context.traceId,
                                             func_info)
    cloud_rpa_context.logger.info("[generate_script_params],action_id={},data={}", action_id,
                                  data)
    pyCmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                       cloud_rpa_context.RPC_TIMEOUT)
    cloud_rpa_context.logger.info("[call_remote_res],action_id={},pyCmd={}", action_id, pyCmd)
    response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
    if response.code != 0:
        raise Exception("函数:{},执行失败，失败原因：{}".format(response.data.value, response.message))
    if isCoats:
        return engine_back_value_decorator(response.data.type, response.data.value)
    else:
        return remote_data_to_native(parameters_dto=response.data)


def invoke_native_ui_method_impl(obj: str = None, className: str = None, packageName=None, methodName: str = None,
                                 parameterTypes: list = None,
                                 params: list = None, isCoats=True):
    from engine_core.engine_impl.beans.response_type import Response
    from engine_core.engine_impl.engine_func_remote_call import generate_script_params, engine_back_value_decorator
    func_info = RunFunctionBean(methodName)
    func_info.setObj(obj)
    func_info.set_class_name(className)
    func_info.set_package_name(packageName)
    for va_type, value in zip(parameterTypes, params):
        func_info.add_parameter(native_data_to_remote(value).__dict__)

    action_id, data = generate_script_params("invokeUINativeMethod", cloud_rpa_context.traceId,
                                             func_info)
    cloud_rpa_context.logger.info("[generate_script_params],action_id={},data={}", action_id,
                                  data)
    pyCmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                       cloud_rpa_context.RPC_TIMEOUT)
    cloud_rpa_context.logger.info("[call_remote_res],action_id={},pyCmd={}", action_id, pyCmd)
    response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
    if response.code != 0:
        raise Exception("函数:{},执行失败，失败原因：{}".format(func_info.__name__, response.message))
    if isCoats:
        return engine_back_value_decorator(response.data.type, response.data.value)
    else:
        return remote_data_to_native(response.data)


def parse_java_params(args):
    from engine_core.engine_bridge_remote import JObject
    params_type = []
    params_obj = []
    for index in range(0, len(args)):
        param_item_obj = args[index]
        if isinstance(param_item_obj, str):
            params_type.append('java.lang.String')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, bool):
            params_type.append('boolean')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, int):
            params_type.append('int')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, float):
            params_type.append('float')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, JObject):
            params_type.append(param_item_obj.java_class_name)
            params_obj.append(param_item_obj.java_obj_point)
    return params_type, params_obj


def parse_remote_params(args):
    from engine_core import RemoteEnvObject
    params_type = []
    params_obj = []
    for index in range(0, len(args)):
        param_item_obj = args[index]
        if isinstance(param_item_obj, str):
            params_type.append('str')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, bool):
            params_type.append('bool')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, int):
            params_type.append('int')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, float):
            params_type.append('float')
            params_obj.append(param_item_obj)
        elif isinstance(param_item_obj, RemoteEnvObject):
            params_type.append(param_item_obj.remote_class_name)
            params_obj.append(param_item_obj.remote_obj_point)
    return params_type, params_obj


def get_single_java_obj_impl(class_name, args):
    return invoke_native_method_impl(className='com.cloud.engine.rpa.sdk.action.EngineAutomation',
                                     methodName='getSingleJavaObj',
                                     parameterTypes=['java.lang.String', 'java.lang.String'],
                                     params=[class_name, args])


def create_new_java_obj_impl(class_name, args):
    return invoke_native_method_impl(className='com.cloud.engine.rpa.sdk.action.EngineAutomation',
                                     methodName='createNewJavaObj',
                                     parameterTypes=['java.lang.String', 'java.lang.String'],
                                     params=[class_name, args])


def get_single_remote_obj_impl(package_name, class_name, args):
    import json
    # args 可能是 dict，需要先转为 JSON 字符串
    if isinstance(args, dict):
        from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder
        args_str = json.dumps(args, cls=CustomJSONEncoder, ensure_ascii=False)
    else:
        args_str = args
    return invoke_native_method_impl(className='auto_engine_client.execute.execute_script_mode',
                                     methodName='get_single_remote_obj',
                                     parameterTypes=['str', 'str', 'str'],
                                     params=[package_name, class_name, args_str],
                                     isCoats=False)


def create_new_remote_obj_impl(package_name, class_name, args):
    import json
    # args 可能是 dict（包含 ParametersDTO 等不可 JSON 序列化的对象），
    # 需要先转为 JSON 字符串，避免 native_data_to_remote 递归转换导致序列化失败
    if isinstance(args, dict):
        from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder
        args_str = json.dumps(args, cls=CustomJSONEncoder, ensure_ascii=False)
    else:
        args_str = args
    return invoke_native_method_impl(className='auto_engine_client.execute.execute_script_mode',
                                     methodName='create_new_remote_obj',
                                     parameterTypes=['str', 'str', 'str'],
                                     params=[package_name, class_name, args_str],
                                     isCoats=False)


def called_java_function_impl(obj, *args, **kwargs):
    """
    step route init
    @error_callback : 错误回调
    @error_done_step_route : 错误需要装载的route
    @raise_step_exception :  错误节点
    @func_error_replay_time : 重试次数
    @is_error_will_reload_route : 错误处理后是否需要重载错误节点
    """

    params_type, params_obj = parse_java_params(args[1:])
    print(obj.__name__ + " was called")
    result = invoke_native_method_impl(
        obj=args[0].java_obj_point,
        className=args[0].java_class_name,
        methodName=obj.__name__,
        parameterTypes=params_type,
        params=params_obj)
    return result


def called_java_in_main_looper_function_impl(obj, *args, **kwargs):
    """
        step route init
        @error_callback : 错误回调
        @error_done_step_route : 错误需要装载的route
        @raise_step_exception :  错误节点
        @func_error_replay_time : 重试次数
        @is_error_will_reload_route : 错误处理后是否需要重载错误节点
        """
    params_type, params_obj = parse_java_params(args[1:])
    print(obj.__name__ + " was called")
    result = invoke_native_ui_method_impl(
        obj=args[0].java_obj_point,
        className=args[0].java_class_name,
        methodName=obj.__name__,
        parameterTypes=params_type,
        params=params_obj)
    return result


def called_remote_function_impl(obj, *args, **kwargs):
    """
    step route init
    @error_callback : 错误回调
    @error_done_step_route : 错误需要装载的route
    @raise_step_exception :  错误节点
    @func_error_replay_time : 重试次数
    @is_error_will_reload_route : 错误处理后是否需要重载错误节点
    """

    params_type, params_obj = parse_remote_params(args[1:])
    print(obj.__name__ + " was called")
    result = invoke_native_method_impl(
        obj=args[0].remote_obj_point,
        packageName=args[0].remote_package_name,
        className=args[0].remote_class_name,
        methodName=obj.__name__,
        parameterTypes=params_type,
        params=params_obj,
        isCoats=False
    )
    return result


def called_remote_in_main_looper_function_impl(obj, *args, **kwargs):
    """
        step route init
        @error_callback : 错误回调
        @error_done_step_route : 错误需要装载的route
        @raise_step_exception :  错误节点
        @func_error_replay_time : 重试次数
        @is_error_will_reload_route : 错误处理后是否需要重载错误节点
        """
    params_type, params_obj = parse_remote_params(args[1:])
    print(obj.__name__ + " was called")
    result = invoke_native_ui_method_impl(
        obj=args[0].remote_obj_point,
        packageName=args[0].remote_package_name,
        className=args[0].remote_class_name,
        methodName=obj.__name__,
        parameterTypes=params_type,
        isCoats=False,
        params=params_obj)
    return result
