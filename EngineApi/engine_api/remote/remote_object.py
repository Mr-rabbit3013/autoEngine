# -*- coding:utf-8 -*-
# Time:2/12/25 AM9:26
# Author:秋田
# FileName:remote_object.py
# SoftWare:PyCharm
from engine_bridge.cloud_bridge.engine_context import EngineContext

from engine_core import RemoteEnvObject
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


class RemoteObject(RemoteEnvObject):
    """
    远程对象类，用于封装与 Java 对象交互的逻辑。

    该类继承自 JObject，并提供了创建、获取和操作远程 Java 对象的方法。
    它适用于需要在 Python 环境中与 Java 对象进行交互的场景。
    """

    def __get_selector(self):
        if hasattr(cloud_rpa_context, 'engine_current_client') is False:
            raise ValueError('engine value error')
        if hasattr(cloud_rpa_context, 'current_devices_id') is False:
            raise ValueError('engine value error')
        if hasattr(cloud_rpa_context, 'engine_client') is False:
            raise ValueError('engine value error')
        from engine_core.client_devices_manager import client_device_manager
        engine_context = client_device_manager.get_current_engine_context()
        if isinstance(engine_context, EngineContext):
            pass
        else:
            raise ValueError('engine value error')

        if engine_context == None:
            raise ValueError('engine value error')
        else:
            if hasattr(engine_context, 'engine_modules'):
                engine_modules = engine_context.engine_modules
                if hasattr(engine_modules, "remote"):
                    return engine_modules.RemoteObject
                else:
                    raise ValueError('engine value error')
            else:
                raise ValueError('engine value error')

    def __init__(self, package_name, cls_name, is_create_new_obj=True, init_func=''):
        """
        初始化 RemoteObject 实例。

        调用父类的构造函数以完成必要的初始化操作。
        """
        super().__init__(package_name, cls_name)
        remote_obj = self.__get_selector()(package_name, cls_name, is_create_new_obj, init_func)
        if isinstance(remote_obj, RemoteEnvObject):
            self.remote_package_name = remote_obj.remote_package_name
            self.remote_class_name = remote_obj.remote_class_name
            self.remote_obj_point = remote_obj.remote_obj_point
        else:
            raise ValueError('初始化 obj error by' + package_name + "." + cls_name)

    def create_new_remote_object(self, *args, **kwargs):
        """
        创建一个新的 Java 对象实例。

        该方法通过调用父类的 `create_new_java_obj` 方法来创建一个新的 Java 对象。
        具体行为取决于传入的参数和底层实现。

        参数:
            *args:
                可变位置参数，传递给 Java 对象构造函数的参数。
            **kwargs:
                可变关键字参数，传递给 Java 对象构造函数的参数。

        返回:
            object:
                新创建的 Java 对象实例。

        示例:
            remote_obj = RemoteObject()
            java_instance = remote_obj.create_new_java_obj("arg1", "arg2", key="value")
        """
        return self.remote_obj.create_new_remote_object(*args, **kwargs)

    def get_remote_instance(self, *args, **kwargs):
        """
        获取一个已存在的 Java 对象实例。

        该方法通过调用父类的 `get_instance` 方法来获取一个已存在的 Java 对象实例。
        具体行为取决于传入的参数和底层实现。

        参数:
            *args:
                可变位置参数，用于定位目标 Java 对象的标识符或其他信息。
            **kwargs:
                可变关键字参数，用于定位目标 Java 对象的标识符或其他信息。

        返回:
            object:
                已存在的 Java 对象实例。

        示例:
            remote_obj = RemoteObject()
            java_instance = remote_obj.get_instance("instance_id", key="value")
        """
        return self.remote_obj.get_remote_instance(*args, **kwargs)

    def get_java_obj_point(self):
        """
        获取当前对象的 Java 对象指针。

        该方法返回当前 RemoteObject 实例所关联的 Java 对象指针。
        指针通常用于标识底层 Java 对象的内存地址或引用。

        返回:
            object:
                当前对象的 Java 对象指针。

        示例:
            remote_obj = RemoteObject()
            java_obj_point = remote_obj.get_java_obj_point()
        """
        return self.remote_obj.java_obj_point

    def append_attr(self, key, value):
        """
        为当前对象添加或更新属性。

        该方法通过调用父类的 `append_attr` 方法，将指定的键值对添加到当前对象的属性中。
        如果键已存在，则会更新其值。

        参数:
            key (str):
                属性的键名。
            value (any):
                属性的值。

        返回:
            bool:
                操作是否成功。具体返回值取决于底层实现。

        示例:
            remote_obj = RemoteObject()
            success = remote_obj.append_attr("name", "example_value")
        """
        return self.remote_obj.append_attr(key, value)
