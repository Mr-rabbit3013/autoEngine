# -*- coding:utf-8 -*-
# Time:1/22/25 PM3:57
# Author:秋田
# FileName:thread_pool_executor.py
# SoftWare:PyCharm

import concurrent.futures
import time


# 定义一个任务函数
def task():
    print("Task is running in a separate thread")
    # 模拟耗时操作
    time.sleep(2)
    print("Task finished")


# 主函数
def main():
    # 创建一个线程池，最大线程数为5
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        # 提交任务到线程池
        future = executor.submit(task)

        # 可选：等待任务完成并处理结果
        try:
            future.result()  # 这里会阻塞直到任务完成
        except Exception as e:
            print(f"Exception: {e}")


if __name__ == "__main__":
    main()
