# -*- coding:utf-8 -*-
# Time:1/24/25 PM1:49
# Author:秋田
# FileName:text_utils.py
# SoftWare:PyCharm
class TextUtils:
    @staticmethod
    def isEmpty(text: str) -> bool:
        """
        检查字符串是否为空或仅包含空白字符。

        :param text: 要检查的字符串
        :return: 如果字符串为空或仅包含空白字符，则返回 True；否则返回 False
        """
        return not text or text.isspace()


# 示例使用
if __name__ == "__main__":
    print(TextUtils.isEmpty(""))  # True
    print(TextUtils.isEmpty("   "))  # True
    print(TextUtils.isEmpty("Hello, World!"))  # False
