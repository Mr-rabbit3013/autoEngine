# -*- coding:utf-8 -*-
# Time:1/20/25 PM10:00
# Author:秋田
# FileName:test_find_selector_by_ocr.py
# SoftWare:PyCharm
"""
测试 webdriver_impl.py 中的 _find_selector_by_ocr 方法
"""
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os

from auto_engine_client.drivers.webdriver_impl.webdriver_impl import EngineWebdriverClient
from auto_engine_client.execute.execute_script_mode import OcrSelectorModel, Rect


class TestFindSelectorByOcr(unittest.TestCase):
    """测试 _find_selector_by_ocr 方法"""

    def setUp(self):
        """测试前准备"""
        # 创建 EngineWebdriverClient 实例
        # 注意：由于 EngineWebdriverClient 会启动线程，我们需要 mock 相关部分
        with patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.playwright_context'):
            self.client = EngineWebdriverClient()
            # 停止线程以避免干扰
            self.client.stop_event.set()
            if self.client.thread.is_alive():
                self.client.thread.join(timeout=1)

    def tearDown(self):
        """测试后清理"""
        if hasattr(self.client, 'stop_event'):
            self.client.stop_event.set()
        if hasattr(self.client, 'thread') and self.client.thread.is_alive():
            self.client.thread.join(timeout=1)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_success(self, mock_ocr):
        """测试成功找到匹配的文本"""
        # 准备测试数据
        search_text = "登录"
        mock_ocr_results = [
            {"text": "用户登录", "rect": (100, 200, 150, 30)},  # 匹配
            {"text": "注册账号", "rect": (100, 250, 150, 30)},  # 不匹配
            {"text": "登录按钮", "rect": (100, 300, 150, 30)},  # 匹配
        ]

        # Mock OCR 处理函数
        mock_ocr.return_value = mock_ocr_results

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr(search_text)

        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 2)  # 应该找到2个匹配项

        # 验证第一个匹配项
        first_match = result[0]
        self.assertIn('text', first_match)
        self.assertIn('rect', first_match)
        self.assertEqual(first_match['text'], "用户登录")

        # 验证第二个匹配项
        second_match = result[1]
        self.assertEqual(second_match['text'], "登录按钮")

        # 验证 OCR 函数被调用
        mock_ocr.assert_called_once()
        self.assertEqual(mock_ocr.call_args[0][0], snapshot_path)

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_no_match(self, mock_ocr):
        """测试没有找到匹配的文本"""
        # 准备测试数据
        search_text = "退出"
        mock_ocr_results = [
            {"text": "用户登录", "rect": (100, 200, 150, 30)},
            {"text": "注册账号", "rect": (100, 250, 150, 30)},
        ]

        # Mock OCR 处理函数
        mock_ocr.return_value = mock_ocr_results

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr(search_text)

        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 0)  # 应该没有匹配项

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_empty_text(self, mock_ocr):
        """测试空文本输入"""
        # Mock OCR 处理函数
        mock_ocr_results = [
            {"text": "用户登录", "rect": (100, 200, 150, 30)},
        ]
        mock_ocr.return_value = mock_ocr_results

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 测试空字符串
        result = self.client._find_selector_by_ocr("")
        self.assertIsNotNone(result)
        # 空字符串会匹配所有文本（因为正则表达式是 .*.*）
        self.assertEqual(len(result), 1)

        # 测试 None
        result = self.client._find_selector_by_ocr(None)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 1)

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    def test_find_selector_by_ocr_snapshot_failed(self):
        """测试快照生成失败"""
        # Mock snapshot 方法返回 None
        self.client._snapshot = Mock(return_value=None)

        # 执行测试
        result = self.client._find_selector_by_ocr("登录")

        # 验证结果
        self.assertIsNone(result)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_exception(self, mock_ocr):
        """测试 OCR 处理抛出异常"""
        # Mock OCR 处理函数抛出异常
        mock_ocr.side_effect = Exception("OCR processing failed")

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr("登录")

        # 验证结果：异常应该被捕获并返回 None
        self.assertIsNone(result)

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_empty_ocr_results(self, mock_ocr):
        """测试 OCR 返回空结果"""
        # Mock OCR 处理函数返回空列表
        mock_ocr.return_value = []

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr("登录")

        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 0)

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_special_characters(self, mock_ocr):
        """测试包含特殊字符的搜索文本"""
        # 准备测试数据
        search_text = "登录(测试)"
        mock_ocr_results = [
            {"text": "用户登录(测试)", "rect": (100, 200, 200, 30)},  # 匹配
            {"text": "登录测试", "rect": (100, 250, 150, 30)},  # 不匹配（缺少括号）
        ]

        # Mock OCR 处理函数
        mock_ocr.return_value = mock_ocr_results

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr(search_text)

        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 1)  # 应该找到1个匹配项
        self.assertEqual(result[0]['text'], "用户登录(测试)")

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)

    @patch('auto_engine_client.drivers.webdriver_impl.webdriver_impl.process_long_image_with_rapidocr')
    def test_find_selector_by_ocr_result_format(self, mock_ocr):
        """测试返回结果的格式"""
        # 准备测试数据
        search_text = "按钮"
        mock_ocr_results = [
            {"text": "确认按钮", "rect": (100, 200, 150, 30)},
        ]

        # Mock OCR 处理函数
        mock_ocr.return_value = mock_ocr_results

        # Mock snapshot 方法
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            snapshot_path = temp_file.name
            temp_file.write(b'fake image data')

        self.client._snapshot = Mock(return_value=snapshot_path)

        # 执行测试
        result = self.client._find_selector_by_ocr(search_text)

        # 验证结果格式
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 1)

        item = result[0]
        # 验证返回的是字典（OcrSelectorModel.__dict__）
        self.assertIsInstance(item, dict)
        self.assertIn('text', item)
        self.assertIn('rect', item)

        # 验证 rect 格式（应该是 (x, y, x+w, y+h) 的元组）
        rect = item['rect']
        self.assertIsInstance(rect, tuple)
        self.assertEqual(len(rect), 4)

        # 清理临时文件
        if os.path.exists(snapshot_path):
            os.unlink(snapshot_path)


if __name__ == '__main__':
    unittest.main()

