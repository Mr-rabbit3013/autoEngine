# -*- coding:utf-8 -*-
# Time:3/5/25
# Author:秋田
# FileName:test_websocket_client.py
# SoftWare:PyCharm
"""
WebSocket 客户端测试用例：检测 wy_robot_websocket 服务端是否启动，并验证能否建立正常 WebSocket 通道。

使用方式：
  1. 先启动服务端：python src/wy_robot_websocket.py
  2. 再运行本测试：python src/test_websocket_client.py
"""
import json
import sys
import time

# 与 wy_robot_websocket.py 的 WyRobotWebSocketConfig 保持一致
# 服务端监听 ws://0.0.0.0:8765，客户端连接 ws://127.0.0.1:8765
WS_CLIENT_URL = "ws://127.0.0.1:8765"
TEST_CLIENT_ID = "test_client_websocket_check"
CONNECT_TIMEOUT = 5
RECV_TIMEOUT = 3


def _get_websocket_app():
    """获取 WebSocketApp，兼容 websocket-client 导入"""
    try:
        from websocket._app import WebSocketApp
    except (ImportError, ModuleNotFoundError, AttributeError):
        try:
            from websocket import WebSocketApp
        except (ImportError, ModuleNotFoundError, AttributeError):
            raise ImportError(
                "请安装 websocket-client: pip install websocket-client\n"
                "若已安装仍报错，请先卸载冲突包: pip uninstall websocket -y"
            )
    return WebSocketApp


def run_test():
    """执行 WebSocket 连接测试"""
    WebSocketApp = _get_websocket_app()

    connected = [False]  # 用列表以便在闭包中修改
    received = [None]

    def on_open(ws):
        connected[0] = True
        print("✅ WebSocket 连接已建立")
        # 发送注册消息（与服务端协议一致）
        register_msg = {"type": "register", "client_id": TEST_CLIENT_ID}
        ws.send(json.dumps(register_msg))
        print(f"📤 已发送注册消息: client_id={TEST_CLIENT_ID}")

    def on_message(ws, message):
        received[0] = message
        try:
            data = json.loads(message) if isinstance(message, str) else message
            print(f"📥 收到服务端消息: {json.dumps(data, ensure_ascii=False)[:200]}...")
        except Exception:
            print(f"📥 收到服务端消息: {str(message)[:200]}")

    def on_error(ws, error):
        print(f"❌ WebSocket 错误: {error}")

    def on_close(ws, close_status_code, close_msg):
        print(f"🔌 连接已关闭: code={close_status_code}, msg={close_msg}")

    print(f"🔗 正在连接 {WS_CLIENT_URL} ...")
    print("   （请确保已先启动: python src/wy_robot_websocket.py）")
    print()

    ws_app = WebSocketApp(
        WS_CLIENT_URL,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close,
    )

    # 在后台线程运行
    import threading
    thread = threading.Thread(target=ws_app.run_forever, daemon=True)
    thread.start()

    # 等待连接或超时
    for _ in range(CONNECT_TIMEOUT * 10):
        time.sleep(0.1)
        if connected[0]:
            break

    if not connected[0]:
        print()
        print("❌ 测试失败：无法建立 WebSocket 连接")
        print("   可能原因：")
        print("   1. 服务端未启动，请先运行: python src/wy_robot_websocket.py")
        print("   2. 端口 8765 被占用或防火墙拦截")
        print("   3. 服务端配置的 server_uri 与 ws://0.0.0.0:8765 不一致")
        ws_app.close()
        return False

    # 连接成功，再等待一小段时间看是否有服务端响应
    time.sleep(RECV_TIMEOUT)
    ws_app.close()
    thread.join(timeout=2)

    print()
    print("=" * 50)
    print("✅ 测试通过：服务端已启动，WebSocket 通道建立正常")
    print("=" * 50)
    return True


if __name__ == "__main__":
    try:
        ok = run_test()
        sys.exit(0 if ok else 1)
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
