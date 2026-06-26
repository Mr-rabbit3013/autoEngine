# -*- coding: utf-8 -*-
"""
app.loggers.with_trace_log_steps 装饰器的简单单元测试
"""

import unittest

from logger.log_tool import with_trace_log_steps, DEFAULT_TRACE_LOG_BASE


class TestWithTraceLogStepsSimple(unittest.TestCase):
    """验证 with_trace_log_steps 能按照约定向 kwargs 注入字段。"""

    def test_with_trace_log_steps_injects_kwargs(self):
        @with_trace_log_steps(steps_from_doc="测试打开页面", screenshot_from_doc='测试', progress=10)
        def sample_func(**kwargs):
            """
            步骤:
              1. 打开页面
              2. 点击按钮
            截图: 开
            """
            return kwargs

        result = sample_func()

        @with_trace_log_steps(steps_from_doc="测试打开页面", screenshot_from_doc='测试', issnapshot=False, progress=20)
        def sample_with_snapshot_func(**kwargs):
            """
            步骤:
              1. 打开页面
              2. 点击按钮
            截图: 开
            """
            return kwargs

        result = sample_with_snapshot_func()

        @with_trace_log_steps(steps_from_doc="测试截图case", screenshot_from_doc='测试', issnapshot=True, progress=30)
        def sample_with_snapshot_func(**kwargs):
            """
            步骤:
              1. 打开页面
              2. 点击按钮
            截图: 开
            """
            return kwargs

        result = sample_with_snapshot_func()

        # 手机（phone）场景：开启截图、指定 adb 设备 ID
        @with_trace_log_steps(
            steps_from_doc="手机截图case",
            screenshot_from_doc="手机测试",
            issnapshot=True,
            device_type="phone",
            device_id="5244154",
            progress=40,
        )
        def sample_phone_case(**kwargs):
            """
            步骤:
              1. 打开手机页面
              2. 点击按钮
            截图: 开
            """
            return kwargs

        phone_result = sample_phone_case()

        @with_trace_log_steps(steps_from_doc="测试截图case", screenshot_from_doc='测试', issnapshot=True, progress=30)
        def sample_with_exception_func(**kwargs):
            """
            步骤:
              1. 打开页面
              2. 点击按钮
            截图: 开
            """
            raise Exception("exception")

        # 这里不捕获异常，仅验证装饰器在异常路径上不会影响 kwargs 注入
        with self.assertRaises(Exception):
            sample_with_exception_func()


        # 装饰器应当注入步骤列表、截图开关和基础目录
        self.assertIn("__trace_log_steps__", result)
        self.assertIn("__screenshot_enabled__", result)
        self.assertIn("__trace_log_base_dir__", result)

        # 步骤与截图开关根据 docstring 解析
        self.assertEqual(
            result["__trace_log_steps__"],
            ["1. 打开页面", "2. 点击按钮"],
        )
        self.assertTrue(result["__screenshot_enabled__"])

        # 落盘根目录应为默认常量
        self.assertEqual(result["__trace_log_base_dir__"], DEFAULT_TRACE_LOG_BASE)


if __name__ == "__main__":
    unittest.main()
