# -*- coding:utf-8 -*-
# Time:2023/5/31 14:18
# Author:秋田
# FileName:rect.py
# SoftWare:PyCharm
import json


class Rect(object):
    def __init__(self, rect=None):
        json_rect = {}
        if isinstance(rect, str):
            json_rect = json.loads(json_rect)
        if isinstance(rect, dict):
            json_rect = rect
        if isinstance(rect, tuple):
            self.left = rect[0]
            self.top = rect[1]
            self.right = rect[2]
            self.bottom = rect[3]
            return
        self.left = int(json_rect.get('left', 0))
        self.right = int(json_rect.get('right', 0))
        self.top = int(json_rect.get('top', 0))
        self.bottom = int(json_rect.get('bottom', 0))

    def center_x(self):
        return int((self.left + self.right) / 2)

    def center_y(self):
        return int((self.bottom + self.top) / 2)

    def get_touch_location(self):
        return self.center_x(), self.center_y()

    def toString(self):
        return self.__dict__

    @staticmethod
    def bounds_to_rect(bounds):
        """
        将 bounds 转换为 Rect 对象
        
        支持多种格式：
        1. 字符串格式: "[0,0][100,100]" 或 "[0,0,100,100]"
        2. 元组格式: (left, top, right, bottom)
        3. 列表格式: [left, top, right, bottom]
        
        :param bounds: bounds 字符串、元组或列表
        :return: Rect 对象，如果格式不正确则返回 None
        """
        # 处理元组格式
        if isinstance(bounds, tuple):
            if len(bounds) >= 4:
                rect = Rect()
                rect.left = int(bounds[0])
                rect.top = int(bounds[1])
                rect.right = int(bounds[2])
                rect.bottom = int(bounds[3])
                return rect
            else:
                return None
        
        # 处理列表格式
        if isinstance(bounds, list):
            if len(bounds) >= 4:
                rect = Rect()
                rect.left = int(bounds[0])
                rect.top = int(bounds[1])
                rect.right = int(bounds[2])
                rect.bottom = int(bounds[3])
                return rect
            else:
                return None
        
        # 处理字符串格式（原有逻辑）
        if isinstance(bounds, str):
            bounds = bounds.replace('[', '').replace(']', ',').split(',')
            if len(bounds) > 4:
                rect = Rect()
                rect.left = int(bounds[0])
                rect.top = int(bounds[1])
                rect.right = int(bounds[2])
                rect.bottom = int(bounds[3])
                return rect
            else:
                return None
        
        # 其他格式不支持
        return None
