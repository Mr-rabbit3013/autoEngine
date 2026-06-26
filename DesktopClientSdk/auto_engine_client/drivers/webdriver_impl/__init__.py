# -*- coding:utf-8 -*-
import os
import platform
import subprocess
import glob
from playwright.sync_api import sync_playwright


def get_system_browser_path(browser_type):
    """
    获取系统中浏览器的可执行文件路径。
    """
    system = platform.system().lower()
    if system == 'windows':
        base_path = os.path.expanduser(f'~\\AppData\\Local\\ms-playwright')
        pattern = f"{browser_type}"
        for item in os.listdir(base_path):
            if item.startswith(pattern):
                return os.path.join(base_path, item)
    elif system == 'darwin':  # macOS
        pattern = os.path.expanduser(f'~/Library/Caches/ms-playwright/{browser_type}-*')
        paths = glob.glob(pattern)
        return paths[0] if paths else None
    elif system == 'linux':
        pattern = os.path.expanduser(f'~/.cache/ms-playwright/{browser_type}-*')
        paths = glob.glob(pattern)
        return paths[0] if paths else None
    else:
        raise NotImplementedError(f"Unsupported platform: {system}")


def check_and_install_browser(browser_type):
    """
    检查指定浏览器是否已安装，如果未安装则进行安装。
    """
    browser_path = get_system_browser_path(browser_type)
    if not browser_path:
        print(f"{browser_type.capitalize()} not found in system path. Installing...")
        try:
            subprocess.run(['playwright', 'install', browser_type], check=True)
            print(f"{browser_type.capitalize()} installation completed.")
        except subprocess.CalledProcessError as e:
            print(f"Failed to install {browser_type}: {e}")
    else:
        print(f"{browser_type.capitalize()} is already installed at {browser_path}.")


def ensure_playwright_browsers():
    """
    确保所有必要的 Playwright 浏览器已安装。
    """
    browsers = ['chromium', 'firefox', 'webkit']
    for browser in browsers:
        check_and_install_browser(browser)


def get_browser_executable_paths():
    """
    获取已安装的 Playwright 浏览器可执行文件路径。
    """
    with sync_playwright() as p:
        paths = {
            'chromium': p.chromium.executable_path if p.chromium else None,
            'firefox': p.firefox.executable_path if p.firefox else None,
            'webkit': p.webkit.executable_path if p.webkit else None
        }
    return paths


def init_browser():
    ensure_playwright_browsers()
    paths = get_browser_executable_paths()
    for browser, path in paths.items():
        if path:
            print(f"{browser.capitalize()} executable path: {path}")
        else:
            print(f"{browser.capitalize()} executable path not found.")


if __name__ == "__main__":
    init_browser()
