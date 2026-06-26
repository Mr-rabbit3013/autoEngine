# -*- coding:utf-8 -*-
# Time:2/25/25 PM2:50
# Author:秋田
# FileName:pyperclip_model.py
# SoftWare:PyCharm
import pyperclip
import json


class ClipboardHandler:
    """
    一个用于操作剪贴板的工具类。
    提供复制、粘贴和解析剪贴板内容的功能。
    """

    @staticmethod
    def copyMessage(text):
        """
        将文本复制到剪贴板。

        :param text: 要复制的文本
        """
        try:
            pyperclip.copy(text)
            print("已复制到剪贴板:", text)
        except Exception as e:
            print(f"复制到剪贴板失败: {e}")

    @staticmethod
    def getClipboardText():
        """
        从剪贴板获取内容。

        :return: 剪贴板中的文本内容（字符串格式）
        """
        try:
            clipboard_content = pyperclip.paste()
            print("从剪贴板获取的内容:", clipboard_content)
            return clipboard_content
        except Exception as e:
            print(f"从剪贴板获取内容失败: {e}")
            return None

    @staticmethod
    def parse_clipboard_as_json():
        """
        尝试将剪贴板内容解析为 JSON 格式。

        :return: 解析后的 JSON 数据（字典或列表），如果解析失败则返回 None
        """
        try:
            clipboard_content = ClipboardHandler.getClipboardText()
            if clipboard_content:
                parsed_data = json.loads(clipboard_content)
                print("解析的 JSON 数据:", parsed_data)
                return parsed_data
            else:
                print("剪贴板内容为空，无法解析为 JSON")
                return None
        except json.JSONDecodeError as e:
            print(f"JSON 解析失败: {e}")
            return None
        except Exception as e:
            print(f"解析剪贴板内容失败: {e}")
            return None


if __name__ == "__main__":
    # 复制文本到剪贴板
    ClipboardHandler.copyMessage("Hello, World!")

    # 从剪贴板获取内容
    clipboard_content = ClipboardHandler.getClipboardText()
    if clipboard_content:
        print("粘贴板内容:", clipboard_content)
