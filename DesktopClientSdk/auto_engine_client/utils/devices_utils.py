# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:47
# Author:秋田
# FileName:devices_utils.py
# SoftWare:PyCharm
import hashlib
import platform
import socket


class DeviceUtils:
    _instance = None

    @staticmethod
    def getInstance():
        if DeviceUtils._instance is None:
            DeviceUtils._instance = DeviceUtils()
        return DeviceUtils._instance

    def get_screen_height(self):
        try:
            from PIL import ImageGrab
            screen = ImageGrab.grab()
            screen_width, screen_height = screen.size
            # 获取屏幕高度
            return screen_height
        except BaseException as e:
            print(e)

    def get_screen_width(self):
        try:
            from PIL import ImageGrab
            screen = ImageGrab.grab()
            screen_width, screen_height = screen.size
            return screen_width
        except BaseException as e:
            print(e)

    def get_m_did(self):
        # 模拟获取设备ID
        hostname = socket.gethostname()
        os_version = platform.platform()
        mac_address = self.get_mac_address()
        unique_info = f"{hostname}{os_version}{mac_address}"
        hash_object = hashlib.sha256(unique_info.encode())
        device_id = hash_object.hexdigest()
        return device_id[0:10]

    def get_mac_address(self):
        # 获取MAC地址
        import uuid
        mac_addr = ':'.join(['{:02x}'.format((uuid.getnode() >> elements) & 0xff)
                             for elements in range(0, 2 * 6, 2)][::-1])
        return mac_addr

    def get_imei(self):
        # 模拟获取IMEI
        return "123456789012345"

    def get_imsi(self):
        # 模拟获取IMSI
        return "123456789012345"

    def get_m_mobile_brand(self):
        # 模拟获取网络类型
        return "WiFi"

    def get_os_version(self):
        # 获取操作系统版本
        return platform.platform()

    def get_net_ip(self):
        # 获取IP地址
        try:
            hostname = socket.gethostname()
            ip_address = socket.gethostbyname(hostname)
            return ip_address
        except Exception as e:
            print(f"Error getting IP address: {e}")
            return "Unknown"


if __name__ == "__main__":
    # 获取单例实例
    device_utils = DeviceUtils.getInstance()

    # 打印各种属性
    print(f"Screen Height: {device_utils.get_screen_height()}")
    print(f"Screen Width: {device_utils.get_screen_width()}")
    print(f"Device ID: {device_utils.get_m_did()}")
    print(f"IMEI: {device_utils.get_imei()}")
    print(f"IMSI: {device_utils.get_imsi()}")
    print(f"Network Type: {device_utils.get_m_mobile_brand()}")
    print(f"OS Version: {device_utils.get_os_version()}")
    print(f"IP Address: {device_utils.get_net_ip()}")
