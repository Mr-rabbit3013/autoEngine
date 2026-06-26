# -*- coding:utf-8 -*-
"""自然语言任务 API 端点"""
import asyncio
import uuid

from fastapi import APIRouter, HTTPException

from agent_service.schemas.task import AgentTaskRequest, AgentTaskResponse
from agent_service.agent.sub_agent import SubAgentState, internal_sub_agent

router = APIRouter()


@router.post("/task", response_model=AgentTaskResponse, summary="提交自然语言任务")
async def submit_agent_task(req: AgentTaskRequest):
    """
    接收自然语言指令，由内部子 Agent 自主拆解并执行。

    子 Agent 工作流 (LangChain LCEL):
      1. planner: 拆解指令为步骤 (预留 LLM 占位)
      2. executor: 循环执行每个步骤
      3. reversal_handler: 在需要时等待用户确认

    Args:
        req: 包含自然语言指令的请求

    Returns:
        执行结果，包含 status、message、execution_log
    """
    task_id = "agent_{}".format(uuid.uuid4().hex[:12])

    try:
        initial_state = SubAgentState(
            instruction=req.instruction,
            steps=[],
            current_step_index=0,
            logs=[],
            result=None,
            need_reversal=False,
            reversal_result=None,
        )

        # 同步执行 LangChain LCEL 工作流
        final_state = internal_sub_agent.invoke(initial_state)

        return AgentTaskResponse(
            task_id=task_id,
            status="success",
            message=final_state.get("result", "执行完成"),
            execution_log=final_state.get("logs", []),
        )

    except Exception as e:
        return AgentTaskResponse(
            task_id=task_id,
            status="error",
            message="任务执行异常: {}".format(str(e)),
            execution_log=[],
        )