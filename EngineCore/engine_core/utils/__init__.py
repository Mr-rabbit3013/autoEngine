# Python -> Java 数据类型转换
import base64
import hashlib
import hmac
import inspect
import json
import re
import threading
import time
import uuid
import zipfile

import xmltodict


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


def generate_class_source(class_template, function_code, source_code: str):
    class_source_code = inspect.getsource(class_template)
    function_source_code = inspect.getsource(function_code)
    class_source_code = class_source_code.replace(function_source_code, source_code)
    return class_source_code


def get_function_value(value):
    if hasattr(value, "data") and hasattr(value, "data") and value.data.get('base64Object', {}).get('type', None):
        return value.data['base64Object']['value']
        # 如果不是以上类型，则无法进行转换

    return value


def parse_dump_json_zip(zip_file):
    """
    解析xml文件
    """
    data_list = []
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
                data_list.append(content.decode('utf-8'))
    data_sheet = data_list[-1]
    return json.loads(data_sheet)


def parse_dump_xml_zip(zip_file):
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


from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


def get_md5(str: bytes):
    hash_object = hashlib.md5(str)
    hash_hex = hash_object.hexdigest()
    return hash_hex


def replace_json(data):
    text = data.replace("null", "")
    pattern = re.compile(r"[^一-龥a-zA-Z0-9]")  # 匹配非中文字符、非大小写字母、非数字
    result = re.sub(pattern, "", text)  # 将匹配到的字符替换为空字符串
    return result


class HmacUtil:
    def __init__(self, shared_key: str, signExpireEnable: bool = True, expires_interval: int = 1000 * 60 * 5):
        self.logger = cloud_rpa_context.logger
        self.signExpireEnable = signExpireEnable
        self.shared_key = shared_key.encode('utf-8')
        self.expires_interval = expires_interval

    def sign_message(self, params):
        timestamp = int(time.time() * 1000)
        signature_b64 = self.get_hmac_sha256(timestamp, params)
        return signature_b64 + str(timestamp)

    def get_hmac_sha256(self, timestamp: int, params: dict):
        message = str(timestamp) + self.sort_params(params)
        signature = hmac.new(self.shared_key, message.encode('utf-8'), hashlib.sha256).digest()
        signature_b64 = base64.urlsafe_b64encode(signature).decode('utf-8')
        self.logger.info(
            "[get_hmac_sha256],HmacUtil get_hmac_sha256,shared_md5={},message_md5={},message={},signature_b64={}",
            get_md5(self.shared_key), get_md5(message.encode('utf-8')), message,
            signature_b64 + str(timestamp))
        return signature_b64

    # 验签操作
    def verify_message(self, params: dict, signature: str):
        times_tamp = signature.split("=")[1]
        expire_time = int(times_tamp) + self.expires_interval
        now_time = int(time.time() * 1000)
        if self.signExpireEnable:
            if expire_time < now_time:
                self.logger.info("signature is expired")
                return False
            else:
                expected_signature = self.get_hmac_sha256(int(times_tamp), params) + str(times_tamp)
                if signature == expected_signature:
                    self.logger.info(
                        "HmacUtil verifySign SignatureCheckIncludeTime EqualIncludeTime VerifySign check success!")
                    return True
                else:
                    self.logger.warning(
                        "HmacUtil verifySign SignatureCheckIncludeTime EqualIncludeTime VerifySign check failed!")
                    return False
        else:
            expected_signature = self.get_hmac_sha256(int(times_tamp), params) + str(times_tamp)
            if signature == expected_signature:
                self.logger.info(
                    "HmacUtil verifySign SignatureCheckExcludeTime EqualIncludeTime VerifySign check success!")
                return True
            else:
                self.logger.warning(
                    "HmacUtil verifySign SignatureCheckExcludeTime EqualIncludeTime VerifySign check failed!")
                return False

    def sort_params(self, params: dict):
        copy_params = params.copy()
        item = "data"
        data = copy_params[item]
        # 将参数按照参数名排序
        if isinstance(data, dict):
            new_data = replace_json(json.dumps(data, sort_keys=True, ensure_ascii=False))
        else:
            new_data = replace_json(data)
        copy_params[item] = ''.join(sorted(new_data))
        sorted_params = sorted(copy_params.items(), key=lambda x: x[0])
        # 将参数名和参数值拼接成参数字符串
        sorted_param_str = '&'.join(['{}={}'.format(k, v) for k, v in sorted_params])
        self.logger.info("HmacUtil sort_params sorted_param_str {}", sorted_param_str)
        return sorted_param_str
