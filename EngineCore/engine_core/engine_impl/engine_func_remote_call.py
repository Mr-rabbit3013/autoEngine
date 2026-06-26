# Python -> Java 数据类型转换
import base64
import inspect
import json
import os
import re
import threading
import time
import uuid
import zipfile
from typing import Union

import xmltodict
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from engine_core.engine_impl.generated.java_remote_python import JavaServiceResponse
from engine_core.engine_impl.generated.py_remote_java import PyCmdParam


def get_action_id():
    return str(uuid.uuid4()).replace("-", "")


def generate_function_source(method,
                             method_template,
                             exec_function: bool = False) -> str:
    function_codes = []
    source_code = inspect.getsource(method_template)
    method_set = []
    for method in method['methods']:
        # 构造函数名
        function_name = method['name']
        # 构造函数参数列表
        function_code = source_code.replace("function_names", function_name)
        if function_name not in method_set:
            method_set.append(function_name)
            function_codes.append(function_code)
        if exec_function:
            # 执行函数代码，将函数添加到当前命名空间
            exec(function_code, globals())
    return "\n".join(function_codes)


def generate_class_source(class_template, function_code, source_code: Union[str, bool]):
    class_source_code = inspect.getsource(class_template)
    function_source_code = inspect.getsource(function_code)
    class_source_code = class_source_code.replace(function_source_code, source_code)
    return class_source_code


def get_function_value(value):
    if hasattr(value, "data") and hasattr(value, "data") and value.data.get('base64Object', {}).get('type', None):
        return value.data['base64Object']['value']
        # 如果不是以上类型，则无法进行转换

    return value


def check_process_exit(config):
    if config.thrift_client:
        thrift_client = config.thrift_client
        pyCmd = PyCmdParam()
        pyCmd.clientId = config.clientId
        pyCmd.actionId = config.actionId
        pyCmd.traceId = config.traceId
        pyCmd.timestamp = str(int(time.time() * 1000))
        pyCmd.params = json.dumps({
            "action": "checkProcessExit",
            "params": {
                "pid": os.getpid(),
                "clientId": config.clientId,
                "actionId": config.actionId
            },
            "traceId": ""},
            ensure_ascii=False)
        res: JavaServiceResponse = thrift_client.javaCallPythonService(pyCmd)
        if not res.success:
            return True
        return False


def scan_java_method(config, class_name):
    pyCmd = PyCmdParam()
    pyCmd.clientId = config.clientId
    pyCmd.actionId = get_action_id()
    pyCmd.traceId = "config.traceId"
    pyCmd.timestamp = str(int(time.time() * 1000))
    pyCmd.params = json.dumps({
        "action": "scanJavaMethod",
        "data": {
            "className": class_name
        }
    }, ensure_ascii=False)
    res: JavaServiceResponse = config.thrift_client.pyCallJavaService(pyCmd)
    interface = json.loads(res.res)
    return interface


def generate_functions(config, class_name):
    function_codes = []
    uiautomator = scan_java_method(class_name)
    res: JavaServiceResponse = config.thrift_client.pyCallJavaService(uiautomator)
    interface = json.loads(res.res)
    config.logger_app.info("---getActionMethod---,pyCmd={},res={}", uiautomator, res)
    with open('template_jinja2_test.py', 'r') as template_file:
        script_temp = template_file.read()
        for method in interface['methods']:
            # 构造函数名
            function_name = method['name']
            # 构造函数参数列表
            function_code = script_temp.replace("function_names", function_name)
            function_codes.append(function_code)
            # 执行函数代码，将函数添加到当前命名空间
            exec(function_code, globals())
    return function_codes


def python_to_java_type(python_type: type) -> str:
    """
    python类型转Java类型
    """
    from engine_core.engine_bridge_remote import JObject
    from engine_bridge.engine_android_bridge.engine_api.selector.direction import Direction
    from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector
    from engine_bridge.engine_appium_bridge.engine_api.selector.by_selector import BySelector as AppiumSelector
    type_mapping = {
        int: "int",
        float: "float",
        bool: "boolean",
        list: "java.util.List",
        set: "java.util.Set",
        dict: "java.util.Map",
        str: "java.lang.String",
        object: 'java.lang.Object',
        JObject: 'java.lang.Object',
        # coast to engine object
        Direction: Direction.java_cls_name,
        BySelector: BySelector.java_cls_name,
        AppiumSelector: AppiumSelector.get_class_name(),
    }
    return type_mapping.get(python_type, "void")


def python_to_remote_type(python_type: type) -> str:
    """
    python类型转Java类型
    """
    from engine_core.engine_bridge_remote import JObject
    from engine_bridge.engine_android_bridge.engine_api.selector.direction import Direction
    from engine_bridge.engine_webdriver_bridge.engine_api.selector.by_selector import BySelector
    from engine_bridge.engine_automator_bridge.engine_api.selector.by_selector import BySelector as AutoSelector
    from engine_bridge.engine_android_bridge.engine_api.selector.by_selector import BySelector as AndroidSelector
    from engine_bridge.engine_appium_bridge.engine_api.selector.by_selector import BySelector as AppiumSelector

    type_mapping = {
        int: "int",
        float: "float",
        bool: "boolean",
        list: "list",
        set: "set",
        dict: "dict",
        str: "str",
        object: 'Object',
        JObject: 'Object',
        # coast to engine object
        Direction: Direction.java_cls_name,
        BySelector: BySelector.get_class_name(),
        AutoSelector: AutoSelector.get_class_name(),
        AndroidSelector: AndroidSelector.get_class_name(),
        # appium bridge BySelector（移动端协议里会用到）
        AppiumSelector: AppiumSelector.get_class_name(),
    }
    return type_mapping.get(python_type, "void")


def engine_back_value_cast(value_type, value):
    """
    返回值装饰器
    """
    from engine_core.engine_bridge_remote import JObject
    if value_type == "java.lang.String":
        return value
    elif value_type == "int" or value_type == "java.lang.Integer":
        return int(value)
    elif value_type == "float" or value_type == "java.lang.Float":
        return float(value)
    elif value_type == "boolean" or value_type == "java.lang.Boolean":
        return value.lower() == "true"
    elif value_type == "void":
        return None
    elif value_type == 'java.lang.Object':
        remote_obj = JObject()
        remote_obj.remote_obj = value
        return remote_obj
    else:
        remote_obj = JObject()
        remote_obj.java_class_name = value_type
        remote_obj.remote_obj = value
        return remote_obj


def engine_back_value_decorator(value_type, value):
    """
    返回值装饰器
    """
    from engine_core.engine_bridge_remote import JObject
    if value_type == "java.lang.String":
        return value
    elif value_type == "int" or value_type == "java.lang.Integer":
        return int(value)
    elif value_type == "float" or value_type == "java.lang.Float":
        return float(value)
    elif value_type == "boolean" or value_type == "java.lang.Boolean":
        return value.lower() == "true"
    elif value_type == "void":
        return None
    elif value_type == 'java.lang.Object':
        j_obj = JObject()
        j_obj.remote_obj = value
        return j_obj
    else:
        j_obj = JObject()
        j_obj.java_class_name = value_type
        j_obj.remote_obj = value
        return j_obj


def generate_script_params(action, trace_id, data):
    action_id = get_action_id()
    if isinstance(data, str):
        _data = data
    else:
        _data = dict(data)
    timestamp = time.time()
    data = {
        "action": action,
        "actionId": action_id,
        "traceId": trace_id,
        "timestamp": str(int(timestamp * 1000)),
        "formattedTime": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp)),
        "data": _data
    }
    return action_id, data


def get_config_info(name: str):
    import os
    from cryptography.fernet import Fernet
    import json
    fernet = Fernet(name.encode())
    current_path = os.path.abspath(os.path.dirname(__file__))
    with open(os.path.join(current_path, "info.pic"), 'r') as f:
        decrypted_data = fernet.decrypt(f.read().encode("utf-8"))
    return json.loads(decrypted_data)


def encrypt_config(name: str, data: dict):
    import os
    from cryptography.fernet import Fernet
    import json
    password = name.encode()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=name[:16].encode(),
        iterations=390000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password))

    fernet = Fernet(key)
    current_path = os.path.abspath(os.path.dirname(__file__))
    with open(os.path.join(current_path, "info.pic"), 'w') as f:
        decrypted_data = fernet.encrypt(str(json.dumps(data)).encode("utf-8"))
        f.write(decrypted_data.decode("utf-8"))


def parse_xml_zip(zip_file):
    """
    解析xml文件
    """
    data_dict = None
    with zipfile.ZipFile(zip_file) as zf:
        """
        `namelist()`返回ZIP文档中包含的所有文件的文件名列表`
        原则上约定了只有一个文件
        """
        if len(zf.namelist()) > 1:
            raise Exception("zip文件中包含多个文件,size={}".format(len(zf.namelist())))
        for name in zf.namelist():
            # 读取ZIP文件中的文件内容
            with zf.open(name) as f:
                content = f.read()
                data_dict = xmltodict.parse(content)

    return data_dict


# 创建一个线程池调度器
def async_run(f):
    def wrapper(*args, **kwargs):
        thr = threading.Thread(target=f, args=args, kwargs=kwargs)
        thr.start()

    return wrapper


def to_java_camel_case(underscore_str):
    # 将下划线字符串转为驼峰字符串
    camel_case = re.sub(r'_([a-z])', lambda x: x.group(1).upper(), underscore_str)

    # 将首字母小写
    camel_case = camel_case[:1].lower() + camel_case[1:]

    return camel_case


class AsyncResult(object):
    def __init__(self):
        self._event = threading.Event()
        self._result = None
        self._exception = None

    def set_result(self, result):
        self._result = result
        self._event.set()

    def set_exception(self, exception):
        self._exception = exception
        self._event.set()

    def result(self, timeout=None):
        if self._event.wait(timeout):
            return self._result
        else:
            raise TimeoutError()

    def exception(self, timeout=None):
        if self._event.wait(timeout):
            return self._exception
        else:
            raise TimeoutError()
