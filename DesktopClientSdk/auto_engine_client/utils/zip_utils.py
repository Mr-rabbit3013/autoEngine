# -*- coding:utf-8 -*-
# Time:3/18/25 PM3:47
# Author:秋田
# FileName:zip_utils.py
# SoftWare:PyCharm
import base64
import os
import zipfile
from pathlib import Path


def to_zip(files, output_path):
    """
    将文件列表打包为ZIP文件。

    :param files: 文件路径列表
    :param output_path: 输出的ZIP文件路径
    """
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in files:
            if os.path.isfile(file):
                zipf.write(file, arcname=Path(file).name)


def base64_zip_file(zip_path):
    """
    将ZIP文件读取为Base64编码的字符串。

    :param zip_path: ZIP文件路径
    :return: Base64编码的字符串
    """
    with open(zip_path, 'rb') as zip_file:
        return base64.b64encode(zip_file.read()).decode('utf-8')
