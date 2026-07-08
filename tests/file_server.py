import http.server
import socketserver
import socket
import os
import logging

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, ".."))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# 获取本机局域网IP（自动识别非127.0.0.1的IP）
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


# 配置：端口和共享目录
PORT = 8000
# DIRECTORY = os.path.join(_repo_root, "rpa_service_app", "game_hall", "screenshots")
DIRECTORY = os.path.join(_repo_root, "tests", "src", "doudizhu_screenshots")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def copyfile(self, source, outputfile):
        """覆写 copyfile，捕获客户端中断连接异常（WinError 10053 / BrokenPipeError）"""
        try:
            super().copyfile(source, outputfile)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError) as e:
            logger.debug("客户端中断连接（忽略）: %s", e)
        except OSError as e:
            # WinError 10053 也可能作为 OSError 抛出
            if getattr(e, 'winerror', None) in (10053, 10054) or '10053' in str(e) or '10054' in str(e):
                logger.debug("客户端中断连接（忽略）: %s", e)
            else:
                raise

    def log_message(self, format, *args):
        """精简日志输出，仅 INFO 级别"""
        logger.info("%s - %s", self.client_address[0], format % args)


class ConcurrentTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


# 启动服务器
if __name__ == "__main__":
    ip = get_local_ip()
    print(f"\n局域网访问地址: http://{ip}:{PORT}/")
    print(f"本地测试地址: http://localhost:{PORT}/")
    print(f"共享目录: {DIRECTORY}\n")

    with ConcurrentTCPServer(("", PORT), Handler) as httpd:
        print("按 Ctrl+C 停止服务...")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n服务已停止")