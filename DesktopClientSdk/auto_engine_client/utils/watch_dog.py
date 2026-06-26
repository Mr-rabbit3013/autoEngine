# -*- coding:utf-8 -*-
# Time:1/24/25 AM11:30
# Author:秋田
# FileName:watch_dog.py
# SoftWare:PyCharm
import threading
import time


class Watchdog:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(Watchdog, cls).__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(self, timeout=10):
        with self._lock:
            if self._initialized:
                return
            self.timeout = timeout
            self.last_feed_time = time.time()
            self.running = False
            self.condition = threading.Condition()
            self._initialized = True

    def start(self):
        with self._lock:
            if not self.running:
                self.running = True
                threading.Thread(target=self._watch, daemon=True).start()

    def stop(self):
        with self._lock:
            self.running = False
        with self.condition:
            self.condition.notify_all()

    def _watch(self):
        while self.running:
            with self.condition:
                current_time = time.time()
                time_since_last_feed = current_time - self.last_feed_time
                if time_since_last_feed > self.timeout:
                    print(f"警告: 超过 {self.timeout} 秒没有收到喂狗信号" + str(self.last_feed_time))
                    raise TimeoutError(f"警告: 超过 {self.timeout} 秒没有收到喂狗信号")
                    # 这里可以添加其他的超时处理逻辑
                wait_time = max(0, self.timeout - time_since_last_feed)
                self.condition.wait(wait_time)

    def feed(self):
        with self.condition:
            self.last_feed_time = time.time()
            self.condition.notify()
        print("喂狗" + str(self.last_feed_time))
