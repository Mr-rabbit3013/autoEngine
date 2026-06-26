#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2026/3/3
# @Last Modified by:  sephyioth
# @Last Modified time: 2026/3/3
# @File: clean_so_code.py
import os
import sys
from datetime import datetime

def clean_so_files(root_dir: str):
    if not os.path.isdir(root_dir):
        print(f"目录不存在: {root_dir}")
        return

    # 日志文件路径：根目录下
    log_path = os.path.join(root_dir, "deleted_so_files.log")
    deleted_files = []

    for current_root, dirs, files in os.walk(root_dir):
        for fname in files:
            if fname.endswith(".so"):
                full_path = os.path.join(current_root, fname)
                try:
                    os.remove(full_path)
                    deleted_files.append(full_path)
                except Exception as e:
                    print(f"删除失败: {full_path}，错误: {e}")

    # 写日志
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"==== 清理时间: {datetime.now().isoformat()} ====\n")
        if not deleted_files:
            f.write("未找到任何 .so 文件。\n\n")
        else:
            for p in deleted_files:
                f.write(p + "\n")
            f.write(f"共删除 {len(deleted_files)} 个 .so 文件。\n\n")

    print(f"清理完成，日志文件: {log_path}")

if __name__ == "__main__":
    # 用法：
    #   python clean_so_files.py              # 清理当前目录
    #   python clean_so_files.py /path/dir    # 清理指定目录
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    else:
        target_dir = os.getcwd()

    clean_so_files(target_dir)