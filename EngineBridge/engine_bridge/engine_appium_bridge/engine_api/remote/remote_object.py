# -*- coding:utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:remote_object.py
# SoftWare:PyCharm

from engine_bridge.cloud_bridge import TextUtils
from engine_core import RemoteEnvObject
from engine_core import parse_remote_params, create_new_remote_obj_impl, get_single_remote_obj_impl


class RemoteObject(RemoteEnvObject):
    """
    与 webdriver/automator bridge 一致的 RemoteObject 形态。
    具体远程对象语义由 engine_core 侧承载，这里保证签名与其他 bridge 对齐。
    """

    def __init__(self, package_name='', cls_name='', is_new_obj=False, init_func=''):
        super().__init__(package_name, cls_name)
        # 避免重复赋值
        self.remote_obj_point = ''
        try:
            if is_new_obj:
                self.create_new_remote_object(package_name, cls_name)
            else:
                if not init_func:
                    raise ValueError("init_func must be provided when is_new_obj is False")
                self.get_remote_instance(package_name, cls_name, init_func)
        except Exception as e:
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

