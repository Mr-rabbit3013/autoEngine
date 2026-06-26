# -*- coding:utf-8 -*-
"""
反控协议 (reversal_control) 网络触发测试用例

通过网络消息触发反控事件，server 端是 rpa_service.py。

完整链路：
  裸 WebSocket 客户端 ──eventAction JSON──→ rpa_service.py (server)
                                              │ EventActionListener 收到
                                              │ → client_device_manager.call_event_handler
                                              │ → common_user_reversal_control / common_sys_reversal_callback
                                              │ → 反控 handler 在 server 进程内执行
                                              │
                                              │ 回复 eventActionResult 给发送方
                                              │
  测试客户端 ←──eventActionResult──  确认反控已触发

使用方式：
  1. 先启动 server: python rpa_service.py --device-id RFCX60B0LBN --role mobile
  2. 再运行本测试: python tests/test_reversal_control.py
"""
import sys
import io

# Windows 下强制 stdout/stderr 使用 UTF-8 编码
if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

import json
import os
import time
import uuid
import threading

# ============================================================
# 裸 WebSocket 连接：直连 server 发送 eventAction，接收回复
# ============================================================
try:
    import websocket as ws_client_lib
    HAS_WS_CLIENT = True
except ImportError:
    HAS_WS_CLIENT = False

WS_URL = os.environ.get("REVERSAL_WS_URL", "ws://127.0.0.1:8765").strip()

# 反控协议常量
VIEW_ID_REVERSAL_CONTROL = "reversal_control"
RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"
RES_PLANNING_ENSURE = "EVENT_PLANNING_ENSURE"
RES_PLANNING_REPLAY = "EVENT_PLANNING_REPLAY"


# ============================================================
# WebSocket 收发工具
# ============================================================
_trigger_ws = None
_trigger_lock = threading.Lock()
_received_messages = []
_received_lock = threading.Lock()


def _get_trigger_ws():
    """获取/创建用于发送 eventAction 的裸 WebSocket 连接"""
    global _trigger_ws
    with _trigger_lock:
        if _trigger_ws is not None:
            try:
                _trigger_ws.ping()
                return _trigger_ws
            except Exception:
                try:
                    _trigger_ws.close()
                except Exception:
                    pass
                _trigger_ws = None

        if not HAS_WS_CLIENT:
            print("ERROR: 需要安装 websocket-client: pip install websocket-client")
            return None

        conn = ws_client_lib.create_connection(WS_URL, timeout=10)
        # 发送 register，让 server 端记录这个连接
        # 注意：必须带 topic 字段（即使空字符串），否则 server _handler 在
        # 旧版本中 topic=None 时 startswith 会崩溃
        register_msg = json.dumps({
            "action": "register",
            "client_id": "reversal_test_trigger_{}".format(uuid.uuid4().hex[:8]),
            "topic": "",
        }, ensure_ascii=False)
        conn.send(register_msg)
        time.sleep(0.3)
        _trigger_ws = conn
        print("触发器 WebSocket 已连接: {}".format(WS_URL))
        return _trigger_ws


def send_event_action(method_name, params, timeout=5.0):
    """构造 eventAction 消息发送到 server，并等待 eventActionResult 回复

    返回 server 的回复 dict (包含 methodName, params, result)，
    超时返回 None。
    """
    action_id = uuid.uuid4().hex
    message = {
        "action": "eventAction",
        "actionId": action_id,
        "timestamp": int(time.time() * 1000),
        "formattedTime": time.strftime("%Y-%m-%d %H:%M:%S"),
        "traceId": uuid.uuid4().hex,
        "topic": "TP_CHAT_RPA_DEVICE/p2p/GID_CHAT_RPA_TASK_CMD@@@reversal_test",
        "data": {
            "methodName": method_name,
            "params": params,
        },
    }

    conn = _get_trigger_ws()
    if conn is None:
        print("ERROR: 触发器 WebSocket 未连接")
        return None

    payload = json.dumps(message, ensure_ascii=False)
    conn.send(payload)
    print("已发送 eventAction: methodName={} actionId={}".format(method_name, action_id))

    # 等待 server 回复 eventActionResult
    # 用 recv 循环等待，过滤非目标消息
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            raw = conn.recv()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8", errors="replace")
            data = json.loads(raw)
            if isinstance(data, dict):
                action = data.get("action", "")
                if action == "eventActionResult":
                    reply_id = data.get("actionId", "")
                    if reply_id == action_id:
                        print("收到 eventActionResult: {}".format(data))
                        return data
                    # 不是我们要的 actionId，继续等
                else:
                    # 其他消息（如心跳、initConfig 等），忽略
                    pass
        except ws_client_lib.WebSocketTimeoutException:
            continue
        except Exception as e:
            print("接收回复异常: {}".format(e))
            break

    print("等待 eventActionResult 超时 ({:.1f}s)".format(timeout))
    return None


def close_trigger_ws():
    """关闭触发器 WebSocket 连接"""
    global _trigger_ws
    with _trigger_lock:
        if _trigger_ws is not None:
            try:
                _trigger_ws.close()
            except Exception:
                pass
            _trigger_ws = None


# ============================================================
# Case 1: 系统级回调 — 网络触发 + server 回复确认
# ============================================================
def test_sys_callback_network():
    """通过网络发送 common_sys_reversal_callback eventAction，
    验证 server 回复 eventActionResult 确认已处理"""
    print("=" * 50)
    print("Case 1: 系统级回调 - 网络触发")
    print("=" * 50)

    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": "BUSY",
        "text": json.dumps({"message": "network test system callback", "source": "test_case"}, ensure_ascii=False),
    }

    reply = send_event_action("common_sys_reversal_callback", params, timeout=5.0)
    ok = reply is not None and reply.get("data", {}).get("result") == "handled"
    ok = ok and reply.get("data", {}).get("methodName") == "common_sys_reversal_callback"

    if ok:
        print("Case 1 PASS: 系统级回调网络触发成功, server 已确认处理")
    else:
        print("Case 1 FAIL: 系统级回调网络触发失败, reply={}".format(reply))
    return ok


# ============================================================
# Case 2: 用户级反控 — 网络触发
# ============================================================
def test_user_reversal_network():
    """通过网络发送 common_user_reversal_control eventAction，
    验证 server 回复确认已处理"""
    print("=" * 50)
    print("Case 2: 用户级反控 - 网络触发")
    print("=" * 50)

    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": RES_ASK_LARGE_MODE,
        "text": "通过网络触发的用户指令：帮我打开淘宝",
    }

    reply = send_event_action("common_user_reversal_control", params, timeout=5.0)
    ok = reply is not None and reply.get("data", {}).get("result") == "handled"
    ok = ok and reply.get("data", {}).get("methodName") == "common_user_reversal_control"

    if ok:
        print("Case 2 PASS: 用户级反控网络触发成功, server 已确认处理")
    else:
        print("Case 2 FAIL: 用户级反控网络触发失败, reply={}".format(reply))
    return ok


# ============================================================
# Case 3: is_processing 时 BUSY 转发 — 网络触发
# ============================================================
def test_busy_forward_network():
    """server 端 is_processing=True 时发送 common_user_reversal_control，
    server 回复确认处理 (handler 内部会走 BUSY 分支)"""
    print("=" * 50)
    print("Case 3: is_processing 时 BUSY 转发 - 网络触发")
    print("=" * 50)

    # 注意：此测试需要 server 端 cloud_rpa_context.is_processing=True
    # 并且没有 wait_for_user_reversal 在等待
    # server 端心跳线程在运行时 is_processing 会被设为 True
    # 此处仅验证 eventAction 能被 server 正确接收和处理
    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": RES_ASK_LARGE_MODE,
        "text": "网络触发：用户操作 BUSY 测试",
    }

    reply = send_event_action("common_user_reversal_control", params, timeout=5.0)
    ok = reply is not None and reply.get("data", {}).get("result") == "handled"

    if ok:
        print("Case 3 PASS: eventAction 被 server 处理 (BUSY 分支由 server 内部状态决定)")
    else:
        print("Case 3 FAIL: eventAction 处理失败, reply={}".format(reply))
    return ok


# ============================================================
# Case 4: 多条 eventAction 顺序发送
# ============================================================
def test_sequential_network():
    """连续发送多条 eventAction，验证 server 依次处理"""
    print("=" * 50)
    print("Case 4: 多条 eventAction 顺序发送")
    print("=" * 50)

    results = []

    # 第一条
    params1 = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": RES_ASK_LARGE_MODE,
        "text": "网络触发第一条指令",
    }
    r1 = send_event_action("common_user_reversal_control", params1, timeout=5.0)
    results.append(r1)

    # 第二条
    params2 = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": RES_PLANNING_ENSURE,
        "text": "网络触发第二条指令",
    }
    r2 = send_event_action("common_user_reversal_control", params2, timeout=5.0)
    results.append(r2)

    ok = (
        len(results) == 2
        and results[0] is not None
        and results[0].get("data", {}).get("methodName") == "common_user_reversal_control"
        and results[1] is not None
        and results[1].get("data", {}).get("methodName") == "common_user_reversal_control"
    )

    if ok:
        print("Case 4 PASS: 多条 eventAction 顺序处理成功")
    else:
        print("Case 4 FAIL: 顺序处理失败, results={}".format(results))
    return ok


# ============================================================
# Case 5: 系统级回调 — 无 methodName eventAction
# ============================================================
def test_no_method_name():
    """发送 eventAction 但无 methodName，验证 server 不处理并无回复"""
    print("=" * 50)
    print("Case 5: 无 methodName eventAction - server 应忽略")
    print("=" * 50)

    message = {
        "action": "eventAction",
        "actionId": uuid.uuid4().hex,
        "timestamp": int(time.time() * 1000),
        "topic": "TP_CHAT_RPA_DEVICE/p2p/GID_CHAT_RPA_TASK_CMD@@@reversal_test",
        "data": {
            "methodName": "",
            "params": {"viewId": VIEW_ID_REVERSAL_CONTROL, "resId": "BUSY"},
        },
    }

    conn = _get_trigger_ws()
    if conn is None:
        print("Case 5 FAIL: WebSocket 未连接")
        return False

    payload = json.dumps(message, ensure_ascii=False)
    conn.send(payload)
    print("已发送无 methodName 的 eventAction")

    # 等待 2 秒，不应收到 eventActionResult
    reply_received = False
    deadline = time.time() + 2.0
    while time.time() < deadline:
        try:
            raw = conn.recv()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8", errors="replace")
            data = json.loads(raw)
            if isinstance(data, dict) and data.get("action") == "eventActionResult":
                reply_received = True
                break
        except ws_client_lib.WebSocketTimeoutException:
            continue
        except Exception:
            break

    ok = not reply_received
    if ok:
        print("Case 5 PASS: 无 methodName 的 eventAction 被 server 正确忽略")
    else:
        print("Case 5 FAIL: 无 methodName eventAction 收到了不该有的回复")
    return ok


# ============================================================
# Case 6: 非反控 methodName — 验证 call_event_handler 无异常
# ============================================================
def test_unknown_method_name():
    """发送 eventAction 但 methodName 不在 event_handler 注册表中，
    验证 server 不崩溃，回复正常"""
    print("=" * 50)
    print("Case 6: 未知 methodName eventAction - server 应正常处理")
    print("=" * 50)

    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": "UNKNOWN_ACTION",
        "text": "未知 methodName 测试",
    }

    reply = send_event_action("unknown_method_test", params, timeout=5.0)
    # 即使 methodName 不在 event_handler 中，server 仍然应该回复 eventActionResult
    # call_event_handler 会查表，找不到就什么都不做，但 listener 仍然回复
    ok = reply is not None and reply.get("data", {}).get("methodName") == "unknown_method_test"

    if ok:
        print("Case 6 PASS: 未知 methodName 被 server 正确处理 (无 handler 调用，但回复正常)")
    else:
        print("Case 6 FAIL: 未知 methodName 处理异常, reply={}".format(reply))
    return ok


# ============================================================
# Case 7: common_sys_reversal_callback 详细参数验证
# ============================================================
def test_sys_callback_params_detail():
    """发送 common_sys_reversal_callback 并验证回复中的 params 与发送一致"""
    print("=" * 50)
    print("Case 7: 系统级回调参数一致性验证")
    print("=" * 50)

    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": RES_PLANNING_ENSURE,
        "text": "参数一致性测试：用户确认规划",
    }

    reply = send_event_action("common_sys_reversal_callback", params, timeout=5.0)
    ok = reply is not None
    if ok:
        reply_params = reply.get("data", {}).get("params", {})
        ok = (
            reply_params.get("viewId") == params["viewId"]
            and reply_params.get("resId") == params["resId"]
            and reply_params.get("text") == params["text"]
        )

    if ok:
        print("Case 7 PASS: 回复参数与发送完全一致")
    else:
        print("Case 7 FAIL: 回复参数不一致, reply={}".format(reply))
    return ok


# ============================================================
# Case 8: 连续高频发送压力测试
# ============================================================
def test_high_frequency():
    """快速连续发送 5 条 eventAction，验证 server 全部处理"""
    print("=" * 50)
    print("Case 8: 高频发送压力测试 (5条)")
    print("=" * 50)

    results = []
    for i in range(5):
        params = {
            "viewId": VIEW_ID_REVERSAL_CONTROL,
            "resId": "BUSY",
            "text": "高频测试 #{}".format(i + 1),
        }
        reply = send_event_action("common_sys_reversal_callback", params, timeout=5.0)
        results.append(reply)
        time.sleep(0.2)  # 短间隔

    ok = all(r is not None and r.get("data", {}).get("result") == "handled" for r in results)
    handled = sum(1 for r in results if r is not None and r.get("data", {}).get("result") == "handled")

    if ok:
        print("Case 8 PASS: 5条全部处理成功")
    else:
        print("Case 8 FAIL: 仅处理 {}/5 条".format(handled))
    return ok


# ============================================================
# 主测试入口
# ============================================================
def run_all_tests():
    """依次运行所有反控网络触发测试用例"""
    results = {}

    cases = [
        ("Case1:系统级回调网络触发", test_sys_callback_network),
        ("Case2:用户级反控网络触发", test_user_reversal_network),
        ("Case3:is_processing BUSY转发网络触发", test_busy_forward_network),
        ("Case4:多条eventAction顺序处理", test_sequential_network),
        ("Case5:无methodName eventAction忽略", test_no_method_name),
        ("Case6:未知methodName正常处理", test_unknown_method_name),
        ("Case7:系统级回调参数一致性", test_sys_callback_params_detail),
        ("Case8:高频发送压力测试", test_high_frequency),
    ]

    for name, func in cases:
        try:
            ok = func()
            results[name] = "PASS" if ok else "FAIL"
        except Exception as e:
            results[name] = "ERROR: {}".format(e)
            print("{} 异常: {}".format(name, e))
            import traceback
            traceback.print_exc()

    # 汇总
    print("")
    print("=" * 60)
    print("反控协议网络触发测试结果汇总")
    print("=" * 60)
    pass_count = 0
    for name, result in results.items():
        mark = "PASS" if result == "PASS" else "FAIL"
        if mark == "PASS":
            pass_count += 1
        print("  [{}] {}".format(mark, name))
    print("-" * 60)
    print("通过: {} / {}".format(pass_count, len(results)))
    print("=" * 60)

    return pass_count == len(results)


if __name__ == "__main__":
    all_pass = False
    try:
        if not HAS_WS_CLIENT:
            print("ERROR: 需要安装 websocket-client: pip install websocket-client")
            sys.exit(1)

        print("连接 RPA server: {}".format(WS_URL))
        trigger = _get_trigger_ws()
        if trigger is None:
            print("ERROR: 无法建立 WebSocket 连接，请确认 rpa_service.py 已启动")
            sys.exit(1)

        all_pass = run_all_tests()

    except Exception as e:
        print("测试异常: {}".format(e))
        import traceback
        traceback.print_exc()
    finally:
        close_trigger_ws()