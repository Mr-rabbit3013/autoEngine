# -*- coding:utf-8 -*-
# Time:2/25/25 PM3:42
# Author:秋田
# FileName:app_utils_model.py
# SoftWare:PyCharm
import os
from pathlib import Path

import oss2
from oss2.exceptions import OssError
import random
import string

from auto_engine_client.utils.devices_utils import DeviceUtils


class AppUtils:

    def __init__(self):
        from config_key import oss_accessKey, oss_secretKey, oss_bucket_name
        # 阿里云账号AccessKey拥有所有API的访问权限，风险很高。强烈建议您创建并使用RAM账号进行API访问或日常运维，请登录RAM控制台创建RAM账号。
        auth = oss2.Auth(oss_accessKey, oss_secretKey)
        # Endpoint以杭州为例，其它Region请按实际情况填写。
        self.bucket = oss2.Bucket(auth, 'cn-hangzhou-alipay-e.oss-alipay.aliyuncs.com', oss_bucket_name)

    def generate_random_string(self, length=20):
        """
        随机生成一个指定长度的字符串，包含数字和字母。

        :param length: 字符串长度（默认为 20）
        :return: 随机生成的字符串
        """
        # 定义字符池：数字 + 大小写字母
        characters = string.digits + string.ascii_letters  # '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'

        # 随机选择字符并拼接成字符串
        random_string = ''.join(random.choices(characters, k=length))
        return random_string

    # 测试函数
    if __name__ == "__main__":
        random_str = generate_random_string(20)
        print("随机生成的字符串:", random_str)

    def uploadImageToOssFile(self, file_path):
        """
        将本地图片文件上传到 OSS。

        :param file_path: 本地图片文件路径
        :param object_name: 上传到 OSS 后的文件名（可选，默认为本地文件名）
        :return: 返回上传后的文件 URL（如果成功），否则返回 None
        """
        try:
            file_name = self.generate_random_string(20) + "".join(Path(file_path).suffixes)
            # 如果未指定 object_name，则使用本地文件名
            object_name = f"{DeviceUtils.getInstance().get_m_did()}/{file_name}"

            # 检查文件是否存在
            if not os.path.isfile(file_path):
                print(f"文件不存在: {file_path}")
                return None

            # 上传文件到 OSS
            with open(file_path, "rb") as file_obj:
                self.bucket.put_object(object_name, file_obj)
                print(f"文件已上传到 OSS: {object_name}")

            # 生成文件的访问 URL
            file_url = f"{object_name}"
            print(f"文件访问 URL: {file_url}")
            return file_url

        except OssError as e:
            print(f"OSS 上传失败: {e}")
            return None
        except Exception as e:
            print(f"上传过程中发生错误: {e}")
            return None


if __name__ == '__main__':
    AppUtils().uploadImageToOssFile("temp.xml")
