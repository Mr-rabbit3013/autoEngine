# -*- coding:utf-8 -*-
"""
RPA Agent Service — 智能体服务主入口

【独立进程模式】
  此入口用于独立运行 Agent 服务（不与引擎同进程）。

【进程内模式】
  当 Agent 融入引擎 Server 时，应使用 agent_service.main.create_app()
  工厂函数创建 FastAPI 应用，并在独立线程中运行。

启动方式:
  1. 独立模式: python agent_service.py
  2. 进程内模式: 见 rpa_service.py 中的 Agent 线程启动逻辑

环境变量:
  AGENT_PORT        Agent 服务端口 (默认 8000)
  AGENT_HOST        Agent 服务监听地址 (默认 0.0.0.0)
"""
from agent_service.main import main

if __name__ == "__main__":
    main()