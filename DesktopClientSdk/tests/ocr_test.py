# -*- coding:utf-8 -*-
# Time:2/6/25 PM5:09
# Author:秋田
# FileName:ocr_test.py
# SoftWare:PyCharm

import tkinter as tk

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PIL import ImageTk
from paddleocr import PaddleOCR


def draw_ocr_boxes(image_path, ocr_results):
    # 打开图像
    image = Image.open(image_path)
    draw = ImageDraw.Draw(image)

    # 设置字体
    font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 20)  # 使用 macOS 系统自带的 Arial 字体
    text_color = (255, 0, 0)  # 红色
    box_color = (255, 0, 0)  # 红色
    box_thickness = 2  # 框的厚度

    # 绘制每个 OCR 结果
    for result in ocr_results:
        ocr_text = result[1][0]
        x, y, w, h = result[0][0][0], result[0][0][1], result[0][2][0] - result[0][0][0], result[0][2][1] - \
                                                       result[0][0][1]
        rect = (x, y, x + w, y + h)
        # 绘制矩形框
        draw.rectangle(rect, outline=box_color, width=box_thickness)

        # 计算文字的位置
        # text_width, text_height = draw.textsize(ocr_text, font=font)
        x1, y1, x2, y2 = rect
        text_x = x1
        text_y = y2 + 5  # 在矩形框下方绘制文字

        # 绘制文字
        draw.text((text_x, text_y), ocr_text, fill=text_color, font=font)
    image.save("temp.png")
    return image


def show_image_with_dialog(image):
    # 创建一个 Tkinter 根窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏根窗口

    # 创建一个新的顶层窗口
    top = tk.Toplevel(root)
    top.title("OCR Result")

    # 将图像转换为 Tkinter 可用的格式
    photo = ImageTk.PhotoImage(image)

    # 创建一个标签来显示图像
    label = tk.Label(top, image=photo)
    label.image = photo  # 保持对图像的引用
    label.pack()

    # 运行 Tkinter 事件循环
    top.mainloop()


def convert_box_to_ltrb(box):
    # 将四点坐标转换为左上角和右下角坐标
    x_coords = [point[0] for point in box]
    y_coords = [point[1] for point in box]
    left = min(x_coords)
    top = min(y_coords)
    right = max(x_coords)
    bottom = max(y_coords)
    return [left, top, right, bottom]


# 初始化 PaddleOCR
ocr = PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=False, det_db_unclip_ratio=1.5)  # 使用中文模型，并启用角度分类
image_path = "/var/folders/r4/fdmp9kc97pnc_syw4cds9wsr0000gp/T/tmp948qdrwy.png"

image = Image.open(image_path)
# 将 PIL 图像转换为 numpy 数组
image_np = np.array(image)

# 进行 OCR 识别
result = ocr.ocr(image_np, cls=True)

for line in result[0]:
    if line[1][1] < 0.8:
        result[0].remove(line)

# 可视化结果
boxes = [line[0] for line in result[0]]
txts = [line[1][0] for line in result[0]]
scores = [line[1][1] for line in result[0]]

print(txts)

annotated_image = draw_ocr_boxes(image_path, result[0])
# show_image_with_dialog(annotated_image)


from rapidocr_onnxruntime import RapidOCR

engine = RapidOCR()
# vis = VisRes()
image_path = "/var/folders/r4/fdmp9kc97pnc_syw4cds9wsr0000gp/T/tmp948qdrwy.png"
img = cv2.imread(image_path)

result, elapse_list = engine(img)
boxes, txts, scores = list(zip(*result))
print(txts)

import cv2

import cv2
from concurrent.futures import ThreadPoolExecutor, as_completed


def process_long_image_with_rapidocr(image_path, chunk_height=1024, overlap=50, max_workers=10):
    """
    使用 RapidOCR 处理长图片，确保识别完全
    :param image_path: 长图片路径
    :param chunk_height: 每个小块的高度（默认 1024）
    :param overlap: 小块之间的重叠高度（默认 50）
    :param max_workers: 并发线程数（默认 10）
    :return: 包含 OCR 结果的数组，每个结果是一个字典 {"text": str, "rect": {"x": int, "y": int, "width": int, "height": int}}
    """
    # 初始化 RapidOCR
    ocr = RapidOCR()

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

    for line in ocr_result[0]:
        box = line[0]  # 文字区域的边界框坐标
        text = line[1]  # 识别到的文字内容
        # 计算矩形框信息
        x_coords = [point[0] for point in box]
        y_coords = [point[1] + start_y for point in box]  # 调整 Y 坐标以反映全局位置
        x_min, x_max = min(x_coords), max(x_coords)
        y_min, y_max = min(y_coords), max(y_coords)
        rect = (x_min, y_min, x_max - x_min, y_max - y_min)

        # 构造标准化结果
        processed_results.append({
            "text": text,
            "rect": rect
        })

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


# 示例调用
if __name__ == "__main__":
    image_path = "/var/folders/r4/fdmp9kc97pnc_syw4cds9wsr0000gp/T/tmp948qdrwy.png"


    def draw_ocr_boxes(image_path, ocr_results):
        from PIL import Image, ImageDraw, ImageFont

        # 打开图像
        image = Image.open(image_path)
        draw = ImageDraw.Draw(image)

        # 设置字体
        font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 20)  # 使用 macOS 系统自带的 Arial 字体
        text_color = (255, 0, 0)  # 红色
        box_color = (255, 0, 0)  # 红色
        box_thickness = 2  # 框的厚度

        # 绘制每个 OCR 结果
        for result in ocr_results:
            try:
                ocr_text = result.get("text")
                x, y, w, h = result.get("rect")
                rect = (x, y, x + w, y + h)
                # 绘制矩形框
                draw.rectangle(rect, outline=box_color, width=box_thickness)

                # 计算文字的位置
                # text_width, text_height = draw.textsize(ocr_text, font=font)
                x1, y1, x2, y2 = rect
                text_x = x1
                text_y = y2 + 5  # 在矩形框下方绘制文字

                # 绘制文字
                draw.text((text_x, text_y), ocr_text, fill=text_color, font=font)
            except BaseException as e:
                print(e)
        image.save("temp.png")
        return image


    try:
        final_result = process_long_image_with_rapidocr(image_path)
        draw_ocr_boxes(image_path, final_result)

        print("最终识别结果：")
    except Exception as e:
        print(f"发生错误：{e}")
