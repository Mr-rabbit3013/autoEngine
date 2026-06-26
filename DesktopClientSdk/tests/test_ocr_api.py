# -*- coding:utf-8 -*-
"""
OCR 接口测试脚本

测试地址: http://192.168.102.144:9527/ocr
入参: uuid (str), img_base64 (str)

运行方式:
python test_ocr_api.py
"""

import os
import base64
import requests
import json
from pathlib import Path


def image_to_base64(image_path: str) -> str:
    """将图片文件转换为 base64 编码"""
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
    return encoded_string


def test_ocr_post(uuid: str, img_base64: str, url: str = "http://192.168.102.144:9527/ocr"):
    """使用 POST 请求测试 OCR 接口"""
    print("\n" + "="*60)
    print("POST 请求测试 OCR 接口")
    print("="*60)
    
    # 构造请求数据
    payload = {
        "uuid": uuid,
        "img_base64": img_base64
    }
    
    print(f"\n请求 URL: {url}")
    print(f"请求方法: POST")
    print(f"请求参数:")
    print(f"  uuid: {uuid}")
    print(f"  img_base64 长度: {len(img_base64)} 字符")
    
    try:
        # 发送 POST 请求
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容:")
        
        # 尝试格式化 JSON 输出
        try:
            response_json = response.json()
            print(json.dumps(response_json, indent=2, ensure_ascii=False))
        except:
            print(response.text)
        
        return response
        
    except requests.exceptions.Timeout:
        print("\n✗ 请求超时")
        return None
    except requests.exceptions.ConnectionError:
        print("\n✗ 连接失败，请检查服务器地址是否正确")
        return None
    except Exception as e:
        print(f"\n✗ 请求失败: {e}")
        return None


def test_ocr_get(uuid: str, img_base64: str, url: str = "http://192.168.102.144:9527/ocr"):
    """使用 GET 请求测试 OCR 接口"""
    print("\n" + "="*60)
    print("GET 请求测试 OCR 接口")
    print("="*60)
    
    # 构造请求参数
    params = {
        "uuid": uuid,
        "img_base64": img_base64
    }
    
    print(f"\n请求 URL: {url}")
    print(f"请求方法: GET")
    print(f"请求参数:")
    print(f"  uuid: {uuid}")
    print(f"  img_base64 长度: {len(img_base64)} 字符")
    
    try:
        # 发送 GET 请求
        response = requests.get(
            url,
            params=params,
            timeout=30
        )
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容:")
        
        # 尝试格式化 JSON 输出
        try:
            response_json = response.json()
            print(json.dumps(response_json, indent=2, ensure_ascii=False))
        except:
            print(response.text)
        
        return response
        
    except requests.exceptions.Timeout:
        print("\n✗ 请求超时")
        return None
    except requests.exceptions.ConnectionError:
        print("\n✗ 连接失败，请检查服务器地址是否正确")
        return None
    except Exception as e:
        print(f"\n✗ 请求失败: {e}")
        return None


def main():
    """主函数"""
    print("\n" + "#"*60)
    print("#" + " "*58 + "#")
    print("#     OCR 接口测试" + " "*38 + "#")
    print("#" + " "*58 + "#")
    print("#"*60)
    
    # 图片路径
    image_path = r"C:\zyc_work\gitlab_code\AutoTestRPAServer\DesktopClientSdk\tests\guandan_screenshot_1.jpg"
    
    # 检查图片是否存在
    if not os.path.exists(image_path):
        print(f"\n✗ 图片文件不存在: {image_path}")
        return
    
    print(f"\n图片路径: {image_path}")
    print(f"图片大小: {os.path.getsize(image_path) / 1024:.2f} KB")
    
    # 转换为 base64
    print("\n正在转换图片为 base64...")
    img_base64 = image_to_base64(image_path)
    print(f"✓ 转换完成，base64 长度: {len(img_base64)} 字符")
    
    # 生成 uuid
    import uuid as uuid_module
    test_uuid = str(uuid_module.uuid4())
    print(f"✓ 生成 UUID: {test_uuid}")
    
    # 选择测试方式
    print("\n" + "="*60)
    print("请选择测试方式:")
    print("  1. POST 请求（推荐）")
    print("  2. GET 请求")
    print("  3. 两种方式都测试")
    
    try:
        choice = input("\n请选择 (1/2/3，默认1): ").strip() or "1"
    except:
        choice = "1"
    
    if choice == "1":
        # 只测试 POST
        test_ocr_post(test_uuid, img_base64)
    elif choice == "2":
        # 只测试 GET
        test_ocr_get(test_uuid, img_base64)
    elif choice == "3":
        # 两种都测试
        test_ocr_post(test_uuid, img_base64)
        test_ocr_get(test_uuid, img_base64)
    else:
        print("无效的选择")
    
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)


if __name__ == "__main__":
    main()
