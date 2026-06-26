# -*- coding:utf-8 -*-
# Time:2025/1/07
# Author:秋田
# FileName:web_automation_api_1688_upload_test.py
# SoftWare:PyCharm
"""
1688图搜产品并采集页面数据测试用例（端内版本）

功能说明：
1. 打开1688网站
2. 点击图片搜索控件
3. 上传图片文件进行图搜
4. 点击搜索按钮
5. 等待搜索结果加载
6. 采集offer-list节点的数据并保存为CSV文件
"""
import os
import time

from auto_engine_client.api.web.automator import *
from auto_engine_client.api.by import By
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.ext_modules.data_collector_module import collect_node_data_to_csv, collect_multiple_fields_to_csv
from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver


def test_1688_image_search():
    """
    1688图搜产品测试用例
    """
    try:
        # 1. 打开1688网站
        logger.info("正在打开1688网站...")
        open_url("https://www.1688.com")
        time.sleep(3)
        
        # 2. 点击图片搜索控件
        logger.info("正在点击图片搜索控件...")
        # 尝试多种方式定位图片搜索控件
        if exists(By.res('img-search-upload'), timeout=10):
            logger.info("已点击图片搜索控件（通过ID定位）")
        elif exists(By.xpath('//div[@id="img-search-upload"]'), timeout=5):
            logger.info("已点击图片搜索控件（通过xpath定位）")
        elif exists(By.xpath('//div[contains(@class, "img-search")]'), timeout=5):
            logger.info("已点击图片搜索控件（通过class定位）")
        else:
            logger.error("无法找到图片搜索控件")
            return False
        
        time.sleep(2)  # 等待上传对话框出现
        
        # 3. 上传图片文件
        logger.info("正在上传图片文件...")
        # 获取图片文件的绝对路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        image_path = os.path.join(current_dir, 'taobao_logo_screenshot.png')
        
        if not os.path.exists(image_path):
            logger.error(f"图片文件不存在: {image_path}")
            return False
        
        logger.info(f"使用图片文件: {image_path}")
        
        # 查找文件上传控件并上传
        file_input_selectors = [
            By.xpath('//input[@type="file"]'),
            By.xpath('//input[contains(@class, "file")]'),
            By.res('file-upload'),
        ]
        
        upload_success = False
        for selector in file_input_selectors:
            try:
                if exists(selector, timeout=5):
                    logger.info(f"找到文件上传控件: {selector}")
                    result = upload_files(selector, image_path, timeout=15)
                    if result:
                        logger.info("文件上传成功")
                        upload_success = True
                        time.sleep(3)  # 等待图片上传完成
                        break
                    else:
                        logger.warning(f"使用选择器 {selector} 上传失败，尝试下一个...")
            except Exception as e:
                logger.warning(f"使用选择器 {selector} 上传时出错: {e}")
                continue
        
        if not upload_success:
            logger.error("所有文件上传方式都失败了")
            return False
        
        # 4. 点击搜索按钮
        logger.info("正在点击搜索按钮...")
        search_selectors = [
            By.text('搜索图片'),
            By.text('搜索'),
            By.xpath('//button[contains(text(), "搜索")]'),
            By.xpath('//button[contains(text(), "搜索图片")]'),
        ]
        
        search_clicked = False
        for selector in search_selectors:
            try:
                if exists(selector, timeout=5):
                    logger.info(f"找到搜索按钮: {selector}")
                    touch_by_selector(selector)
                    logger.info("已点击搜索按钮")
                    search_clicked = True
                    break
            except Exception as e:
                logger.warning(f"使用选择器 {selector} 点击搜索按钮时出错: {e}")
                continue
        
        if not search_clicked:
            logger.warning("未找到搜索按钮，可能已经自动搜索，继续执行...")
        
        # 5. 等待搜索结果加载
        logger.info("等待搜索结果加载...")
        time.sleep(5)  # 等待页面加载
        
        # 尝试等待商品列表出现
        try:
            # 等待offer-list出现
            if exists(By.res('offer-list'), timeout=15):
                logger.info("搜索结果已加载，找到offer-list节点")
            else:
                logger.warning("未找到offer-list节点，可能页面结构不同，继续执行...")
        except Exception as e:
            logger.warning(f"等待搜索结果超时: {e}")
        
        # 6. 采集offer-list节点的数据并保存为CSV
        logger.info("正在采集offer-list节点的数据...")
        try:
            # 配置shopid属性采集：采集@resource-id或@id属性中包含shopid的节点
            collect_attr_config = {
                'attr_name': '@resource-id',  # 属性名
                'regex_pattern': '.*shopid.*',  # 正则表达式：匹配包含shopid的属性值（不区分大小写）
                'column_name': '店铺ID'  # CSV中的列名
            }
            
            csv_path = collect_node_data_to_csv(
                parent_key='offer-list',
                collect_attr=collect_attr_config
            )
            if csv_path:
                logger.info(f"数据已成功保存到CSV文件: {csv_path}")
            else:
                logger.error("店铺ID数据采集失败")
                return False
            
            # 7. 采集class包含shopName、price和year的节点数据并保存为CSV
            logger.info("正在采集class字段数据（shopName、price、year）...")
            try:
                # 配置字段采集：通过class属性匹配和link链接
                field_configs = [
                    {
                        'field_type': 'class',
                        'field_name': 'shopName',
                        'match_pattern': '.*shopName.*'
                    },
                    {
                        'field_type': 'class',
                        'field_name': 'price',
                        'match_pattern': '.*price.*'
                    },
                    {
                        'field_type': 'class',
                        'field_name': 'year',
                        'match_pattern': '.*year.*'
                    },
                    {
                        'field_type': 'attr',
                        'field_name': 'link',
                        'attr_name': '@link',
                        'extract_attr_value': True  # 直接提取属性值（link链接），而不是节点的文本内容
                        # 不设置match_pattern，采集所有有link的节点
                    }
                ]
                class_csv_path = collect_multiple_fields_to_csv(
                    parent_key='offer-list',
                    field_configs=field_configs
                )
                if class_csv_path:
                    logger.info(f"class字段数据已成功保存到CSV文件: {class_csv_path}")
                    return True
                else:
                    logger.error("class字段数据采集失败")
                    return False
            except Exception as e:
                logger.error(f"class字段数据采集异常: {e}")
                import traceback
                traceback.print_exc()
                return False
        except Exception as e:
            logger.error(f"数据采集异常: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        logger.error(f"测试执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    # 初始化WebDriver
    engine_webdriver.init_webdriver()
    
    try:
        # 执行测试
        result = test_1688_image_search()
        
        if result:
            logger.info("测试执行成功")
        else:
            logger.error("测试执行失败")
    except Exception as e:
        logger.error(f"测试执行异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 可选：关闭WebDriver（如果需要）
        # engine_webdriver.stop_webdriver()
        pass
