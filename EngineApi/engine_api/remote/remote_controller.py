# -*- coding:utf-8 -*-
# Time:2/11/25 PM5:42
# Author:秋田
# FileName:remote_controller.py
# SoftWare:PyCharm
from functools import wraps

from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


def __get_selector():
    if hasattr(cloud_rpa_context, 'engine_current_client') is False:
        raise ValueError('engine value error')
    if hasattr(cloud_rpa_context, 'current_devices_id') is False:
        raise ValueError('engine value error')
    if hasattr(cloud_rpa_context, 'engine_client') is False:
        raise ValueError('engine value error')
    from engine_core.client_devices_manager import client_device_manager
    engine_context = client_device_manager.get_current_engine_context()
    if engine_context == None:
        raise ValueError('engine value error')
    else:
        if hasattr(engine_context, 'engine_modules'):
            engine_modules = engine_context.engine_modules
            if hasattr(engine_modules, "remote"):
                return engine_modules.remote.remote_controller
            else:
                raise ValueError('engine value error')
        else:
            raise ValueError('engine value error')


def invoke_native_method(obj: str = None,
                         packageName: str = None,
                         className: str = None,
                         methodName: str = None,
                         parameterTypes: list = None,
                         params: list = None) -> str:
    """
    调用本地方法并返回结果。

    该函数通过调用底层的选择器（selector）来执行指定类中的本地方法。
    它允许动态指定对象、类名、方法名、参数类型和参数值。

    参数:
        obj (str, optional):
            目标对象的标识符（通常是对象的引用或名称）。默认为 None。
        className (str, optional):
            包含目标方法的类的全限定名（例如 "com.example.MyClass"）。默认为 None。
        methodName (str, optional):
            要调用的方法的名称。默认为 None。
        parameterTypes (list, optional):
            方法参数的类型列表（例如 ["java.lang.String", "int"]）。
            每个元素应为参数类型的全限定名。默认为 None。
        params (list, optional):
            方法的实际参数值列表。参数值的顺序应与 parameterTypes 中的类型一致。默认为 None。

    返回:
        str:
            调用本地方法后返回的结果，通常是一个字符串表示。

    示例:
        # 调用 com.example.MyClass 类中的 myMethod 方法
        result = invoke_native_method(
            obj="myObject",
            className="com.example.MyClass",
            methodName="myMethod",
            parameterTypes=["java.lang.String", "int"],
            params=["hello", 42]
        )
        print(result)

    注意:
        - 如果任何必需参数未提供（例如 className 或 methodName），可能会导致调用失败。
        - 参数类型和参数值必须一一对应，否则可能导致运行时错误。
        - 底层实现依赖于 __get_selector()，确保其正确初始化并支持 invoke_native_method 方法。
    """
    return __get_selector().invoke_native_method(obj, packageName, className, methodName, parameterTypes, params)


def invoke_native_ui_method(obj: str = None,
                            packageName: str = None,
                            className: str = None,
                            methodName: str = None,
                            parameterTypes: list = None,
                            params: list = None) -> str:
    """
    调用本地 UI 方法并返回结果。

    该函数通过调用底层的选择器（selector）来执行指定类中的本地 UI 方法。
    它允许动态指定对象、类名、方法名、参数类型和参数值，适用于与用户界面相关的操作。

    参数:
        obj (str, optional):
            目标对象的标识符（通常是对象的引用或名称）。默认为 None。
        className (str, optional):
            包含目标方法的类的全限定名（例如 "com.example.MyUIComponent"）。默认为 None。
        methodName (str, optional):
            要调用的方法的名称。默认为 None。
        parameterTypes (list, optional):
            方法参数的类型列表（例如 ["java.lang.String", "int"]）。
            每个元素应为参数类型的全限定名。默认为 None。
        params (list, optional):
            方法的实际参数值列表。参数值的顺序应与 parameterTypes 中的类型一致。默认为 None。

    返回:
        str:
            调用本地 UI 方法后返回的结果，通常是一个字符串表示。

    示例:
        # 调用 com.example.MyUIComponent 类中的 updateUI 方法
        result = invoke_native_ui_method(
            obj="uiComponent",
            className="com.example.MyUIComponent",
            methodName="updateUI",
            parameterTypes=["java.lang.String", "boolean"],
            params=["newText", True]
        )
        print(result)

    注意:
        - 如果任何必需参数未提供（例如 className 或 methodName），可能会导致调用失败。
        - 参数类型和参数值必须一一对应，否则可能导致运行时错误。
        - 底层实现依赖于 __get_selector()，确保其正确初始化并支持 invoke_native_ui_method 方法。
        - 该函数专用于与 UI 相关的操作，请确保传入的类和方法与 UI 组件相关。
    """
    return __get_selector().invoke_native_ui_method(obj, packageName, className, methodName,
                                                    parameterTypes,
                                                    params)


def called_remote_function(obj):
    """
    装饰器：用于调用远程 Java 函数。

    该装饰器将目标函数包装为一个远程调用函数，通过底层选择器（selector）调用 Java 方法。
    它支持错误处理和重试机制，并允许在发生错误时执行特定的回调或重载逻辑。

    参数:
        obj (callable):
            被装饰的目标函数。该函数将被包装并传递给底层选择器进行远程调用。

    返回:
        callable:
            包装后的函数，调用时会触发底层选择器的 `called_java_function` 方法。

    错误处理相关属性（可选）:
        @error_callback:
            错误发生时的回调函数，用于处理异常情况。
        @error_done_step_route:
            错误发生后需要装载的路由（route），用于导航到特定页面或流程。
        @raise_step_exception:
            错误节点信息，标识发生错误的具体位置。
        @func_error_replay_time:
            函数调用失败时的重试次数。
        @is_error_will_reload_route:
            布尔值，指示是否在错误处理完成后重新加载错误节点。

    示例:
        @called_remote_function
        def my_remote_function(param1, param2):
            # 远程调用逻辑
            pass

        # 调用时会通过底层选择器执行远程调用
        result = my_remote_function("arg1", "arg2")

    注意:
        - 底层实现依赖于 __get_selector()，确保其正确初始化并支持 `called_java_function` 方法。
        - 错误处理相关属性需要在目标函数中定义，否则不会生效。
    """

    @wraps(obj)
    def wrapper(*args, **kwargs):
        return __get_selector().called_remote_function(obj, *args, **kwargs)

    return wrapper


def called_remote_in_main_looper_function(obj):
    """
    装饰器：用于在主线程 Looper 中调用远程 Java 函数。

    该装饰器将目标函数包装为一个远程调用函数，并确保调用发生在主线程的 Looper 中。
    它适用于需要与 UI 或主线程交互的场景，例如更新界面或处理用户事件。

    参数:
        obj (callable):
            被装饰的目标函数。该函数将被包装并传递给底层选择器进行远程调用。

    返回:
        callable:
            包装后的函数，调用时会触发底层选择器的 `called_java_in_main_looper_function` 方法。

    错误处理相关属性（可选）:
        @error_callback:
            错误发生时的回调函数，用于处理异常情况。
        @error_done_step_route:
            错误发生后需要装载的路由（route），用于导航到特定页面或流程。
        @raise_step_exception:
            错误节点信息，标识发生错误的具体位置。
        @func_error_replay_time:
            函数调用失败时的重试次数。
        @is_error_will_reload_route:
            布尔值，指示是否在错误处理完成后重新加载错误节点。

    示例:
        @called_remote_in_main_looper_function
        def my_ui_update_function(param1, param2):
            # 在主线程中更新 UI 的逻辑
            pass

        # 调用时会通过底层选择器在主线程 Looper 中执行远程调用
        result = my_ui_update_function("arg1", "arg2")

    注意:
        - 底层实现依赖于 __get_selector()，确保其正确初始化并支持 `called_java_in_main_looper_function` 方法。
        - 由于调用发生在主线程 Looper 中，请确保目标函数不会阻塞主线程。
        - 错误处理相关属性需要在目标函数中定义，否则不会生效。
    """

    @wraps(obj)
    def wrapper(*args, **kwargs):
        return __get_selector().called_remote_in_main_looper_function(obj, *args, **kwargs)

    return wrapper
