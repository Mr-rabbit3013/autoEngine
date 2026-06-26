#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2025/2/21
# @Last Modified by:  sephyioth
# @Last Modified time: 2025/2/21
# @File: __init__.py
import datetime
import logging
import os
import platform
import sys
import tempfile
import threading
import atexit
import base64

# 日志加密相关
_log_encrypt_enabled = True  # 默认开启加密
_encryption_key = None


class SafeConsoleHandler(logging.StreamHandler):
    """
    Safe console handler that handles UnicodeEncodeError for Windows GBK encoding.
    When GBK can't encode Unicode characters, it falls back to ASCII-safe representation.
    """
    def __init__(self, stream=None):
        super().__init__(stream)
        # 检测系统编码，Windows 通常使用 GBK
        import locale
        try:
            self.console_encoding = locale.getpreferredencoding()
        except:
            self.console_encoding = sys.stdout.encoding or 'utf-8'
    
    def _safe_encode(self, text):
        """将文本安全地编码为控制台可显示的格式"""
        if not isinstance(text, str):
            text = str(text)
        
        try:
            # 尝试使用控制台编码进行编码测试
            text.encode(self.console_encoding)
            return text
        except (UnicodeEncodeError, AttributeError, LookupError):
            # 如果编码失败，替换无法编码的字符为 '?'
            try:
                # 使用 errors='replace' 替换无法编码的字符
                return text.encode(self.console_encoding, errors='replace').decode(self.console_encoding)
            except (UnicodeDecodeError, LookupError, AttributeError):
                # 如果解码失败，使用 ASCII 安全表示
                try:
                    return text.encode('ascii', errors='replace').decode('ascii')
                except:
                    # 最后的备选方案：返回 ASCII 安全的字符串表示
                    return repr(text)[:200]  # 限制长度避免过长
    
    def emit(self, record):
        try:
            # 先格式化消息
            msg = self.format(record)
            # 安全编码消息
            safe_msg = self._safe_encode(msg)
            # 写入流
            self.stream.write(safe_msg + self.terminator)
            self.flush()
        except (UnicodeEncodeError, UnicodeError) as e:
            # 如果仍然失败，尝试使用 ASCII 安全表示
            try:
                msg = self.format(record)
                safe_msg = msg.encode('ascii', errors='replace').decode('ascii')
                self.stream.write(safe_msg + self.terminator)
                self.flush()
            except Exception:
                # 如果还是失败，记录错误但不抛出异常
                self.handleError(record)
        except Exception:
            # 处理其他异常
            self.handleError(record)


class EncryptedFileHandler(logging.FileHandler):
    """
    加密的文件日志处理器
    使用 Fernet 对称加密算法对日志内容进行加密
    """
    def __init__(self, filename, mode='a', encoding='utf-8', delay=False, encryption_key=None):
        super().__init__(filename, mode, encoding, delay)
        self.encryption_key = encryption_key
        self._fernet = None
        
        if encryption_key:
            try:
                from cryptography.fernet import Fernet
                # 如果提供的 key 不是有效的 Fernet key，尝试生成或使用固定 key
                try:
                    self._fernet = Fernet(encryption_key)
                except Exception:
                    # 如果 key 无效，使用固定 key（仅用于演示，生产环境应使用安全的 key）
                    # 这里使用 base64 编码的 32 字节 key
                    fixed_key = base64.urlsafe_b64encode(b'autoai_log_encrypt_key_32bytes!!').decode()
                    self._fernet = Fernet(fixed_key)
            except ImportError:
                # 如果没有安装 cryptography，禁用加密
                self._fernet = None
                import warnings
                warnings.warn("cryptography library not installed, log encryption disabled")
    
    def emit(self, record):
        """
        加密日志记录并写入文件
        """
        try:
            # stream 可能为 None（文件未打开或 delay=True 且尚未写入）
            if self.stream is None:
                self.stream = self._open()
            if self.stream is None:
                self.handleError(record)
                return

            # 格式化日志记录
            msg = self.format(record)

            # 如果启用了加密且有 Fernet 实例，则加密消息
            if self._fernet:
                try:
                    # 加密消息
                    encrypted_msg = self._fernet.encrypt(msg.encode('utf-8'))
                    # 将加密后的数据编码为 base64 字符串，并添加标识前缀
                    encrypted_b64 = base64.b64encode(encrypted_msg).decode('utf-8')
                    # 写入文件（添加换行符）
                    self.stream.write(f"ENC:{encrypted_b64}\n")
                except Exception as e:
                    # 如果加密失败，写入原始消息（带警告标记）
                    self.stream.write(f"ENCRYPT_ERROR:{msg}\n")
            else:
                # 未启用加密，直接写入
                self.stream.write(msg + '\n')

            self.flush()
        except Exception:
            self.handleError(record)


def set_log_encryption(enabled, encryption_key=None):
    """
    设置日志加密开关
    
    :param enabled: 是否启用加密（True/False）
    :param encryption_key: 加密密钥（可选，如果不提供则使用默认密钥）
    """
    global _log_encrypt_enabled, _encryption_key
    _log_encrypt_enabled = enabled
    _encryption_key = encryption_key


def get_encryption_key():
    """
    获取或生成加密密钥
    
    :return: Fernet 格式的加密密钥（base64 编码的 32 字节 key）
    """
    global _encryption_key
    
    if _encryption_key:
        return _encryption_key
    
    try:
        from cryptography.fernet import Fernet
        # 使用固定的密钥（生产环境应该从配置文件或环境变量读取）
        # 这里使用 base64 编码的 32 字节 key
        fixed_key = base64.urlsafe_b64encode(b'autoai_log_encrypt_key_32bytes!!').decode()
        _encryption_key = fixed_key
        return fixed_key
    except ImportError:
        return None


# 用于确保初始化只执行一次的标志和锁
_logger_initialized = False
_init_lock = threading.Lock()
_log_file_path = None  # 存储日志文件路径，避免重复打印
_lock_file_path = None  # 文件锁路径
_lock_file = None  # 文件锁对象

logger = logging.getLogger('engineLog')

def _acquire_file_lock():
    """获取文件锁，确保多进程安全（跨平台）"""
    global _lock_file_path, _lock_file
    try:
        temp_dir = tempfile.gettempdir()
        autoai_log_dir = os.path.join(temp_dir, 'auto_bee_ai')
        os.makedirs(autoai_log_dir, exist_ok=True)
        
        _lock_file_path = os.path.join(autoai_log_dir, '.logger_init.lock')
        _lock_file = open(_lock_file_path, 'w')
        
        # 跨平台文件锁
        system = platform.system()
        if system == "Windows":
            # Windows 使用 msvcrt
            try:
                import msvcrt
                msvcrt.locking(_lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                return True
            except (IOError, OSError):
                # 如果无法获取锁，说明其他进程正在初始化
                _lock_file.close()
                _lock_file = None
                return False
        else:
            # Unix/Linux/macOS 使用 fcntl
            try:
                import fcntl
                fcntl.flock(_lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except (IOError, OSError):
                # 如果无法获取锁，说明其他进程正在初始化
                _lock_file.close()
                _lock_file = None
                return False
    except Exception:
        if _lock_file:
            try:
                _lock_file.close()
            except Exception:
                pass
            _lock_file = None
        return False

def _release_file_lock():
    """释放文件锁（跨平台）"""
    global _lock_file
    if _lock_file:
        try:
            system = platform.system()
            if system == "Windows":
                import msvcrt
                msvcrt.locking(_lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(_lock_file.fileno(), fcntl.LOCK_UN)
            _lock_file.close()
            _lock_file = None
        except Exception:
            pass

def _initialize_logger(encrypt_enabled=None, encryption_key=None):
    """
    初始化logger，确保在整个进程中只执行一次，多进程安全
    
    :param encrypt_enabled: 是否启用日志加密（None 表示使用全局设置）
    :param encryption_key: 加密密钥（可选）
    """
    global _logger_initialized, _log_file_path, _log_encrypt_enabled, _encryption_key
    
    # 设置加密参数
    if encrypt_enabled is not None:
        _log_encrypt_enabled = encrypt_enabled
    if encryption_key is not None:
        _encryption_key = encryption_key
    
    # 双重检查锁定模式，避免重复初始化
    if _logger_initialized:
        return
    
    with _init_lock:
        # 再次检查，防止多线程同时通过第一次检查
        if _logger_initialized:
            return
        
        # 检查是否已经有文件 handler，避免重复添加
        has_file_handler = any(isinstance(h, (logging.FileHandler, EncryptedFileHandler)) for h in logger.handlers)
        has_console_handler = any(isinstance(h, (SafeConsoleHandler, logging.StreamHandler)) 
                                  for h in logger.handlers if not isinstance(h, (logging.FileHandler, EncryptedFileHandler)))
        
        if has_file_handler and has_console_handler:
            _logger_initialized = True
            return
        
        # 尝试获取文件锁（多进程安全，用于控制日志路径信息的打印）
        has_lock = _acquire_file_lock()
        
        try:
            logger.setLevel(logging.DEBUG)  # 设置日志级别为 DEBUG
            
            # 创建临时目录下的 auto_bee_ai 子目录
            temp_dir = tempfile.gettempdir()
            autoai_log_dir = os.path.join(temp_dir, 'auto_bee_ai')
            os.makedirs(autoai_log_dir, exist_ok=True)
            
            # 使用固定的日志文件名，所有进程共享同一个日志文件
            # 文件名格式：cloud_engine_日期_runtime.log（不使用进程ID，确保所有进程写入同一文件）
            now = datetime.datetime.now()
            date_str = now.strftime('%Y_%m_%d')
            log_file_name = f'cloud_engine_{date_str}_runtime.log'
            _log_file_path = os.path.join(autoai_log_dir, log_file_name)
            
            # 创建一个文件处理器，将日志写入文件（使用UTF-8编码，追加模式）
            # 追加模式确保多进程可以安全地写入同一个文件
            if not has_file_handler:
                try:
                    # 根据加密开关选择使用普通 FileHandler 或 EncryptedFileHandler
                    if _log_encrypt_enabled:
                        encryption_key = get_encryption_key()
                        file_handler = EncryptedFileHandler(
                            _log_file_path, 
                            encoding='utf-8', 
                            mode='a',
                            encryption_key=encryption_key
                        )
                    else:
                        file_handler = logging.FileHandler(_log_file_path, encoding='utf-8', mode='a')
                    
                    file_handler.setLevel(logging.DEBUG)
                    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
                    file_handler.setFormatter(file_formatter)
                    logger.addHandler(file_handler)
                except Exception as e:
                    # 如果文件创建失败，只使用控制台输出
                    print(f"Warning: Failed to create log file {_log_file_path}: {e}", file=sys.stderr)
            
            # 创建一个控制台处理器，将日志输出到控制台（使用SafeConsoleHandler处理GBK编码问题）
            if not has_console_handler:
                console_handler = SafeConsoleHandler(sys.stdout)
                console_handler.setLevel(logging.INFO)
                console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
                console_handler.setFormatter(console_formatter)
                logger.addHandler(console_handler)
            
            # 只在获取到文件锁的进程中打印日志路径信息（避免重复打印）
            # 这样可以确保整个应用生命周期中只打印一次
            if has_lock and _log_file_path and not has_file_handler:
                encrypt_status = "加密" if _log_encrypt_enabled else "未加密"
                logger.info(f"will record log in path : {_log_file_path} (状态: {encrypt_status})")
            
            _logger_initialized = True
            
            # 注册退出时的清理函数
            atexit.register(_cleanup_logger)
        finally:
            # 释放文件锁
            if has_lock:
                _release_file_lock()

def _cleanup_logger():
    """清理logger资源"""
    global logger
    try:
        # 关闭所有handler
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
    except Exception:
        pass
    finally:
        _release_file_lock()

# 模块导入时自动初始化（使用默认设置：加密开启）
# 使用 try-except 确保即使初始化失败，函数仍然可以被导入
try:
    _initialize_logger(encrypt_enabled=True)
except Exception:
    # 如果初始化失败，记录错误但不阻止模块加载
    import sys
    print("Warning: Logger initialization failed, but module can still be imported", file=sys.stderr)


def log_without_newlines(self, message):
    # 去掉消息中的回车符号
    clean_message = message.replace('\n', '').replace('\r', '')
    self.logger.info(clean_message)


# 导出函数供外部使用
# 确保 _initialize_logger 可以被导入，即使它以下划线开头
__all__ = ['logger', 'set_log_encryption', 'get_encryption_key', '_initialize_logger']
