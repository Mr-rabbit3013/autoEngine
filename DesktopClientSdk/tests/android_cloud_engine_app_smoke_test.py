# -*- coding:utf-8 -*-
# Time:2026/3/24
# Author:AutoBeeAi
# FileName:android_cloud_engine_app_smoke_test.py
# SoftWare:PyCharm
"""
Android 本地 Appium 冒烟测试（不走网络通信）。

风格参考 web_automation_api_test.py：
- 使用本地接口直接初始化并执行；
- 不依赖 websocket/finish_script。
"""

import json
import os
import time
from pathlib import Path

from auto_engine_client.api.by import By
from auto_engine_client.api.appium.automator import (
    back,
    drag_by_points,
    dump,
    dump_tree,
    execute_shell_command,
    exists,
    find_selector_by_ocr,
    get_child,
    get_children_count,
    get_display_height,
    get_display_width,
    get_parents,
    get_page,
    get_property,
    get_text,
    home,
    init_appium,
    save_element_screenshot,
    send_keyboard,
    snapshot,
    start_app,
    stop_webdriver,
    swipe,
    swipe_by_points,
    text,
    touch_by_selector,
    wait,
)
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.appium_impl import ensure_appium_environment

APP_PKG = "com.autobee.engine.app"
APP_ACTIVITY = "com.cloud.engine.app.MainActivity"


def _load_android_sdk_env_from_local_config() -> None:
    config_path = Path(__file__).resolve().parent / "auto_engine_appium_config.json"
    if not config_path.exists():
        return
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return
    if not isinstance(data, dict):
        return
    sdk_root = data.get("android_sdk_root") or data.get("ANDROID_SDK_ROOT") or data.get("ANDROID_HOME")
    if not isinstance(sdk_root, str):
        return
    sdk_root = os.path.expanduser(sdk_root.strip())
    if not sdk_root or not os.path.isdir(sdk_root):
        return
    os.environ["ANDROID_SDK_ROOT"] = sdk_root
    os.environ["ANDROID_HOME"] = sdk_root


def smoking_test():
    """
    冒烟测试：验证 Android Appium 侧 UIA 能力。
    """

    def require_exists(selector, timeout: float, msg: str):
        if not exists(selector, timeout=timeout):
            raise RuntimeError(msg)

    time.sleep(1.5)

    # Step 1: 手势验证
    w = get_display_width()
    h = get_display_height()
    points = [
        (int(w * 0.2), int(h * 0.35)),
        (int(w * 0.8), int(h * 0.35)),
        (int(w * 0.8), int(h * 0.7)),
    ]
    drag_by_points(points, 50)
    swipe_by_points(points, 50)
    logger.info("ocr_result=%s", find_selector_by_ocr(""))

    # Step 2: 上下滑动
    x = int(w * 0.5)
    swipe((x, int(h * 0.8), x, int(h * 0.3)), 100)
    time.sleep(1)
    swipe((x, int(h * 0.3), x, int(h * 0.8)), 50)
    swipe((x, int(h * 0.8), x, int(h * 0.3)), 10)

    # Step 3: 清空日志 + 进入测试页
    touch_by_selector(By.text("清空日志"))
    require_exists(By.text_contains("UI自动化测试"), timeout=3.0, msg="Cannot find entry: UI自动化测试")
    touch_by_selector(By.text("打开测试页"))

    # Step 4: 点击测试按钮
    touch_by_selector(By.text("测试按钮"))

    # Step 5: 输入覆盖校验
    input_sel = By.res("com.autobee.engine.app:id/input")
    require_exists(input_sel, timeout=2.0, msg="Cannot find input(EditText id=input) on TestActivity")
    touch_by_selector(input_sel)
    first = f"uia_first_{int(time.time() * 1000)}"
    second = f"uia_second_{int(time.time() * 1000)}"

    text(input_sel, first, timeout=2.0)
    read1 = get_text(input_sel, timeout=2.0)
    logger.info("input_write_1 first=%s read1=%s", first, read1)

    text(input_sel, second, timeout=2.0)
    read2 = get_text(input_sel, timeout=2.0)
    logger.info("input_write_2 second=%s read2=%s", second, read2)
    if second is not None and read2 is not None and second != read2:
        logger.warning("input overwrite mismatch (second!=read2), second=%s read2=%s", second, read2)

    # Step 6: 序列按钮
    require_exists(By.text("测试序列0"), timeout=2.0, msg="Cannot find text: 测试序列0")
    touch_by_selector(By.text("测试序列0"))
    wait(By.text("测试序列1"), timeout=2.0)
    touch_by_selector(By.text("测试序列1"))

    # Step 7: 属性读取
    bounds_obj = get_property(input_sel, "bounds", timeout=2.0)
    logger.info("visibleBounds=%s", bounds_obj)

    # Step 8: 应用切换
    start_app("com.taobao.taobao", "")
    time.sleep(1.0)
    start_app(APP_PKG, APP_ACTIVITY)

    # Step 9: 回溯产物
    dump("android_app_smoke_dump.xml")
    snapshot("android_app_smoke_snapshot.png")

    # Step 10: API 覆盖 - 树结构查询
    # Appium 端 bridge 的签名：get_parents(selector)（不支持 timeout 关键字）
    # 由于前面做过应用切换，input_sel 可能在树结构查询时尚未回到可见状态。
    # 先确保 input_sel 存在，避免得到空父类列表。
    require_exists(input_sel, timeout=3.0, msg="Cannot find input for parents after app switch")
    parents = get_parents(input_sel)
    logger.info("parents_count=%s", len(parents) if parents else 0)
    if not parents:
        # 回退验证：如果 input 的 parents 仍为空，尝试对另一个稳定控件（测试按钮）取 parents。
        # 这样能区分是 selector 不存在，还是树结构 API 本身返回空。
        try:
            stable_btn = By.text("测试按钮")
            require_exists(stable_btn, timeout=2.0, msg="Cannot find stable button for parents fallback")
            parents = get_parents(stable_btn)
            logger.info("parents_count_after_fallback(test button)=%s", len(parents) if parents else 0)
        except Exception as e:
            logger.warning("parents fallback failed: %s", e)
    # Appium 端 bridge 的签名：get_children_count(selector)、get_child(selector, index)
    logger.info("children_count(测试按钮)=%s", get_children_count(By.text("测试按钮")))
    _ = get_child(By.text("测试按钮"), 0)
    tree_data = dump_tree()
    logger.info("dump_tree_type=%s", type(tree_data).__name__)

    # Step 11: API 覆盖 - shell/键盘/元素截图
    if not execute_shell_command("input keyevent 3"):
        home()
    time.sleep(0.5)
    start_app(APP_PKG, APP_ACTIVITY)
    require_exists(input_sel, timeout=3.0, msg="Cannot find input after home-resume")
    touch_by_selector(input_sel)
    send_keyboard("api_keyboard_test")
    save_element_screenshot(input_sel, "android_input_element.png", timeout=2.0)


if __name__ == "__main__":
    _load_android_sdk_env_from_local_config()
    appium_host = "127.0.0.1"
    appium_port = 4725
    ensure_appium_environment(
        host=appium_host,
        port=appium_port,
        base_path="/",
        auto_start_server=True,
        check_plugin=False,
        wait_seconds=8,
    )

    desired_caps = {
        "platformName": "Android",
        # 如需更精确，可改成手机实际 Android 版本，例如 "13"
        "platformVersion": "12",
        # 设备 ID：必须与 adb devices 输出一致
        "deviceName": "R28M701VJTJ",
        "automationName": "UiAutomator2",
        "appPackage": APP_PKG,
        "appActivity": APP_ACTIVITY,
        "noReset": True,
        "newCommandTimeout": 300,
    }

    def _ensure_target_activity(max_wait_s: float = 6.0) -> bool:
        """
        如果当前不在目标 Activity，主动拉起并轮询确认。
        """
        deadline = time.time() + max_wait_s
        while time.time() < deadline:
            current = str(get_page() or "")
            logger.info("current page/activity: %s", current)
            if APP_ACTIVITY in current:
                return True
            logger.warning("当前 activity 与预期不一致，expect=%s, actual=%s", APP_ACTIVITY, current)
            start_app(APP_PKG, APP_ACTIVITY)
            time.sleep(0.8)
        return False

    try:
        init_appium(
            remote_url=f"http://{appium_host}:{appium_port}/wd/hub",
            desired_caps=desired_caps,
        )
        time.sleep(2.0)
        if not _ensure_target_activity(max_wait_s=8.0):
            raise RuntimeError(f"无法切换到目标 Activity: {APP_ACTIVITY}")
        smoking_test()
    except Exception as e:
        print("android app smoke test failed:", e)
    finally:
        home()
        back()
        stop_webdriver()
