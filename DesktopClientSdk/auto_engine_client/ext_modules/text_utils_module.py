# -*- coding:utf-8 -*-
# Time:1/25/25
# Author:秋田
# FileName:text_utils_module.py
# SoftWare:PyCharm
"""
文本工具模块
提供保存 dump 和 OCR 文字数据、压缩文本文件等功能
"""
import json
import os
import tarfile
import tempfile
import uuid
import zipfile
import base64
import io
from datetime import datetime
from typing import Optional

from auto_engine_client.api.engine_proxy import dump, find_selector_by_ocr
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.utils.dump_utils import extract_attributes


def save_dump_and_ocr_text(folder_path: str) -> Optional[str]:
    """
    保存 dump 和 OCR 的文字部分数据到文件
    
    该方法会：
    1. 调用 dump() 方法获取页面结构
    2. 提取其中的 @text 和 @desc 字段（或 @content-desc）
    3. 调用 find_selector_by_ocr("") 获取所有 OCR 文字
    4. 将两部分数据合并保存到指定文件夹，文件名随机生成
    
    :param folder_path: 保存文件的文件夹路径
    :return: 生成的文件路径（成功时），失败返回 None
    """
    try:
        # 1. 验证并创建文件夹
        if not folder_path:
            logger.error("文件夹路径不能为空")
            return None
        
        # 规范化路径（处理相对路径和绝对路径）
        folder_path = os.path.abspath(os.path.expanduser(folder_path))
        
        # 确保文件夹存在，如果不存在则创建
        try:
            os.makedirs(folder_path, mode=0o755, exist_ok=True)
        except PermissionError as e:
            logger.error(f"没有权限创建文件夹: {folder_path}, 错误: {e}")
            return None
        except OSError as e:
            logger.error(f"创建文件夹失败: {folder_path}, 错误: {e}")
            return None
        
        # 检查文件夹是否可写
        if not os.access(folder_path, os.W_OK):
            logger.error(f"文件夹没有写入权限: {folder_path}")
            return None
        
        # 2. 生成随机文件名
        random_filename = f"dump_ocr_{uuid.uuid4().hex}.json"
        file_path = os.path.join(folder_path, random_filename)
        
        # 3. 获取 dump 数据
        # dump() 方法可能返回文件路径（字符串）或直接返回数据结构（字典）
        dump_result = dump()
        if not dump_result:
            logger.warning("dump() 返回空数据")
            dump_data = {}
        elif isinstance(dump_result, str):
            # 如果返回的是文件路径，读取文件内容
            try:
                with open(dump_result, 'r', encoding='utf-8') as f:
                    dump_data = json.load(f)
            except Exception as e:
                logger.warning(f"读取 dump 文件失败: {e}")
                dump_data = {}
        elif isinstance(dump_result, (dict, list)):
            # 如果直接返回数据结构，直接使用
            dump_data = dump_result
        else:
            logger.warning(f"dump() 返回了不支持的数据类型: {type(dump_result)}")
            dump_data = {}
        
        # 4. 提取 dump 中的 text 和 desc 字段
        # 注意：dump 返回的数据中可能使用 @text 和 @desc 或 @content-desc
        keys_to_extract = ['@text', '@desc', '@content-desc', 'text', 'desc', 'content-desc']
        extracted_dump = extract_attributes(dump_data, keys_to_extract)
        
        # 5. 获取 OCR 文字数据
        ocr_results = find_selector_by_ocr("")
        ocr_texts = []
        if ocr_results:
            if isinstance(ocr_results, list):
                for ocr_item in ocr_results:
                    if isinstance(ocr_item, dict):
                        ocr_text = ocr_item.get('text', '')
                        if ocr_text:
                            ocr_texts.append(ocr_text)
                    elif hasattr(ocr_item, 'text'):
                        ocr_text = getattr(ocr_item, 'text', '')
                        if ocr_text:
                            ocr_texts.append(ocr_text)
        
        # 6. 构建保存的数据结构
        result_data = {
            "dump_text_data": extracted_dump,
            "ocr_text_data": ocr_texts
        }
        
        # 7. 保存到文件（处理文件权限）
        try:
            # 使用 'x' 模式确保文件不存在时才创建，避免覆盖
            # 如果文件已存在（极小概率），重新生成文件名
            max_retries = 5
            for attempt in range(max_retries):
                try:
                    with open(file_path, 'x', encoding='utf-8') as f:
                        json.dump(result_data, f, ensure_ascii=False, indent=2)
                    # 设置文件权限（可选，确保文件可读）
                    os.chmod(file_path, 0o644)
                    break
                except FileExistsError:
                    if attempt < max_retries - 1:
                        # 重新生成文件名
                        random_filename = f"dump_ocr_{uuid.uuid4().hex}.json"
                        file_path = os.path.join(folder_path, random_filename)
                        logger.debug(f"文件已存在，重新生成文件名: {random_filename}")
                    else:
                        raise
        except PermissionError as e:
            logger.error(f"没有权限写入文件: {file_path}, 错误: {e}")
            return None
        except OSError as e:
            logger.error(f"写入文件失败: {file_path}, 错误: {e}")
            return None
        
        logger.info(f"成功保存 dump 和 OCR 文字数据到: {file_path}")
        return file_path
        
    except Exception as e:
        logger.error(f"保存 dump 和 OCR 文字数据失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def compress_text_files_to_tar(folder_path: str) -> Optional[str]:
    """
    整合文件夹中所有文本文件为一个字符串，使用 zip 压缩，返回 base64 编码的字符串
    
    该方法会：
    1. 首先尝试使用传入的 folder_path 直接访问
    2. 如果不存在，则尝试从用户的 Downloads 目录 + folder_path 访问
    3. 遍历指定文件夹中的所有文本文件（.txt, .md, .json 等）
    4. 读取所有文件内容并合并为一个字符串
    5. 使用 zip 格式压缩
    6. 将压缩后的二进制数据转换为 base64 编码的字符串返回
    
    :param folder_path: 文件夹路径（可以是绝对路径或相对于 Downloads 目录的路径）
    :return: base64 编码的 zip 压缩字符串（str），失败返回 None
    """
    try:
        # 1. 尝试使用传入的路径
        actual_folder_path = folder_path
        if not os.path.exists(actual_folder_path):
            # 如果直接路径不存在，尝试从用户的 Downloads 目录获取
            downloads_dir = os.path.join(os.path.expanduser('~'), 'Downloads')
            actual_folder_path = os.path.join(downloads_dir, folder_path)
            logger.info(f"直接路径不存在，尝试使用 Downloads 目录: {actual_folder_path}")
        
        # 2. 验证文件夹路径
        if not os.path.exists(actual_folder_path):
            logger.error(f"文件夹不存在: {folder_path} 和 {actual_folder_path}")
            return None
        
        if not os.path.isdir(actual_folder_path):
            logger.error(f"路径不是文件夹: {actual_folder_path}")
            return None
        
        # 3. 定义文本文件扩展名
        text_extensions = {'.txt', '.md', '.json', '.py', '.js', '.html', '.css', '.xml', '.csv', '.log'}
        
        # 4. 收集所有文本文件
        text_files = []
        for root, dirs, files in os.walk(actual_folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                _, ext = os.path.splitext(file)
                if ext.lower() in text_extensions:
                    text_files.append(file_path)
        
        if not text_files:
            logger.warning(f"文件夹中没有找到文本文件: {actual_folder_path}")
            return None
        
        # 4. 读取所有文件内容并合并
        combined_text = []
        for file_path in text_files:
            try:
                # 尝试使用 UTF-8 编码
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 添加文件路径和内容
                    relative_path = os.path.relpath(file_path, actual_folder_path)
                    combined_text.append(f"=== File: {relative_path} ===\n{content}\n")
            except UnicodeDecodeError:
                # 如果 UTF-8 失败，尝试 GBK
                try:
                    with open(file_path, 'r', encoding='gbk') as f:
                        content = f.read()
                        relative_path = os.path.relpath(file_path, actual_folder_path)
                        combined_text.append(f"=== File: {relative_path} ===\n{content}\n")
                except Exception as e:
                    logger.warning(f"无法读取文件 {file_path}: {e}")
                    continue
            except Exception as e:
                logger.warning(f"读取文件失败 {file_path}: {e}")
                continue
        
        if not combined_text:
            logger.warning("没有成功读取任何文件内容")
            return None
        
        # 6. 合并所有文本
        combined_content = "\n".join(combined_text)
        
        # 7. 使用 zip 压缩
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # 将合并的文本内容添加到 zip 中
            zip_file.writestr('combined_text.txt', combined_content.encode('utf-8'))
        
        # 8. 获取压缩后的二进制数据并转换为 base64 字符串
        zip_data = zip_buffer.getvalue()
        zip_base64 = base64.b64encode(zip_data).decode('utf-8')
        
        logger.info(f"成功读取 {len(text_files)} 个文本文件，压缩后大小: {len(zip_data)} 字节，base64 长度: {len(zip_base64)} 字符")
        return zip_base64
                
    except Exception as e:
        logger.error(f"压缩文本文件失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_default_save_folder():
    """
    获取默认保存文件夹路径
    格式：用户Downloads目录/AutoAi/时间戳/文件夹
    
    :return: 默认保存文件夹路径
    """
    # 获取用户Downloads目录
    if os.name == 'nt':  # Windows
        downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
    elif os.name == 'posix':  # macOS/Linux
        downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
    else:
        downloads_path = os.path.expanduser('~')
    
    # 生成时间戳文件夹名（格式：YYYYMMDD_HHMMSS）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 构建完整路径：Downloads/AutoAi/时间戳
    save_folder = os.path.join(downloads_path, 'AutoAi', timestamp)
    
    return save_folder


if __name__ == '__main__':
    # 测试代码：参考 web_automation_api_huochepiao_test.py
    try:
        from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver
        from auto_engine_client.api.web.automator import open_url
        from auto_engine_client.api.by import By
        import time
        
        # 初始化浏览器
        logger.info("正在初始化浏览器...")
        engine_webdriver.init_webdriver()
        time.sleep(2)
        
        # 打开淘宝
        logger.info("正在打开淘宝...")
        open_url("https://www.taobao.com/")
        time.sleep(3)  # 等待页面加载
        
        # 获取默认保存文件夹
        default_folder = get_default_save_folder()
        logger.info(f"默认保存文件夹: {default_folder}")
        
        # 保存 dump 和 OCR 文字
        logger.info("正在保存 dump 和 OCR 文字数据...")
        result_path = save_dump_and_ocr_text(default_folder)
        
        if result_path:
            logger.info(f"✅ 保存成功，文件路径: {result_path}")
            print(f"✅ 保存成功，文件路径: {result_path}")
            
            # 读取保存的文件
            logger.info("正在读取保存的文件...")
            try:
                with open(result_path, 'r', encoding='utf-8') as f:
                    saved_data = json.load(f)
                
                logger.info("✅ 文件读取成功")
                print("✅ 文件读取成功")
                print(f"  - Dump 文字数据条数: {len(str(saved_data.get('dump_text_data', {})))}")
                print(f"  - OCR 文字数据条数: {len(saved_data.get('ocr_text_data', []))}")
                
                # 打印部分 OCR 文字数据（前5条）
                ocr_texts = saved_data.get('ocr_text_data', [])
                if ocr_texts:
                    print(f"  - OCR 文字示例（前5条）:")
                    for i, text in enumerate(ocr_texts[:5], 1):
                        print(f"    {i}. {text}")
                
            except Exception as e:
                logger.error(f"❌ 读取文件失败: {e}")
                print(f"❌ 读取文件失败: {e}")
        else:
            logger.error("❌ 保存失败")
            print("❌ 保存失败")
        
        # 等待一下，方便观察结果
        time.sleep(2)
        
        # 关闭浏览器
        logger.info("正在关闭浏览器...")
        engine_webdriver.stop_webdriver()
        
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        print(f"❌ 导入模块失败: {e}")
        print("请确保在正确的环境中运行此测试")
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        print(f"❌ 测试过程中发生错误: {e}")
