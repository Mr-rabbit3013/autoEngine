# -*- coding:utf-8 -*-
# Time:2024/7/29 16:21
# Author:秋田
# FileName:engine_client_adapter.py
# SoftWare:PyCharm
import os
import sys
import time

from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
from engine_core.utils import async_run


class DriverAdapter(object):

    def __init__(self):
        self.futures = {}
        self.logger = cloud_rpa_context.logger_comm
        self.health_msg_time = time.time()
        self.counter = 0
        self.task_p2p_topic = ""
        self.client_id = ''
        self.device_topic = ''
        self.task_topic = ''
        self.server_topic = ''
        self.device_p2p_topic = ''
        self.trace_id = ''

    def run_forever(self):
        pass

    def call_remote(self, unique_id, params, timeout=None):
        """
        :param unique_id: 任务唯一id
        :param params: 任务参数
        :param timeout: 超时时间
        :return:{"response":"boolean"}
        """
        """Used to call RPC methods provided by server via provide(..) function """
        future = self.call_async(unique_id, params)
        try:
            result = future.result(1E100 if timeout is None else timeout)
        except TimeoutError as err:
            # delete callback
            self.futures.pop(unique_id, None)
            raise err
        else:
            return result

    def call_async(self, unique_id, params):
        """
        :param unique_id: 任务唯一id
        :param params: 任务参数
        异步发送通信消息
        """
        from engine_core import AsyncResult
        self.logger.info("[call_async_start],unique_id={},params={}", unique_id, str(params))
        self.counter += 1
        result = AsyncResult()
        result.packet_id = self.counter
        self.futures[unique_id] = result
        self.p2p_push_message(self.task_p2p_topic, params)
        self.logger.info("[call_async_end],unique_id={},params={}", unique_id, str(params))
        return result

    # here it does the actual sending of the json message!
    @async_run
    def run_script_by_script_path(self, script_path):
        """
        通过网络下发的离线性脚本
        """
        self.logger.info("[run_script_by_network_start],script_path={}", script_path)
        # 使用 os 模块创建文件
        try:
            if not os.path.exists(script_path):
                self.logger.info("[run_script_failed],路径不存在path={}", script_path)
                raise Exception("用户脚本文件不存在,script={}".format(script_path))
            if os.path.isfile(script_path):
                self.logger.info("[run_script_by_single_file],用户脚本单脚本执行,script={}", script_path)
                import importlib.util
                spec = importlib.util.spec_from_file_location("external", script_path)
                external = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(external)
                my_function = getattr(external, "main")
                my_function()
            elif os.path.isdir(script_path):
                self.logger.info("[run_script_by_module],用户模块脚本执行,script={}", script_path)
                import importlib.util
                folder_path = script_path
                sys.path.append(folder_path)
                # main.py文件的完整路径
                main_file_path = os.path.join(folder_path, 'main.py')
                # 创建模块规范
                if not os.path.exists(main_file_path):
                    self.logger.exception(
                        "[run_script_failed_module_not_found],用户模块脚本main.py文件不存在,main_file_path={}",
                        main_file_path)
                    raise Exception("用户模块脚本文件不存在,main.py")
                spec = importlib.util.spec_from_file_location("external", main_file_path)
                # 根据模块规范创建模块对象
                external = importlib.util.module_from_spec(spec)
                # 加载并执行该模块
                spec.loader.exec_module(external)

                # 现在可以使用external模块中定义的任何内容了
                # 如果main.py中定义了main函数，你可以这样调用它：
                if hasattr(external, 'main'):
                    external.main()
                else:
                    self.logger.exception("[run_script_failed_module_main_found],用户模块脚本文件main,方法不存在{}",
                                          main_file_path)
                    raise Exception("用户模块脚本文件不存在,main方法不存在")
            else:
                self.logger.exception("[run_script_failed_module_not_found],用户模块脚本文件不存在,script={}",
                                      script_path)
        except Exception as e:
            self.logger.exception("用户脚本运行异常,e={}", e)
        finally:
            # if os.path.exists(self.script_path) and not self.debug:
            #     os.remove(self.script_path)
            #     self.logger.info("用户脚本文件已清理,script={}", self.script_path)
            self.logger.info("动态脚本执行完成,clientId={}")

    def on_message(self, client, userdata, msg):
        self.logger.info('[on_message],topic={},messageId={},msg={} ', msg.topic, str(msg.mid), str(msg.payload))
        pass

    def p2p_push_message(self, topic, data):
        self.logger.info('[p2p_push_message_start],topic={},data={}', topic, str(data))
        pass

    def on_connect(self, client, userdata, flags, rc):
        self.logger.info('[on_connect],Connected with result code userdata={},flags={},rc={}', str(userdata), flags,
                         rc)
        pass

    def on_disconnect(self, client, userdata, rc):
        if rc != 0:
            self.logger.warning('[on_disconnect],pid={},clientId={},rc={} ', os.getpid(), self.client_id, rc)

    def on_log(self, client, userdata, level, buf):
        if level == "INFO":
            head = 'INFO'
        elif level == 'NOTICE':
            head = 'NOTICE'
        elif level == 'WARN':
            head = 'WARN'
        elif level == 'ERR':
            head = 'ERR'
            self.logger.error('head={},buf={}', head, buf)
        elif level == 'DEBUG':
            head = 'DEBUG'
        else:
            head = level
        # self.logger.info('head={},buf={}', head, buf)

    def push_config(self):
        self.logger.info('[init_config],self.client_id={},self.device_topic={},self.task_topic={}', self.client_id,
                         self.device_topic, self.task_topic)
        timestamp = time.time()

        ''
        self.p2p_push_message(self.device_p2p_topic,
                              {
                                  "action": "initConfig",
                                  "data": {
                                      "clientTopic": self.task_topic,
                                      "serverDeviceId": self.client_id,
                                      "serverTopic": self.server_topic,
                                      "taskPayload": "{}",
                                      "timestamp": int(timestamp * 1000),
                                      "traceId": self.trace_id
                                  },
                                  "timestamp": int(timestamp * 1000),
                                  "formattedTime": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp)),
                                  "traceId": self.trace_id}
                              )

    def push_health_msg(self):
        self.logger.info('[push_health_msg],self.client_id={},self.device_topic={},self.task_topic={}', self.client_id,
                         self.device_topic, self.task_topic)
        timestamp = time.time()
        self.health_msg_time = timestamp
        self.p2p_push_message(self.device_p2p_topic,
                              {
                                  "action": "checkHealthMsg",
                                  "data": {
                                      "timestamp": int(timestamp * 1000),
                                      "traceId": str(self.trace_id)
                                  },
                                  "timestamp": int(timestamp * 1000),
                                  "formattedTime": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp)),
                                  "traceId": str(self.trace_id)}
                              )

    def push_exit_msg(self):
        self.logger.info('[push_exit_msg],self.client_id={},self.device_topic={},self.task_topic={}', self.client_id,
                         self.device_topic, self.task_topic)
        timestamp = time.time()
        self.health_msg_time = timestamp
        self.p2p_push_message(self.device_p2p_topic,
                              {
                                  "action": "exitProcess",
                                  "data": {
                                      "timestamp": int(timestamp * 1000),
                                      "traceId": self.trace_id
                                  },
                                  "timestamp": int(timestamp * 1000),
                                  "formattedTime": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp)),
                                  "traceId": self.trace_id})
