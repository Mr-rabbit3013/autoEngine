# -*- coding:utf-8 -*-
# Time:2025/1/07
# Author:秋田
# FileName:data_collector_module.py
# SoftWare:PyCharm
"""
数据采集模块
用于从页面节点中提取文本和描述信息，并保存为CSV格式
"""
import csv
import os
import tempfile
import platform
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Union

from auto_engine_client.cloud_engine_context import logger

# 导入 find_node_by_key 方法
# 优先使用端内的实现，如果不可用则尝试 engine_api
def _get_find_node_by_key():
    """获取 find_node_by_key 方法的实现"""
    # 尝试从端内模块导入（使用 dump_tree 和 find_dict_by_key_impl）
    try:
        from auto_engine_client.api.web.automator import dump_tree
        from auto_engine_client.drivers.webdriver_impl.automator_ext_impl import find_dict_by_key_impl
        
        def find_node_by_key_webdriver(text: str):
            """使用端内WebDriver实现查找节点"""
            dump_dict = dump_tree()
            result = find_dict_by_key_impl(dump_dict, text)
            return result if result else []
        
        return find_node_by_key_webdriver
    except ImportError:
        try:
            # 尝试使用 app automator 的实现
            from auto_engine_client.api.app.automator import dump_tree
            from auto_engine_client.drivers.automation_impl.automator_ext_impl import find_dict_by_key_impl
            
            def find_node_by_key_automator(text: str):
                """使用端内Automator实现查找节点"""
                dump_dict = dump_tree()
                result = find_dict_by_key_impl(dump_dict, text)
                return result if result else []
            
            return find_node_by_key_automator
        except ImportError:
            pass
    
    # 尝试从 engine_api 导入
    try:
        from engine_api.automator.uiautomation import find_node_by_key
        return find_node_by_key
    except ImportError:
        pass
    
    # 如果都失败，返回一个占位函数
    def find_node_by_key_placeholder(text: str):
        logger.error("无法导入 find_node_by_key 方法，请确保 engine_api 或 auto_engine_client 可用")
        return []
    
    return find_node_by_key_placeholder

find_node_by_key = _get_find_node_by_key()


def collect_node_data(parent_key: str, 
                     save_path: Optional[str] = None,
                     output_type: str = 'csv',
                     collect_attr: Optional[Dict[str, Union[str, Dict[str, str]]]] = None,
                     field_configs: Optional[List[Dict[str, Any]]] = None) -> Union[Optional[str], List[Dict[str, Any]]]:
    """
    统一的数据采集接口，根据参数自动选择对应的采集方法
    
    该方法会根据提供的参数自动判断调用哪个采集方法：
    1. 如果提供了 field_configs（列表），调用 collect_multiple_fields_to_csv（多字段采集）
    2. 如果 output_type='dict'，调用 collect_node_data_to_dict（返回字典列表）
    3. 如果提供了 collect_attr，调用 collect_node_data_to_csv（单属性采集）
    4. 否则，默认调用 collect_node_data_to_csv（基础采集）
    
    :param parent_key: 父节点的标签（如 'offer-list'）
    :param save_path: 保存CSV文件的路径（仅当 output_type='csv' 时有效），如果为None则自动生成
    :param output_type: 输出类型，'csv' 表示保存为CSV文件，'dict' 表示返回字典列表（默认：'csv'）
    :param collect_attr: 单属性采集配置，格式如下：
        {
            "attr_name": "@class",  # 要采集的属性名
            "regex_pattern": "shopName.*",  # 正则表达式
            "column_name": "店铺名称"  # CSV列名
        }
        当提供此参数时，会调用 collect_node_data_to_csv 进行单属性采集
    :param field_configs: 多字段采集配置列表，格式如下：
        [
            {
                'field_type': 'class',  # 字段类型：'class'、'attr'、'tag'、'text'、'desc'等
                'field_name': 'shopName',  # 字段名（作为CSV列名）
                'match_pattern': 'shopName.*'  # 正则表达式（可选）
            },
            {
                'field_type': 'attr',
                'field_name': 'link',
                'attr_name': '@link',
                'extract_attr_value': True  # 直接提取属性值
            }
        ]
        当提供此参数时，会调用 collect_multiple_fields_to_csv 进行多字段采集
    
    :return: 
        - 当 output_type='csv' 时，返回保存的CSV文件路径（成功时）或 None（失败时）
        - 当 output_type='dict' 时，返回提取的数据列表（List[Dict[str, Any]]）
    
    使用示例：
        # 示例1: 基础采集（保存为CSV）
        csv_path = collect_node_data('offer-list')
        
        # 示例2: 单属性采集（保存为CSV）
        csv_path = collect_node_data('offer-list', collect_attr={
            'attr_name': '@resource-id',
            'regex_pattern': '.*shopid.*',
            'column_name': '店铺ID'
        })
        
        # 示例3: 多字段采集（保存为CSV）
        csv_path = collect_node_data('offer-list', field_configs=[
            {'field_type': 'class', 'field_name': 'shopName', 'match_pattern': '.*shopName.*'},
            {'field_type': 'attr', 'field_name': 'link', 'attr_name': '@link', 'extract_attr_value': True}
        ])
        
        # 示例4: 返回字典列表（不保存文件）
        data_list = collect_node_data('offer-list', output_type='dict')
    """
    try:
        # 判断调用哪个方法
        # 1. 如果提供了 field_configs（多字段采集）
        if field_configs is not None and isinstance(field_configs, list) and len(field_configs) > 0:
            logger.info("使用多字段采集模式（collect_multiple_fields_to_csv）")
            if output_type == 'dict':
                logger.warning("多字段采集暂不支持返回字典格式，将保存为CSV文件")
            return collect_multiple_fields_to_csv(parent_key, field_configs, save_path)
        
        # 2. 如果 output_type='dict'（返回字典列表）
        if output_type == 'dict':
            logger.info("使用字典列表输出模式（collect_node_data_to_dict）")
            return collect_node_data_to_dict(parent_key)
        
        # 3. 如果提供了 collect_attr 或默认情况（单属性/基础采集）
        logger.info("使用单属性/基础采集模式（collect_node_data_to_csv）")
        return collect_node_data_to_csv(parent_key, save_path, collect_attr)
        
    except Exception as e:
        logger.error(f"统一数据采集接口调用失败: {e}")
        import traceback
        traceback.print_exc()
        if output_type == 'dict':
            return []
        else:
            return None


def collect_node_data_to_csv(parent_key: str, save_path: Optional[str] = None, 
                            collect_attr: Optional[Dict[str, Union[str, Dict[str, str]]]] = None) -> Optional[str]:
    """
    从父节点标签获取子节点数据并保存为CSV文件
    
    该方法会：
    1. 根据父节点标签（如 'offer-list'）调用 find_node_by_key 获取节点数据
    2. 遍历节点树，只保留有效的@text和@desc字段的节点
    3. 如果指定了collect_attr，则额外采集匹配正则规则的属性值
    4. 按照同一层级的tree结构组织数据
    5. 每个有效节点作为CSV的一行数据
    
    :param parent_key: 父节点的标签（如 'offer-list'）
    :param save_path: 保存CSV文件的路径，如果为None则自动生成
    :param collect_attr: 指定要采集的属性配置，格式如下：
        {
            "attr_name": "@class",  # 要采集的属性名（如@class、@resource-id等）
            "regex_pattern": "shopName.*",  # 正则表达式，匹配该属性值包含此模式的节点
            "column_name": "店铺名称"  # CSV中的列名
        }
        或者简化为字符串格式：
        {
            "attr_name": "@class",
            "regex_pattern": "shopName.*"
        }（列名默认为属性名）
    :return: 保存的CSV文件路径（成功时），失败返回 None
    """
    try:
        # 1. 获取父节点数据
        logger.info(f"正在查找父节点: {parent_key}")
        nodes = find_node_by_key(parent_key)
        
        if not nodes:
            logger.warning(f"未找到标签为 '{parent_key}' 的节点")
            return None
        
        if not isinstance(nodes, list):
            nodes = [nodes]
        
        logger.info(f"找到 {len(nodes)} 个匹配的节点")
        
        # 2. 处理collect_attr参数（如果提供）
        attr_config = None
        if collect_attr:
            attr_name = collect_attr.get('attr_name', '')
            regex_pattern = collect_attr.get('regex_pattern', '')
            attr_column_name = collect_attr.get('column_name', attr_name.replace('@', ''))
            
            if attr_name and regex_pattern:
                try:
                    attr_config = {
                        'attr_name': attr_name,
                        'regex': re.compile(regex_pattern, re.IGNORECASE) if regex_pattern else None,
                        'column_name': attr_column_name
                    }
                    logger.info(f"配置属性采集: {attr_name}, 正则: {regex_pattern}, 列名: {attr_column_name}")
                except re.error as e:
                    logger.warning(f"正则表达式错误: {e}，将忽略属性采集配置")
                    attr_config = None
        
        # 3. 遍历节点树，只保留有效的@text和@desc字段的节点，按层级组织
        # 每个有@text或@desc的节点都作为CSV的一行，不合并子节点文本
        collected_data = []
        
        def collect_valid_nodes_by_level(node: Dict[str, Any], level: int = 0, 
                                        collected_list: List[Dict] = None,
                                        parent_node: Optional[Dict] = None) -> List[Dict]:
            """
            递归遍历节点树，收集所有有有效@text或@desc的节点
            每个节点独立作为一行，不合并子节点文本
            
            :param node: 当前节点
            :param level: 当前层级（从0开始）
            :param collected_list: 收集的节点列表
            :param parent_node: 父节点
            :return: 收集的节点列表
            """
            if collected_list is None:
                collected_list = []
            
            if not isinstance(node, dict):
                return collected_list
            
            # 检查当前节点是否有有效的@text或@desc
            # 分别获取text和desc，不合并
            text = node.get('@text', '') or node.get('text', '')
            desc = node.get('@desc', '') or node.get('desc', '') or node.get('@content-desc', '') or node.get('content-desc', '')
            
            # 只保留有效的文本或描述字段（非空且去除空白后不为空）
            text = text.strip() if text else ''
            desc = desc.strip() if desc else ''
            
            # 检查是否匹配属性采集的正则规则
            matched_attr_value = None
            if attr_config:
                attr_name = attr_config['attr_name']
                attr_regex = attr_config['regex']
                
                # 获取属性值（支持@前缀和普通格式）
                attr_value = node.get(attr_name, '')
                if not attr_value and attr_name.startswith('@'):
                    # 尝试不带@前缀的格式
                    attr_value = node.get(attr_name[1:], '')
                elif not attr_value and not attr_name.startswith('@'):
                    # 尝试带@前缀的格式
                    attr_value = node.get(f'@{attr_name}', '')
                
                # 如果属性值匹配正则，记录该节点的属性值（用于后续添加到对应行）
                if attr_value and attr_regex and attr_regex.search(str(attr_value)):
                    matched_attr_value = str(attr_value)
                    # 将属性值存储到节点中，以便在构建node_data时使用
                    node['_matched_attr_value'] = matched_attr_value
                    logger.debug(f"匹配到属性节点: {attr_name}={matched_attr_value}, 层级={level}")
            
            # 只要有text或desc中的任意一个，就添加为一行（每个控件独立一行）
            # 文本内容和描述内容分别放在不同的列，不合并
            if text or desc:
                # 构建节点数据，文本内容和描述内容分别存储，不合并
                node_data = {
                    '层级': level,
                    '文本内容': text,  # 只包含当前节点的@text，不包含desc
                    '描述内容': desc,  # 只包含当前节点的@desc，不包含text
                }
                
                # 如果配置了属性采集，检查当前节点是否匹配正则
                if attr_config:
                    if '_matched_attr_value' in node:
                        # 当前节点匹配正则，添加属性值
                        node_data[attr_config['column_name']] = node['_matched_attr_value']
                    else:
                        # 当前节点不匹配，初始化为空
                        node_data[attr_config['column_name']] = ''
                
                # 保留其他有用的属性（如果存在）
                resource_id = node.get('@resource-id') or node.get('resource-id')
                if resource_id:
                    node_data['资源ID'] = resource_id
                else:
                    node_data['资源ID'] = ''
                
                tag = node.get('@tag') or node.get('tag')
                if tag:
                    node_data['标签'] = tag
                else:
                    node_data['标签'] = ''
                
                class_name = node.get('@class') or node.get('class')
                if class_name:
                    node_data['类名'] = class_name
                else:
                    node_data['类名'] = ''
                
                bounds = node.get('@bounds') or node.get('bounds')
                if bounds:
                    node_data['边界'] = bounds
                else:
                    node_data['边界'] = ''
                
                collected_list.append(node_data)
            
            # 递归处理子节点（无论当前节点是否有数据，都继续处理子节点）
            children = node.get('children', [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        collect_valid_nodes_by_level(child, level + 1, collected_list, node)
            
            return collected_list
        
        # 遍历所有匹配的节点
        for root_node_index, node in enumerate(nodes):
            if not isinstance(node, dict):
                continue
            
            # 收集该节点树下的所有有效节点
            collect_valid_nodes_by_level(node, level=0, collected_list=collected_data, parent_node=None)
        
        # 4. 如果配置了属性采集，统计匹配的节点数量（通过检查collected_data中非空的属性值）
        if attr_config:
            matched_count = sum(1 for row in collected_data 
                              if attr_config['column_name'] in row and row[attr_config['column_name']])
            if matched_count > 0:
                logger.info(f"找到 {matched_count} 个匹配正则的属性节点")
        
        # 5. 按照层级排序并添加序号
        if not collected_data:
            logger.warning("未提取到任何有效数据（所有节点的@text和@desc都为空）")
            return None
        
        # 为每个节点添加原始索引，用于保持同层级内的顺序
        for idx, row_data in enumerate(collected_data):
            row_data['_original_index'] = idx
        
        # 按层级排序（从浅到深），同层级内保持原有顺序
        collected_data.sort(key=lambda x: (x.get('层级', 0), x.get('_original_index', 0)))
        
        # 移除临时索引并添加序号
        for index, row_data in enumerate(collected_data, start=1):
            row_data.pop('_original_index', None)
            row_data['序号'] = index
        
        # 统计各层级数量
        level_counts = {}
        for row in collected_data:
            level = row.get('层级', 0)
            level_counts[level] = level_counts.get(level, 0) + 1
        
        logger.info(f"共提取到 {len(collected_data)} 条有效数据")
        for level, count in sorted(level_counts.items()):
            logger.info(f"层级 {level} 有 {count} 个有效节点")
        
        # 6. 确定保存路径
        if save_path is None:
            # 自动生成保存路径
            if platform.system() == "Linux":
                base_dir = tempfile.gettempdir()
            else:
                base_dir = os.path.expanduser("~/Downloads")
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"node_data_{parent_key}_{timestamp}.csv"
            save_path = os.path.join(base_dir, filename)
        else:
            # 确保目录存在
            dir_path = os.path.dirname(save_path)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)
        
        # 7. 保存为CSV文件
        try:
            # 定义CSV列（基础列）
            fieldnames = ['序号', '层级', '文本内容', '描述内容', '资源ID', '标签', '类名', '边界']
            
            # 如果配置了属性采集，添加对应的列（插入到描述内容之后）
            if attr_config:
                column_name = attr_config['column_name']
                if column_name not in fieldnames:
                    # 插入到描述内容之后
                    desc_index = fieldnames.index('描述内容')
                    fieldnames.insert(desc_index + 1, column_name)
            
            with open(save_path, 'w', encoding='utf-8-sig', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                
                for item in collected_data:
                    writer.writerow(item)
            
            logger.info(f"数据已成功保存到CSV文件: {save_path}")
            return save_path
            
        except Exception as e:
            logger.error(f"保存CSV文件失败: {e}")
            import traceback
            traceback.print_exc()
            return None
            
    except Exception as e:
        logger.error(f"数据采集失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def collect_node_data_to_dict(parent_key: str) -> List[Dict[str, Any]]:
    """
    从父节点标签获取子节点数据并返回字典列表（不保存文件）
    
    该方法会：
    1. 根据父节点标签（如 'offer-list'）调用 find_node_by_key 获取节点数据
    2. 找到最深层节点的父节点
    3. 提取该父节点的所有直接子节点数据
    4. 每个子节点作为一条数据
    
    :param parent_key: 父节点的标签（如 'offer-list'）
    :return: 提取的数据列表，每个元素是一个包含节点信息的字典
    """
    try:
        # 1. 获取父节点数据
        logger.info(f"正在查找父节点: {parent_key}")
        nodes = find_node_by_key(parent_key)
        
        if not nodes:
            logger.warning(f"未找到标签为 '{parent_key}' 的节点")
            return []
        
        if not isinstance(nodes, list):
            nodes = [nodes]
        
        logger.info(f"找到 {len(nodes)} 个匹配的节点")
        
        # 2. 找到最深层节点的父节点，并提取其所有子节点
        collected_data = []
        
        def find_deepest_parent_with_data(node: Dict[str, Any], current_depth: int = 0, 
                                         deepest_nodes: List[Dict] = None, 
                                         deepest_depth: List[int] = None) -> tuple:
            """递归查找最深层的有数据的节点及其父节点"""
            if deepest_nodes is None:
                deepest_nodes = []
            if deepest_depth is None:
                deepest_depth = [0]
            
            if not isinstance(node, dict):
                return deepest_nodes, deepest_depth[0]
            
            text = node.get('@text', '') or node.get('text', '')
            desc = node.get('@desc', '') or node.get('desc', '') or node.get('@content-desc', '') or node.get('content-desc', '')
            has_data = bool(text or desc)
            
            children = node.get('children', [])
            if isinstance(children, list) and len(children) > 0:
                for child in children:
                    if isinstance(child, dict):
                        find_deepest_parent_with_data(child, current_depth + 1, deepest_nodes, deepest_depth)
            else:
                if has_data:
                    if current_depth > deepest_depth[0]:
                        deepest_nodes.clear()
                        deepest_nodes.append(node)
                        deepest_depth[0] = current_depth
                    elif current_depth == deepest_depth[0]:
                        deepest_nodes.append(node)
            
            return deepest_nodes, deepest_depth[0]
        
        def find_parent_of_nodes(target_nodes: List[Dict], root_node: Dict[str, Any], 
                                parent_map: Dict = None) -> Optional[Dict[str, Any]]:
            """找到目标节点的父节点"""
            if not target_nodes:
                return None
            
            if parent_map is None:
                parent_map = {}
            
            def build_parent_map(node: Dict, parent: Optional[Dict] = None):
                if not isinstance(node, dict):
                    return
                parent_map[id(node)] = parent
                children = node.get('children', [])
                if isinstance(children, list):
                    for child in children:
                        if isinstance(child, dict):
                            build_parent_map(child, node)
            
            build_parent_map(root_node)
            
            parent_nodes = set()
            for target_node in target_nodes:
                parent = parent_map.get(id(target_node))
                if parent:
                    parent_nodes.add(id(parent))
            
            if len(parent_nodes) == 1:
                parent_id = list(parent_nodes)[0]
                for node_id, parent in parent_map.items():
                    if id(parent) == parent_id:
                        return parent
            
            if target_nodes:
                first_parent = parent_map.get(id(target_nodes[0]))
                if first_parent:
                    return first_parent
            
            return None
        
        # 遍历所有匹配的节点
        for node_index, node in enumerate(nodes):
            if not isinstance(node, dict):
                continue
            
            deepest_nodes, deepest_depth = find_deepest_parent_with_data(node)
            
            if not deepest_nodes:
                logger.warning(f"节点{node_index + 1}中未找到有数据的叶子节点")
                continue
            
            logger.info(f"节点{node_index + 1}中找到 {len(deepest_nodes)} 个最深层节点（深度: {deepest_depth}）")
            
            parent_node = find_parent_of_nodes(deepest_nodes, node)
            
            if not parent_node:
                logger.warning(f"节点{node_index + 1}中未找到最深层节点的父节点")
                parent_node = deepest_nodes[0] if deepest_nodes else None
                if not parent_node:
                    continue
            
            children = parent_node.get('children', [])
            if not isinstance(children, list) or len(children) == 0:
                logger.warning(f"节点{node_index + 1}的父节点没有子节点")
                continue
            
            logger.info(f"节点{node_index + 1}的父节点有 {len(children)} 个子节点")
            
            for child_index, child in enumerate(children):
                if not isinstance(child, dict):
                    continue
                
                text = child.get('@text', '') or child.get('text', '')
                desc = child.get('@desc', '') or child.get('desc', '') or child.get('@content-desc', '') or child.get('content-desc', '')
                
                def extract_all_texts_from_node(n: Dict[str, Any]) -> List[str]:
                    """递归提取节点及其所有后代节点的文本"""
                    texts = []
                    node_text = n.get('@text', '') or n.get('text', '')
                    node_desc = n.get('@desc', '') or n.get('desc', '') or n.get('@content-desc', '') or n.get('content-desc', '')
                    
                    if node_text:
                        texts.append(node_text.strip())
                    if node_desc:
                        texts.append(node_desc.strip())
                    
                    node_children = n.get('children', [])
                    if isinstance(node_children, list):
                        for child_node in node_children:
                            if isinstance(child_node, dict):
                                texts.extend(extract_all_texts_from_node(child_node))
                    
                    return texts
                
                all_texts = extract_all_texts_from_node(child)
                combined_text = ' | '.join([t for t in all_texts if t])
                
                child_data = {
                    '序号': len(collected_data) + 1,
                    '文本内容': combined_text,
                    '描述内容': desc.strip() if desc else '',
                    '资源ID': child.get('@resource-id', '') or child.get('resource-id', ''),
                    '标签': child.get('@tag', '') or child.get('tag', ''),
                    '类名': child.get('@class', '') or child.get('class', ''),
                    '边界': child.get('@bounds', '') or child.get('bounds', ''),
                    '父节点资源ID': parent_node.get('@resource-id', '') or parent_node.get('resource-id', ''),
                }
                collected_data.append(child_data)
        
        logger.info(f"共提取到 {len(collected_data)} 条数据")
        return collected_data
        
    except Exception as e:
        logger.error(f"数据采集失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def collect_multiple_fields_to_csv(parent_key: str, field_configs: List[Dict[str, Any]], 
                                   save_path: Optional[str] = None) -> Optional[str]:
    """
    通用的多字段采集方法，支持通过class、ID、tag、text、desc等多种方式采集数据并保存为CSV
    
    该方法会：
    1. 根据父节点标签（如 'offer-list'）调用 find_node_by_key 获取节点数据
    2. 遍历节点树，根据字段配置采集匹配的节点数据
    3. 按行组织数据，每个配置的字段作为一列
    4. 保存为CSV文件
    
    :param parent_key: 父节点的标签（如 'offer-list'）
    :param field_configs: 字段配置列表，每个配置为一个字典，支持以下格式：
        # 方式1: 通过class字段匹配采集（参考collect_multiple_class_fields_to_csv）
        {
            'field_type': 'class',           # 字段类型：'class'
            'field_name': 'shopName',        # 字段名（作为CSV列名）
            'match_pattern': 'shopName.*'    # 正则表达式，匹配class属性（可选，默认使用field_name）
        }
        
        # 方式2: 通过属性（如@resource-id）匹配采集
        {
            'field_type': 'attr',            # 字段类型：'attr'
            'field_name': '店铺ID',          # CSV列名
            'attr_name': '@resource-id',     # 属性名（如@resource-id、@id等）
            'match_pattern': '.*shopid.*'    # 正则表达式，匹配属性值（可选）
        }
        
        # 方式3: 通过tag匹配采集
        {
            'field_type': 'tag',             # 字段类型：'tag'
            'field_name': '标签名',          # CSV列名
            'match_pattern': 'div|span'      # 正则表达式，匹配tag名（可选）
        }
        
        # 方式4: 直接采集text或desc
        {
            'field_type': 'text',            # 字段类型：'text' 或 'desc'
            'field_name': '文本内容'        # CSV列名
        }
        
        # 方式5: 采集节点的@text或@desc（只要节点匹配某个条件）
        {
            'field_type': 'node_text',       # 字段类型：'node_text' 或 'node_desc'
            'field_name': '节点文本',        # CSV列名
            'filter_type': 'class',          # 过滤类型：'class'、'attr'、'tag'（可选）
            'filter_pattern': '.*item.*'     # 过滤正则表达式（可选）
        }
    
    :param save_path: 保存CSV文件的路径，如果为None则自动生成
    :return: 保存的CSV文件路径（成功时），失败返回 None
    """
    try:
        # 1. 获取父节点数据
        logger.info(f"正在查找父节点: {parent_key}")
        nodes = find_node_by_key(parent_key)
        
        if not nodes:
            logger.warning(f"未找到标签为 '{parent_key}' 的节点")
            return None
        
        if not isinstance(nodes, list):
            nodes = [nodes]
        
        logger.info(f"找到 {len(nodes)} 个匹配的节点")
        
        # 2. 解析字段配置
        field_config_map = {}
        for config in field_configs:
            field_type = config.get('field_type', '').lower()
            field_name = config.get('field_name', '')
            
            if not field_type or not field_name:
                logger.warning(f"字段配置缺少field_type或field_name，将跳过: {config}")
                continue
            
            # 构建匹配模式
            match_pattern = config.get('match_pattern', '')
            if not match_pattern and field_type in ['class', 'tag']:
                # 如果是class或tag类型但没有指定模式，使用field_name作为默认模式
                match_pattern = f'.*{field_name}.*'
            
            field_config_map[field_name] = {
                'field_type': field_type,
                'field_name': field_name,
                'match_pattern': match_pattern,
                'attr_name': config.get('attr_name', ''),  # 仅用于attr类型
                'filter_type': config.get('filter_type', ''),  # 仅用于node_text/node_desc类型
                'filter_pattern': config.get('filter_pattern', ''),  # 仅用于node_text/node_desc类型
                'regex': None
            }
            
            # 编译正则表达式
            if match_pattern:
                try:
                    field_config_map[field_name]['regex'] = re.compile(match_pattern, re.IGNORECASE)
                    logger.info(f"配置字段采集: {field_name} (类型: {field_type}, 模式: {match_pattern})")
                except re.error as e:
                    logger.warning(f"正则表达式错误: {e}，将忽略字段 {field_name}")
                    continue
            
            # 编译过滤正则表达式
            if field_type in ['node_text', 'node_desc'] and config.get('filter_pattern'):
                try:
                    field_config_map[field_name]['filter_regex'] = re.compile(config['filter_pattern'], re.IGNORECASE)
                except re.error as e:
                    logger.warning(f"过滤正则表达式错误: {e}，字段 {field_name} 将不使用过滤")
                    field_config_map[field_name]['filter_regex'] = None
            else:
                field_config_map[field_name]['filter_regex'] = None
        
        if not field_config_map:
            logger.warning("没有有效的字段配置")
            return None
        
        # 3. 收集所有匹配的节点数据
        field_data_map = {field_name: [] for field_name in field_config_map.keys()}
        
        def collect_nodes_by_config(node: Dict[str, Any], level: int = 0):
            """递归遍历节点树，根据配置收集匹配的节点"""
            if not isinstance(node, dict):
                return
            
            # 获取节点的各种属性
            class_value = node.get('@class', '') or node.get('class', '')
            tag_value = node.get('@tag', '') or node.get('tag', '')
            text_value = node.get('@text', '') or node.get('text', '')
            desc_value = node.get('@desc', '') or node.get('desc', '') or node.get('@content-desc', '') or node.get('content-desc', '')
            text_value = text_value.strip() if text_value else ''
            desc_value = desc_value.strip() if desc_value else ''
            
            # 遍历每个字段配置，检查是否匹配
            for field_name, config in field_config_map.items():
                field_type = config['field_type']
                regex = config.get('regex')
                
                matched = False
                extract_value = None
                
                if field_type == 'class':
                    # 通过class匹配
                    if class_value and regex and regex.search(class_value):
                        matched = True
                        extract_value = text_value if text_value else desc_value
                
                elif field_type == 'attr':
                    # 通过属性匹配
                    attr_name = config.get('attr_name', '')
                    extract_attr_value = config.get('extract_attr_value', False)  # 是否直接提取属性值
                    if attr_name:
                        attr_value = node.get(attr_name, '')
                        if not attr_value and attr_name.startswith('@'):
                            attr_value = node.get(attr_name[1:], '')
                        elif not attr_value and not attr_name.startswith('@'):
                            attr_value = node.get(f'@{attr_name}', '')
                        
                        if attr_value:
                            if not regex or regex.search(str(attr_value)):
                                matched = True
                                # 如果指定了extract_attr_value，直接提取属性值；否则提取文本内容
                                if extract_attr_value:
                                    extract_value = str(attr_value)
                                else:
                                    extract_value = text_value if text_value else desc_value
                
                elif field_type == 'tag':
                    # 通过tag匹配
                    if tag_value and (not regex or regex.search(tag_value)):
                        matched = True
                        extract_value = text_value if text_value else desc_value
                
                elif field_type == 'text':
                    # 直接采集text（所有节点）
                    matched = True
                    extract_value = text_value
                
                elif field_type == 'desc':
                    # 直接采集desc（所有节点）
                    matched = True
                    extract_value = desc_value
                
                elif field_type in ['node_text', 'node_desc']:
                    # 采集节点的text或desc，但需要满足过滤条件
                    filter_type = config.get('filter_type', '').lower()
                    filter_regex = config.get('filter_regex')
                    
                    should_extract = False
                    if not filter_type or not filter_regex:
                        # 如果没有过滤条件，直接提取
                        should_extract = True
                    else:
                        # 检查过滤条件
                        if filter_type == 'class' and class_value:
                            should_extract = filter_regex.search(class_value) is not None
                        elif filter_type == 'tag' and tag_value:
                            should_extract = filter_regex.search(tag_value) is not None
                        elif filter_type == 'attr':
                            attr_name = config.get('attr_name', '')
                            if attr_name:
                                attr_value = node.get(attr_name, '')
                                if not attr_value and attr_name.startswith('@'):
                                    attr_value = node.get(attr_name[1:], '')
                                if attr_value:
                                    should_extract = filter_regex.search(str(attr_value)) is not None
                    
                    if should_extract:
                        matched = True
                        extract_value = text_value if field_type == 'node_text' else desc_value
                
                # 如果匹配，保存数据
                if matched and extract_value is not None:
                    field_data_map[field_name].append({
                        'value': extract_value,
                        'text': text_value,
                        'desc': desc_value,
                        'class': class_value,
                        'tag': tag_value,
                        'resource_id': node.get('@resource-id', '') or node.get('resource-id', ''),
                        'bounds': node.get('@bounds', '') or node.get('bounds', ''),
                        'level': level
                    })
                    logger.debug(f"匹配到字段节点: {field_name}={extract_value}")
            
            # 递归处理子节点
            children = node.get('children', [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        collect_nodes_by_config(child, level + 1)
        
        # 遍历所有匹配的节点
        for node in nodes:
            collect_nodes_by_config(node)
        
        # 4. 统计每个字段匹配的数量
        for field_name in field_config_map.keys():
            count = len(field_data_map[field_name])
            logger.info(f"找到 {count} 个匹配 '{field_name}' 的节点")
        
        # 5. 组织数据：找到最大的数据长度，然后按行组织
        max_rows = max([len(field_data_map[field_name]) for field_name in field_config_map.keys()] + [0])
        
        if max_rows == 0:
            logger.warning("未找到任何匹配的数据")
            return None
        
        # 按行组织数据
        collected_data = []
        for row_idx in range(max_rows):
            row_data = {'序号': row_idx + 1}
            
            # 为每个字段添加对应的列
            for field_name in field_config_map.keys():
                field_data_list = field_data_map[field_name]
                if row_idx < len(field_data_list):
                    data_item = field_data_list[row_idx]
                    row_data[field_name] = data_item['value']
                else:
                    row_data[field_name] = ''
            
            collected_data.append(row_data)
        
        # 6. 确定保存路径
        if save_path is None:
            if platform.system() == "Linux":
                base_dir = tempfile.gettempdir()
            else:
                base_dir = os.path.expanduser("~/Downloads")
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"multiple_fields_{parent_key}_{timestamp}.csv"
            save_path = os.path.join(base_dir, filename)
        else:
            dir_path = os.path.dirname(save_path)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)
        
        # 7. 保存为CSV文件
        fieldnames = ['序号'] + list(field_config_map.keys())
        with open(save_path, 'w', encoding='utf-8-sig', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(collected_data)
        
        logger.info(f"数据已成功保存到CSV文件: {save_path}")
        logger.info(f"共保存 {len(collected_data)} 行数据")
        return save_path
        
    except Exception as e:
        logger.error(f"采集多个字段数据失败: {e}")
        import traceback
        traceback.print_exc()
        return None
