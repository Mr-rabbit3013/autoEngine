# -*- coding:utf-8 -*-
# Time:4/10/25 AM11:27
# Author:秋田
# FileName:click_event_type.py
# SoftWare:PyCharm
from enum import Enum


class ClickEvent(Enum):
    """定义鼠标事件类型的枚举类"""
    CLICK = "left_click"  # 左键单击
    RIGHT_CLICK = "right_click"  # 右键单击
    MIDDLE_CLICK = "middle_click"  # 中键单击
    DOUBLE_CLICK = "double_click"  # 左键双击

    @classmethod
    def get_event_description(cls, event):
        """获取事件描述信息"""
        descriptions = {
            cls.CLICK: "鼠标左键单击事件",
            cls.RIGHT_CLICK: "鼠标右键单击事件",
            cls.MIDDLE_CLICK: "鼠标中键单击事件",
            cls.DOUBLE_CLICK: "鼠标左键双击事件",
        }
        return descriptions.get(event, "未知事件类型")
