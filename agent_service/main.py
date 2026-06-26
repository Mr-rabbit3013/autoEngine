# -*- coding:utf-8 -*-
"""
Agent Service — FastAPI 应用工厂

创建 Agent 服务的 FastAPI 应用实例。

在引擎进程内运行时:
  - 不再需要通过 WebSocket 连接引擎 (EngineBridgeClient)
  - 直接使用 EngineContextAdapter 访问引擎上下文
  - 反控通过 client_device_manager 的原生机制处理
"""
import os
import sys

# 确保 agent_service 包可被导入
_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_service.core.config import settings


def create_app() -> FastAPI:
    """
    创建 Agent Service FastAPI 应用实例。

    返回的 app 可通过 uvicorn.run(app, ...) 或 app.mount() 挂载到其他服务。

    Returns:
        FastAPI 应用实例
    """

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        """服务生命周期管理"""
        # ---- 启动阶段 ----
        print("=" * 50)
        print("RPA Agent Service 启动中...")
        print("=" * 50)

        # 初始化 EngineContextAdapter（进程内引擎上下文适配器）
        # 注意：不再需要通过 WebSocket 连接引擎，引擎与 Agent 同进程
        from agent_service.agent.engine_context_adapter import get_engine_context_adapter
        adapter = get_engine_context_adapter()

        # 尝试连接（检查引擎上下文是否就绪）
        connect_ok = adapter.connect(timeout=5.0)
        if connect_ok:
            print("引擎上下文已就绪，Agent 服务可直接访问引擎")
        else:
            print("警告: 引擎上下文尚未就绪，Agent 服务仍可运行，但部分功能受限")

        # 创建 ReversalControlManager
        from agent_service.agent.reversal_manager import get_reversal_manager
        manager = get_reversal_manager(engine_adapter=adapter)

        # 注册默认系统级回调（输出到日志）
        def _default_sys_callback(params):
            res_id = params.get("resId", "")
            text = params.get("text", "")
            print("[系统级反控回调] resId={} text={}".format(
                res_id, text[:200] if text else ""))

        manager.add_system_callback(_default_sys_callback)

        print("RPA Agent Service 启动完成")
        print("  API 文档: http://127.0.0.1:{}/docs".format(settings.APP_PORT))
        print("  MCP 端点: http://127.0.0.1:{}/mcp".format(settings.APP_PORT))
        print("=" * 50)

        yield

        # ---- 关闭阶段 ----
        print("RPA Agent Service 关闭中...")
        from agent_service.agent.reversal_manager import reset_reversal_manager
        from agent_service.agent.engine_context_adapter import reset_engine_context_adapter
        reset_reversal_manager()
        reset_engine_context_adapter()
        print("RPA Agent Service 已关闭")

    # ==========================
    # 创建 FastAPI 应用
    # ==========================
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="RPA 智能体服务 — 反控事件管理 + 自然语言任务 + MCP 工具 (进程内模式)",
        debug=settings.APP_DEBUG,
        lifespan=lifespan,
    )

    # CORS 配置
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册 REST API 路由
    from agent_service.api.v1.router import api_router
    app.include_router(api_router, prefix="/api/v1")

    # ==========================
    # 挂载 MCP Server
    # ==========================
    try:
        from agent_service.mcp.tools import get_mcp_server
        _mcp = get_mcp_server()
        if _mcp is not None:
            app.mount("/mcp", _mcp.http_app())
            print("MCP Server 已挂载到 /mcp")
        else:
            print("MCP Server 未创建 (缺少依赖库)")
    except Exception as e:
        print("MCP Server 挂载失败: {}".format(e))

    # ==========================
    # 根路径和健康检查
    # ==========================
    @app.get("/", summary="服务根路径")
    async def root():
        """返回服务基本信息"""
        from agent_service.agent.engine_context_adapter import get_engine_context_adapter
        adapter = get_engine_context_adapter()
        return {
            "service": settings.APP_NAME,
            "version": "1.0.0",
            "description": "RPA 智能体服务 (进程内模式)",
            "api_docs": "/docs",
            "mcp_endpoint": "/mcp",
            "engine_connected": adapter.is_connected() if adapter else False,
        }

    @app.get("/health", summary="健康检查")
    async def health_check():
        """服务健康检查"""
        from agent_service.agent.engine_context_adapter import get_engine_context_adapter
        from agent_service.agent.reversal_manager import get_reversal_manager
        adapter = get_engine_context_adapter()
        manager = get_reversal_manager()
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "engine_connected": adapter.is_connected() if adapter else False,
            "sys_callbacks_count": len(manager.get_system_callbacks()) if manager else 0,
        }

    return app


# ------------------------------------------------------------------
# 直接运行入口
# ------------------------------------------------------------------
def main():
    """直接运�� Agent 服务（独立进程模式）"""
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description="RPA Agent Service")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("AGENT_PORT", settings.APP_PORT)),
        help="Agent 服务端口 (默认 8000)",
    )
    parser.add_argument(
        "--host",
        default=settings.APP_HOST,
        help="Agent 服务监听地址 (默认 0.0.0.0)",
    )
    args = parser.parse_args()

    app = create_app()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()