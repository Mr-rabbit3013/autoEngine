# -*- coding:utf-8 -*-
# Time:1/25/25
# Author:秋田
# FileName:engine_manager.py
# SoftWare:PyCharm
from enum import Enum
from typing import Optional

from auto_engine_client.cloud_engine_context import logger


class EngineType(Enum):
    """引擎类型枚举"""
    WEBDRIVER = "webdriver"
    AUTOMATOR = "automator"
    APPIUM = "appium"


class EngineManager:
    """引擎管理器，用于切换和管理 webdriver 和 automator 引擎"""
    
    _instance: Optional['EngineManager'] = None
    _current_engine_type: EngineType = EngineType.AUTOMATOR
    _current_engine: Optional[object] = None
    
    def __init__(self):
        """初始化引擎管理器"""
        self._webdriver_engine = None
        self._automator_engine = None
        self._appium_engine = None
        self._load_engines()
    
    @classmethod
    def get_instance(cls) -> 'EngineManager':
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def _load_engines(self):
        """延迟加载引擎实例"""
        try:
            from auto_engine_client.drivers.webdriver_impl.webdriver_impl import engine_webdriver
            self._webdriver_engine = engine_webdriver
        except ImportError as e:
            logger.warning(f"无法加载 webdriver 引擎: {e}")
            self._webdriver_engine = None
        
        try:
            from auto_engine_client.drivers.automation_impl.automator_client_impl import engine_automator
            self._automator_engine = engine_automator
        except ImportError as e:
            logger.warning(f"无法加载 automator 引擎: {e}")
            self._automator_engine = None
        
        try:
            from auto_engine_client.api.appium.automator import engine_appium
            self._appium_engine = engine_appium
        except ImportError as e:
            logger.warning(f"无法加载 appium 引擎: {e}")
            self._appium_engine = None
    
    def set_engine(self, engine_type: EngineType) -> bool:
        """
        设置当前使用的引擎
        
        :param engine_type: 引擎类型 (EngineType.WEBDRIVER / EngineType.AUTOMATOR / EngineType.APPIUM)
        :return: 是否设置成功
        """
        if engine_type == EngineType.WEBDRIVER:
            if self._webdriver_engine is None:
                logger.error("WebDriver 引擎未加载")
                return False
            self._current_engine = self._webdriver_engine
            self._current_engine_type = EngineType.WEBDRIVER
            logger.info("已切换到 WebDriver 引擎")
            return True
        elif engine_type == EngineType.AUTOMATOR:
            if self._automator_engine is None:
                logger.error("Automator 引擎未加载")
                return False
            self._current_engine = self._automator_engine
            self._current_engine_type = EngineType.AUTOMATOR
            logger.info("已切换到 Automator 引擎")
            return True
        elif engine_type == EngineType.APPIUM:
            if self._appium_engine is None:
                logger.error("Appium 引擎未加载")
                return False
            self._current_engine = self._appium_engine
            self._current_engine_type = EngineType.APPIUM
            logger.info("已切换到 Appium 引擎")
            return True
        else:
            logger.error(f"不支持的引擎类型: {engine_type}")
            return False
    
    def get_engine_type(self) -> EngineType:
        """
        获取当前引擎类型
        
        :return: 当前引擎类型
        """
        return self._current_engine_type
    
    def get_current_engine(self) -> Optional[object]:
        """
        获取当前执行引擎实例
        
        :return: 当前引擎实例，如果未设置则返回 None
        """
        if self._current_engine is None:
            # 如果当前引擎未设置，尝试使用默认引擎
            if self._automator_engine is not None:
                self._current_engine = self._automator_engine
                self._current_engine_type = EngineType.AUTOMATOR
            elif self._appium_engine is not None:
                self._current_engine = self._appium_engine
                self._current_engine_type = EngineType.APPIUM
            elif self._webdriver_engine is not None:
                self._current_engine = self._webdriver_engine
                self._current_engine_type = EngineType.WEBDRIVER
        return self._current_engine
    
    def get_webdriver_engine(self):
        """获取 WebDriver 引擎实例"""
        return self._webdriver_engine
    
    def get_automator_engine(self):
        """获取 Automator 引擎实例"""
        return self._automator_engine

    def get_appium_engine(self):
        """获取 Appium 引擎实例"""
        return self._appium_engine

