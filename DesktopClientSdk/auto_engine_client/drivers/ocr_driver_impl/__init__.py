# -*- coding:utf-8 -*-
# Time:4/3/25 AM10:51
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from concurrent.futures import ThreadPoolExecutor, as_completed

import cv2
from rapidocr_onnxruntime import RapidOCR

# ---- 模块级 RapidOCR 单例（懒加载，只初始化一次） ----
# RapidOCR 内部加载 ONNX 模型文件，每次 new 都会重新加载，非常耗 CPU 和内存。
# 改为模块级单例后，进程生命周期内只初始化一次，后续调用直接复用。
_rapidocr_instance = None
_rapidocr_lock = None  # 延迟创建，避免 import 时就分配 threading.Lock


def _get_rapidocr() -> RapidOCR:
    """获取 RapidOCR 单例实例（线程安全，懒加载）"""
    global _rapidocr_instance, _rapidocr_lock
    if _rapidocr_lock is None:
        import threading
        _rapidocr_lock = threading.Lock()
    if _rapidocr_instance is None:
        with _rapidocr_lock:
            # double-check：锁内再判一次，避免多线程重复初始化
            if _rapidocr_instance is None:
                _rapidocr_instance = RapidOCR()
    return _rapidocr_instance


def process_long_image_with_rapidocr(image_path, chunk_height=1024, overlap=50, max_workers=10):
    """
    使用 RapidOCR 处理长图片，确保识别完全
    :param image_path: 长图片路径
    :param chunk_height: 每个小块的高度（默认 1024）
    :param overlap: 小块之间的重叠高度（默认 50）
    :param max_workers: 并发线程数（默认 10）
    :return: 包含 OCR 结果的数组，每个结果是一个字典 {"text": str, "rect": {"x": int, "y": int, "width": int, "height": int}}
    """
    # 复用模块级单例，避免每次调用都重新加载 ONNX 模型
    ocr = _get_rapidocr()

    # 加载图片
    image_np = cv2.imread(image_path)
    if image_np is None:
        raise ValueError("无法加载图片，请检查路径是否正确")

    # 获取图片尺寸
    height, width = image_np.shape[:2]

    # 分块处理
    chunks = []
    for y in range(0, height, chunk_height - overlap):
        # 截取一个小块
        chunk = image_np[y:y + chunk_height, 0:width]
        chunks.append((chunk, y))  # 保存小块及其起始 Y 坐标

    # 定义线程池处理函数
    def process_chunk(chunk, start_y):
        try:
            result = ocr(chunk)
            # 检查 OCR 结果是否为 None 或格式不正确
            if result is None:
                return []
            if not isinstance(result, (list, tuple)) or len(result) == 0:
                return []
            if result[0] is None:
                return []
            return process_ocr_result(result, start_y)
        except Exception as e:
            print(f"处理小块时发生错误：{e}")
            return []

    # 使用线程池并发处理 OCR
    all_results = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(process_chunk, chunk, start_y)
            for chunk, start_y in chunks
        ]

        # 等待所有任务完成并收集结果
        for future in as_completed(futures):
            all_results.extend(future.result())

    # 过滤重复边界框
    filtered_results = filter_duplicate_boxes(all_results)

    return filtered_results


def process_ocr_result(ocr_result, start_y):
    """
    处理单个小块的 OCR 结果，转换为标准化格式
    :param ocr_result: 单个小块的 OCR 结果
    :param start_y: 当前小块的起始 Y 坐标
    :return: 标准化后的 OCR 结果列表
    """
    processed_results = []
    
    # 验证输入参数
    if ocr_result is None:
        return processed_results
    if not isinstance(ocr_result, (list, tuple)) or len(ocr_result) == 0:
        return processed_results
    if ocr_result[0] is None:
        return processed_results
    
    try:
        for line in ocr_result[0]:
            # 验证 line 格式
            if not isinstance(line, (list, tuple)) or len(line) < 2:
                continue
            
            try:
                box = line[0]  # 文字区域的边界框坐标
                text = line[1]  # 识别到的文字内容
                
                # 验证 box 格式
                if not isinstance(box, (list, tuple)) or len(box) == 0:
                    continue
                
                # 验证 text 格式
                if not isinstance(text, str):
                    text = str(text) if text is not None else ''
                
                # 计算矩形框信息
                x_coords = [point[0] for point in box if isinstance(point, (list, tuple)) and len(point) >= 2]
                y_coords = [point[1] + start_y for point in box if isinstance(point, (list, tuple)) and len(point) >= 2]
                
                if not x_coords or not y_coords:
                    continue
                
                x_min, x_max = min(x_coords), max(x_coords)
                y_min, y_max = min(y_coords), max(y_coords)
                rect = (x_min, y_min, x_max - x_min, y_max - y_min)

                # 构造标准化结果
                processed_results.append({
                    "text": text,
                    "rect": rect
                })
            except (IndexError, TypeError, ValueError) as e:
                # 单个 line 处理失败，跳过
                continue
    except (TypeError, AttributeError) as e:
        # ocr_result[0] 不可迭代
        return processed_results

    return processed_results


def filter_duplicate_boxes(results, iou_threshold=0.5):
    """
    过滤重复的边界框
    :param results: 包含 OCR 结果的数组，每个结果是一个字典 {"text": str, "rect": {"x": int, "y": int, "width": int, "height": int}}
    :param iou_threshold: IoU 阈值，默认为 0.5
    :return: 过滤后的 OCR 结果
    """
    filtered_results = []

    for i, current_box in enumerate(results):
        is_duplicate = False

        # 获取当前边界框的信息
        current_rect = current_box["rect"]
        x, y, w, h = current_rect
        current_x1, current_y1 = x, y
        current_x2, current_y2 = current_x1 + w, current_y1 + h

        for j, filtered_box in enumerate(filtered_results):
            # 获取已过滤边界框的信息
            filtered_rect = filtered_box["rect"]
            x, y, w, h = filtered_rect

            filtered_x1, filtered_y1 = x, y
            filtered_x2, filtered_y2 = x + w, filtered_y1 + h

            # 计算交集区域
            inter_x1 = max(current_x1, filtered_x1)
            inter_y1 = max(current_y1, filtered_y1)
            inter_x2 = min(current_x2, filtered_x2)
            inter_y2 = min(current_y2, filtered_y2)

            if inter_x1 < inter_x2 and inter_y1 < inter_y2:
                inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
            else:
                inter_area = 0

            # 计算并集区域
            current_area = (current_x2 - current_x1) * (current_y2 - current_y1)
            filtered_area = (filtered_x2 - filtered_x1) * (filtered_y2 - filtered_y1)
            union_area = current_area + filtered_area - inter_area

            # 计算 IoU
            iou = inter_area / union_area if union_area > 0 else 0

            # 判断是否为重复边界框
            if iou > iou_threshold:
                is_duplicate = True
                break

        # 如果不是重复项，则添加到过滤结果中
        if not is_duplicate:
            filtered_results.append(current_box)

    return filtered_results
