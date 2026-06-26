#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2025/8/26
# @Last Modified by:  sephyioth
# @Last Modified time: 2025/8/26
# @File: wait_for_p.py
# !/usr/bin/env python
# -*- coding: utf-8 -*-
"""
wait_for_user_reversal 函数使用示例
演示如何同步等待系统回调并返回参数
"""

import time
import threading
from engine_core.engine_bridge_remote.user_reversal_control import (
    wait_for_user_reversal,
    common_user_reversal_control,
    get_user_operation_status,
    reset_user_operation,
    force_wakeup_waiting_function
)


def simulate_user_operation_delay(delay_seconds: int):
    """模拟用户操作延迟"""

    def delayed_callback():
        time.sleep(delay_seconds)
        print(f"🕐 模拟用户操作完成，延迟 {delay_seconds} 秒")
        # 模拟系统回调
        common_user_reversal_control({"action": "user_click", "data": "button_clicked"})

    # 在后台线程中执行延迟回调
    thread = threading.Thread(target=delayed_callback, daemon=True)
    thread.start()
    return thread


def example_basic_usage():
    """基本使用示例"""
    print("=== 基本使用示例 ===")

    try:
        # 启动模拟用户操作（延迟3秒）
        print("🚀 启动模拟用户操作...")
        simulate_user_operation_delay(3)

        # 同步等待用户操作
        print("⏳ 开始等待用户操作...")
        result = wait_for_user_reversal(timeout_seconds=10)

        if result:
            print(f"✅ 成功接收到用户操作: {result}")
        else:
            print("❌ 等待超时或失败")

    except TimeoutError as e:
        print(f"⏰ 等待超时: {e}")
    except Exception as e:
        print(f"❌ 发生异常: {e}")


def example_timeout_handling():
    """超时处理示例"""
    print("\n=== 超时处理示例 ===")

    try:
        # 启动模拟用户操作（延迟15秒，但超时时间只有5秒）
        print("🚀 启动模拟用户操作（延迟15秒）...")
        simulate_user_operation_delay(15)

        # 设置较短的超时时间
        print("⏳ 开始等待用户操作（超时时间5秒）...")
        result = wait_for_user_reversal(timeout_seconds=5)

        if result:
            print(f"✅ 成功接收到用户操作: {result}")
        else:
            print("❌ 等待超时或失败")

    except TimeoutError as e:
        print(f"⏰ 等待超时: {e}")
    except Exception as e:
        print(f"❌ 发生异常: {e}")


def example_status_monitoring():
    """状态监控示例"""
    print("\n=== 状态监控示例 ===")

    # 启动模拟用户操作
    print("🚀 启动模拟用户操作...")
    simulate_user_operation_delay(2)

    # 监控状态变化
    for i in range(5):
        status = get_user_operation_status()
        print(f"状态 {i + 1}: 等待中={status['is_waiting']}, "
              f"超时={status['has_timeout']}, "
              f"结果接收={status['result_received']}")

        if status['result_received']:
            print("✅ 已接收到结果")
            break

        time.sleep(1)

    # 等待完成
    try:
        result = wait_for_user_reversal(timeout_seconds=10)
        print(f"最终结果: {result}")
    except TimeoutError:
        print("等待超时")


def example_force_wakeup():
    """强制唤醒示例"""
    print("\n=== 强制唤醒示例 ===")

    # 启动一个长时间延迟的操作
    print("🚀 启动长时间延迟操作（30秒）...")
    simulate_user_operation_delay(30)

    # 等待一段时间后强制唤醒
    def force_wakeup_after_delay():
        time.sleep(3)
        print("🚨 强制唤醒等待中的函数...")
        if force_wakeup_waiting_function():
            print("✅ 强制唤醒成功")
        else:
            print("❌ 强制唤醒失败")

    # 在后台执行强制唤醒
    wakeup_thread = threading.Thread(target=force_wakeup_after_delay, daemon=True)
    wakeup_thread.start()

    # 等待操作
    try:
        print("⏳ 开始等待用户操作...")
        result = wait_for_user_reversal(timeout_seconds=10)
        print(f"结果: {result}")
    except TimeoutError:
        print("等待超时")


def example_error_handling():
    """错误处理示例"""
    print("\n=== 错误处理示例 ===")

    try:
        # 重置状态
        reset_user_operation()

        # 尝试等待（没有回调会超时）
        print("⏳ 尝试等待用户操作（无回调）...")
        result = wait_for_user_reversal(timeout_seconds=3)
        print(f"结果: {result}")

    except TimeoutError as e:
        print(f"⏰ 预期超时: {e}")
    except Exception as e:
        print(f"❌ 意外异常: {e}")


def main():
    """主函数"""
    print("🚀 wait_for_user_reversal 函数使用示例")
    print("=" * 50)

    try:
        # 运行各种示例
        example_basic_usage()
        example_timeout_handling()
        example_status_monitoring()
        example_force_wakeup()
        example_error_handling()

        print("\n✅ 所有示例执行完成")

    except KeyboardInterrupt:
        print("\n🛑 用户中断执行")
    except Exception as e:
        print(f"\n❌ 执行过程中发生错误: {e}")
    finally:
        # 清理状态
        reset_user_operation()
        print("🧹 已清理所有状态")


if __name__ == "__main__":
    main()
