#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2025/2/21
# @Last Modified by:  sephyioth
# @Last Modified time: 2025/2/21
# @File: __init__.py
import datetime
import logging
import os
import tempfile

logger = logging.getLogger('engineLog')
logger.setLevel(logging.DEBUG)  # 设置日志级别为 DEBUG
temp_dir = tempfile.gettempdir()
now = datetime.datetime.now()
# 将当前日期转换为指定格式的字符串
date_str = now.strftime('%Y_%m_%d_%H_%M_%S')
log_file_path = os.path.join(temp_dir, "logs", f'cloud_engine_{date_str}_runtime.log')
# 创建一个文件处理器，将日志写入文件
file_handler = logging.FileHandler(log_file_path)
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)

# 创建一个控制台处理器，将日志输出到控制台
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(console_formatter)

# 将处理器添加到 logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)
logger.info("will record log in path :" + log_file_path)


def log_without_newlines(self, message):
    # 去掉消息中的回车符号
    clean_message = message.replace('\n', '').replace('\r', '')
    self.logger.info(clean_message)
