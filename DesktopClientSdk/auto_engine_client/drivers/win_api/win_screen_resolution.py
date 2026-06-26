# -*- coding:utf-8 -*-
# Time:4/17/25 AM11:48
# Author:秋田
# FileName:win_screen_resolution.py
# SoftWare:PyCharm
import re
import time

import win32api
import win32con
import win32gui


class WinConfig():
    keyword = ''


win_config = WinConfig()


def __restore_window(window_title):
    """
    将指定窗口从最大化状态恢复为非最大化状态。

    :param window_title: 窗口的标题
    """
    # 获取窗口句柄
    hwnd = win32gui.FindWindow(None, window_title)
    if not hwnd:
        print(f"未找到标题为 '{window_title}' 的窗口")
        return

    # 恢复窗口到正常状态
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    # 确保窗口可见
    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

    print(f"已将窗口 '{window_title}' 恢复为非最大化状态")


def __get_screen_resolution():
    """
    获取屏幕分辨率。
    """
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    return width, height


def __set_window_position(hwnd, x, y, width, height):
    """
    设置窗口的位置和大小。

    :param hwnd: 窗口句柄
    :param x: 窗口左上角的 x 坐标
    :param y: 窗口左上角的 y 坐标
    :param width: 窗口宽度
    :param height: 窗口高度
    """
    win32gui.SetWindowPos(
        hwnd,
        win32con.HWND_TOP,  # 置顶窗口
        x, y,  # 窗口位置
        width, height,  # 窗口大小
        win32con.SWP_SHOWWINDOW  # 显示窗口
    )


def __split_screen(hwnd_left, hwnd_right):
    """
    将两个窗口分屏显示，各占一半屏幕。

    :param hwnd_left: 左侧窗口的句柄
    :param hwnd_right: 右侧窗口的句柄
    """
    # 获取屏幕分辨率
    screen_width, screen_height = __get_screen_resolution()

    # 设置左侧窗口的位置和大小
    __set_window_position(hwnd_left, 0, 0, screen_width // 2 + 10, screen_height)

    # 设置右侧窗口的位置和大小
    __set_window_position(hwnd_right, screen_width // 2, 0, screen_width // 2, screen_height)


def enum_windows_callback(hwnd, keyword_results):
    """
    枚举窗口的回调函数。

    :param hwnd: 窗口句柄
    :param keyword_results: 存储包含关键字的窗口信息的列表
    """
    keyword = win_config.keyword
    # 获取窗口标题
    window_text = win32gui.GetWindowText(hwnd)

    app_name = re.sub(r'[\u200B\u200C\u200D\uFEFF]', '', window_text)

    if app_name and keyword in app_name:  # 检查标题是否包含关键字
        keyword_results.append((hwnd, window_text))


def find_windows_by_keyword(keyword):
    """
    查找标题包含指定关键字的所有窗口。

    :param keyword: 要匹配的关键字
    :return: 包含窗口句柄和标题的列表
    """
    keyword_results = []
    win_config.keyword = keyword
    # 枚举所有顶级窗口
    win32gui.EnumWindows(enum_windows_callback, keyword_results)
    if len(keyword_results) > 0:
        return keyword_results[-1][1]
    else:
        return None


def split_window_app_window(window_left_app: str, window_right_app: str):
    window_left_app_title = find_windows_by_keyword(keyword=window_left_app)

    window_right_app_title = find_windows_by_keyword(keyword=window_right_app)

    __restore_window(window_left_app_title)

    # 获取窗口句柄
    hwnd_left = win32gui.FindWindow(None, window_left_app_title)
    hwnd_right = win32gui.FindWindow(None, window_right_app_title)

    if hwnd_left and hwnd_right:
        __split_screen(hwnd_left, hwnd_right)
        print("分屏成功！")
        return True
    else:
        print("未找到指定窗口，请检查窗口标题是否正确。")
        return False


def maximize_window(window_title):
    """
    将指定窗口最大化。

    :param window_title: 窗口的标题
    """
    window_left_app_title = find_windows_by_keyword(keyword=window_title)

    # 获取窗口句柄
    hwnd = win32gui.FindWindow(None, window_left_app_title)
    if not hwnd:
        print(f"未找到标题为 '{window_title}' 的窗口")
        return

    # 最大化窗口
    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)

    # 确保窗口可见
    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

    print(f"已将窗口 '{window_title}' 最大化")


# 示例：找到两个窗口并分屏
if __name__ == "__main__":
    # 替换为你的窗口标题
    window_title_left = "Microsoft​ Edge"  # 左侧窗口标题
    window_title_right = "Google Chrome"  # 右侧窗口标题

    if split_window_app_window(window_title_left, window_title_right):
        print('分屏成功')
    else:
        print('未分屏')

    time.sleep(10)
    maximize_window(window_title_left)
