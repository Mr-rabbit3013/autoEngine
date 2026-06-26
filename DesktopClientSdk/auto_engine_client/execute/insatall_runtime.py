#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2025/10/24
# @Last Modified by:  sephyioth
# @Last Modified time: 2025/10/24
# @File: insatall_runtime.py
import json
import subprocess


def install_libraries(libs_str):
    """
    将库列表字符串转换为JSON并在子进程中逐一安装

    参数:
        libs_str: 包含库列表的字符串，格式如'["PyMuPDF", "pytesseract", "Pillow"]'

    返回:
        安装结果字典，包含每个库的安装状态和输出信息
    """
    try:
        # 将字符串转换为Python列表
        libraries = json.loads(libs_str)

        # 检查转换结果是否为列表
        if not isinstance(libraries, list):
            raise ValueError("转换结果不是列表类型")

        # 存储安装结果
        results = {}

        # 逐一安装库
        for lib in libraries:
            if not isinstance(lib, str):
                results[lib] = {
                    "status": "失败",
                    "message": "库名必须是字符串类型"
                }
                continue

            try:
                # 使用pip安装库，在子进程中执行
                result = subprocess.run(
                    ["pip", "install", lib],
                    capture_output=True,
                    text=True,
                    check=True
                )
                results[lib] = {
                    "status": "成功",
                    "message": result.stdout
                }
            except subprocess.CalledProcessError as e:
                results[lib] = {
                    "status": "失败",
                    "message": f"安装出错: {e.stderr}"
                }
            except Exception as e:
                results[lib] = {
                    "status": "失败",
                    "message": f"发生异常: {str(e)}"
                }

        return results

    except json.JSONDecodeError as e:
        raise ValueError(f"JSON解析错误: {str(e)}")
    except Exception as e:
        raise Exception(f"处理过程出错: {str(e)}")


# 使用示例
if __name__ == "__main__":
    libs_string = '["PyMuPDF", "pytesseract", "Pillow"]'
    try:
        install_results = install_libraries(libs_string)
        for lib, result in install_results.items():
            print(f"{lib}: {result['status']}")
            if result['status'] == "失败":
                print(f"  原因: {result['message'][:200]}")  # 只显示部分错误信息
    except Exception as e:
        print(f"处理失败: {str(e)}")
