# -*- coding:utf-8 -*-
"""MCP 工具定义"""
from typing import Optional

# 检查 LangChain 是否可用
try:
    from fastmcp import FastMCP
    from langchain_core.runnables import RunnableLambda
    HAS_MCP = True
except ImportError:
    HAS_MCP = False
    FastMCP = object
    RunnableLambda = object

from agent_service.agent.reversal_manager import (
    get_reversal_manager,
    VIEW_ID_REVERSAL_CONTROL,
    RES_ASK_LARGE_MODE,
    RES_PLANNING_ENSURE,
    RES_PLANNING_REPLAY,
)
from agent_service.agent.engine_context_adapter import get_engine_context_adapter


def create_mcp_server() -> Optional[object]:
    """创建 MCP Server (如果没有安装 mcp 库则返回 None)"""
    if not HAS_MCP:
        print("[MCP] mcp 库未安装，无法创建 MCP Server")
        return None

    mcp = FastMCP("RPA Smart Tools")

    # ---------------------------------------------------------------
    # 工具: 自主任务执行
    # ---------------------------------------------------------------
    @mcp.tool()
    def trigger_rpa_autonomous_task(instruction: str) -> dict:
        """
        复杂业务自动化工具。接收自然语言指令，由内部子 Agent 自主拆解并执行。

        Args:
            instruction: 自然语言指令，如 "帮我打开淘宝并截图"

        Returns:
            执行结果 dict，包含 status、message、execution_log
        """
        try:
            from agent_service.agent.sub_agent import SubAgentState, internal_sub_agent

            initial_state = SubAgentState(
                instruction=instruction,
                steps=[],
                current_step_index=0,
                logs=[],
                result=None,
                need_reversal=False,
                reversal_result=None,
            )

            # 同步执行 LangChain LCEL 工作流
            final_state = internal_sub_agent.invoke(initial_state)

            return {
                "status": "success",
                "message": final_state.get("result", "执行完成"),
                "execution_log": final_state.get("logs", []),
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "execution_log": [],
            }

    # ---------------------------------------------------------------
    # 工具: 系统级反控触发
    # ---------------------------------------------------------------
    @mcp.tool()
    def trigger_sys_reversal(res_id: str, text: str) -> dict:
        """
        触发系统级反控回调。

        Args:
            res_id: 资源 ID，如 BUSY、ASK_LARGE_MODE
            text: 反控文本内容

        Returns:
            执行结果
        """
        manager = get_reversal_manager()
        result = manager.trigger_sys_reversal(res_id, text, source="mcp")
        return result

    # ---------------------------------------------------------------
    # 工具: 用户级反控触发
    # ---------------------------------------------------------------
    @mcp.tool()
    def trigger_user_reversal(res_id: str, text: str) -> dict:
        """
        触发用户级反控事件，唤醒等待中的 wait_for_user_reversal。

        Args:
            res_id: 资源 ID，如 ASK_LARGE_MODE、EVENT_PLANNING_ENSURE
            text: 反控文本内容

        Returns:
            执行结果
        """
        manager = get_reversal_manager()
        result = manager.trigger_user_reversal(res_id, text, source="mcp")
        return result

    # ---------------------------------------------------------------
    # 工具: 查询引擎状态
    # ---------------------------------------------------------------
    @mcp.tool()
    def query_engine_status() -> dict:
        """
        查询引擎服务连接状态。

        Returns:
            引擎状态信息
        """
        adapter = get_engine_context_adapter()
        connected = adapter.is_connected() if adapter else False
        return {
            "connected": connected,
            "target_id": adapter.target_id if adapter else None,
        }

    # ---------------------------------------------------------------
    # 工具: 查询反控事件历史
    # ---------------------------------------------------------------
    @mcp.tool()
    def list_reversal_events(limit: int = 20) -> list:
        """
        查询反控事件历史。

        Args:
            limit: 返回最近的事件数量，默认 20

        Returns:
            事件列表
        """
        manager = get_reversal_manager()
        return manager.get_event_history(limit=limit)

    # ---------------------------------------------------------------
    # 工具: 注册系统回调
    # ---------------------------------------------------------------
    @mcp.tool()
    def register_system_callback(callback_name: str) -> dict:
        """
        注册一个系统级回调示例（用于测试）。

        Args:
            callback_name: 回调函数名

        Returns:
            注册结果
        """
        def example_callback(params):
            print("[MCP系统回调] 收到: {}".format(params))

        manager = get_reversal_manager()
        ok = manager.add_system_callback(example_callback)
        return {
            "ok": ok,
            "callback_name": callback_name,
            "message": "注册成功" if ok else "注册失败",
        }

    return mcp


# 创建全局 MCP Server 实例
_mcp_server = None


def get_mcp_server():
    """获取全局 MCP Server 实例"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = create_mcp_server()
    return _mcp_server