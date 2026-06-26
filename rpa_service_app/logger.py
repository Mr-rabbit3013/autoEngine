# -*- coding:utf-8 -*-
"""
rpa_service_app 统一日志模块

为 rpa_service_app 下的所有业务模块提供统一的日志配置。
使用 Python 标准库 logging，与 rpa_service 保持一致。

日志存储路径: {tempdir}/rpa_service_app/rpa_service_app_{date}.log
文件轮转: RotatingFileHandler, 5MB, 1 个备份
日志级别: INFO (控制台+文件)

幂等初始化: 多次 import 不会重复添加 handler
"""
import logging
import os
import sys
import tempfile
from logging.handlers import RotatingFileHandler

# Logger 名称
_LOGGER_NAME = "rpa_service_app"

# 日志文件目录
_LOG_DIR = os.path.join(tempfile.gettempdir(), "rpa_service_app")
os.makedirs(_LOG_DIR, exist_ok=True)

# 日志文件路径模板 (按日期)
_LOG_FILE_TEMPLATE = os.path.join(_LOG_DIR, "rpa_service_app_%s.log")


def _get_log_file_path() -> str:
    """获取当日日志文件路径"""
    from datetime import datetime
    date_str = datetime.now().strftime("%Y%m%d")
    return _LOG_FILE_TEMPLATE % date_str


def _get_logger() -> logging.Logger:
    """获取已配置的 logger (幂等初始化)"""
    logger = logging.getLogger(_LOGGER_NAME)

    # 如果已有 handler，说明已初始化，直接返回
    if logger.handlers:
        return logger

    # 设置级别
    logger.setLevel(logging.INFO)

    # 日志格式
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Handler 1: 文件 (RotatingFileHandler, 5MB, 1 备份)
    try:
        log_file = _get_log_file_path()
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=1,
            encoding="utf-8"
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        # 文件创建失败时静默跳过（避免中断业务）
        sys.stderr.write("[rpa_service_app_logger] 创建文件 handler 失败: %s\n" % e)

    # Handler 2: 控制台 (StreamHandler)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


# 模块级单例: 在首次 import 时初始化
logger = _get_logger()

__all__ = ["logger", "_LOG_DIR", "_get_log_file_path"]