# -*- coding:utf-8 -*-
"""
LangChain LCEL Sub Agent — 子 Agent 工作流 (LangChain Expression Language)

职责:
  - planner: 接收自然语言指令，拆解为具体步骤 (调用 GLM-5.1 LLM)
  - executor: 循环执行每个步骤，调用底层引擎
  - reversal_handler: 处理反控回调 (等待用户指令或系统打断)

架构: 使用 LangChain LCEL (LangChain Expression Language)
  - RunnableLambda: 创建可运行节点
  - RunnableSequence: 链式组合

兼容: Python 3.9+ (无需 LangGraph)
"""
import json
import time
from typing import Any, Dict, List, Optional

from langchain_core.runnables import RunnableLambda
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from agent_service.core.config import settings
from agent_service.agent.reversal_manager import (
    get_reversal_manager,
    RES_ASK_LARGE_MODE,
    RES_PLANNING_ENSURE,
    RES_PLANNING_REPLAY,
    VIEW_ID_REVERSAL_CONTROL,
)


# ==========================
# LLM 客户端初始化
# ==========================
def _get_llm_client() -> ChatOpenAI:
    """获取 LLM 客户端 (GLM-5)"""
    return ChatOpenAI(
        base_url=settings.LLM_BASE_URL,
        api_key=settings.LLM_API_KEY,
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        request_timeout=60,
    )


# ==========================
# 1. 定义子 Agent 状态
# ==========================
class SubAgentState(dict):
    """
    子 Agent 状态字典。

    使用 dict 替代 TypedDict，完全兼容 LCEL。
    字段说明:
      - instruction: 上层下发的自然语言指令
      - steps: LLM 拆解后的步骤列表
      - current_step_index: 当前执行到第几步
      - logs: 执行日志列表
      - result: 最终返回结果
      - need_reversal: 是否需要等待反控回调
      - reversal_result: 反控回调结果
    """
    def __init__(self, instruction: str = "", **kwargs):
        super().__init__(**kwargs)
        self["instruction"] = instruction
        self["steps"] = kwargs.get("steps", [])
        self["current_step_index"] = kwargs.get("current_step_index", 0)
        self["logs"] = kwargs.get("logs", [])
        self["result"] = kwargs.get("result")
        self["need_reversal"] = kwargs.get("need_reversal", False)
        self["reversal_result"] = kwargs.get("reversal_result")


# ==========================
# 2. 规划节点 (调用 LLM)
# ==========================
def _planner_fn(state: SubAgentState) -> SubAgentState:
    """
    规划节点：调用 GLM-5.1 LLM 进行意图理解与任务拆解。
    """
    instruction = state.get("instruction", "")
    print("[SubAgent-规划层] 正在调用 GLM-5.1 分析指令: {}".format(instruction))

    # 调用 LLM 进行任务拆解
    try:
        llm = _get_llm_client()

        # 构建提示词
        system_prompt = """你是一个 RPA 任务规划专家。根据用户输入的自然语言指令，将其拆解为具体的执行步骤。

要求:
1. 每个步骤应该是可执行的原子操作
2. 步骤要简洁明了
3. 返回 JSON 格式的步骤列表

返回格式:
{"steps": ["步骤1", "步骤2", "步骤3", ...]}"""

        user_prompt = f"用户指令: {instruction}\n请拆解为执行步骤:"

        # 调用 LLM
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])

        # 解析 LLM 返回的步骤
        try:
            # 尝试解析 JSON
            content = response.content
            # 去除可能的 markdown 代码块标记
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content.strip())
            steps = result.get("steps", [])

            if not steps:
                # JSON 解析失败，回退到占位逻辑
                print("[SubAgent-规划层] LLM 返回格式异常，使用占位规划")
                steps = _placeholder_plan(instruction)
        except (json.JSONDecodeError, AttributeError):
            # 解析失败，回退到占位逻辑
            print("[SubAgent-规划层] LLM 返回非 JSON，使用占位规划")
            steps = _placeholder_plan(instruction)

    except Exception as e:
        # LLM 调用失败，回退到占位逻辑
        print("[SubAgent-规划层] LLM 调用失败: {}，使用占位规划".format(e))
        steps = _placeholder_plan(instruction)

    state["steps"] = steps
    state["current_step_index"] = 0
    state["logs"] = state.get("logs", [])
    state["logs"].append("任务拆解完成 ({} 步)，准备开始执行...".format(len(steps)))
    state["need_reversal"] = False
    state["reversal_result"] = None
    state["result"] = None
    return state


def _placeholder_plan(instruction: str) -> List[str]:
    """占位规划函数：根据指令关键词生成步骤"""
    instruction_lower = instruction.lower()

    if "打开" in instruction_lower and ("淘宝" in instruction_lower or "app" in instruction_lower):
        return ["连接设备", "启动淘宝APP", "等待首页加载完成", "确认操作成功"]
    elif "报表" in instruction_lower or "导出" in instruction_lower:
        return ["打开ERP系统", "导航至财务模块", "点击导出报表按钮", "下载文件到本地"]
    elif "截图" in instruction_lower or "截屏" in instruction_lower:
        return ["连接设备", "导航至目标页面", "执行截图操作", "返回截图路径"]
    elif "点击" in instruction_lower:
        return ["定位目标元素", "执行点击操作", "等待操作反馈"]
    else:
        # 默认拆解
        return ["分析指令意图", "执行核心操作", "验证执行结果", "返回操作结果"]


# ==========================
# 3. 执行节点
# ==========================
def _executor_fn(state: SubAgentState) -> SubAgentState:
    """
    执行节点：循环调用底层自动化引擎。

    在每个关键步骤前，可以触发用户级反控等待用户确认。
    """
    steps = state.get("steps", [])
    idx = state.get("current_step_index", 0)
    logs = state.get("logs", [])

    if idx >= len(steps):
        state["result"] = "所有步骤执行完毕！日志: {}".format(logs)
        return state

    step = steps[idx]
    print("[SubAgent-执行层] 执行第{}步: {}".format(idx + 1, step))

    # 【核心】在这里调用底层 RPA 引擎 SDK
    # 通过 engine_adapter 或直接调用 engine_service 的 API
    # 当前使用模拟执行
    time.sleep(0.3)  # 模拟自动化操作耗时

    logs.append("成功执行: {}".format(step))
    state["logs"] = logs
    state["current_step_index"] = idx + 1
    return state


# ==========================
# 4. 反控回调节点
# ==========================
def _reversal_handler_fn(state: SubAgentState) -> SubAgentState:
    """
    反控回调节点：在需要用户确认时阻塞等待。

    如果 need_reversal=True，调用 reversal_manager.wait_for_user_reversal。
    """
    logs = state.get("logs", [])

    print("[SubAgent-反控层] 等待用户反控确认...")

    reversal_manager = get_reversal_manager()
    # 调用阻塞等待
    result = reversal_manager.wait_for_user_reversal(timeout_seconds=30.0)

    if result:
        res_id = result.get("resId", "")
        text = result.get("text", "")
        logs.append("收到用户反控: resId={} text={}".format(res_id, text))
        state["logs"] = logs
        state["reversal_result"] = result

        if res_id == RES_PLANNING_ENSURE:
            # 用户确认规划，继续执行
            state["need_reversal"] = False
        elif res_id == RES_PLANNING_REPLAY:
            # 用户要求重规划，重新调用 LLM
            state["need_reversal"] = False
            state["current_step_index"] = 0
            # 重新调用 LLM 规划
            try:
                llm = _get_llm_client()
                system_prompt = """你是一个 RPA 任务规划专家。根据用户输入的自然语言指令，将其拆解为具体的执行步骤。

要求:
1. 每个步骤应该是可执行的原子操作
2. 步骤要简洁明了
3. 返回 JSON 格式的步骤列表

返回格式:
{"steps": ["步骤1", "步骤2", "步骤3", ...]}"""
                user_prompt = f"用户指令: {text}\n请重新拆解执行步骤:"
                response = llm.invoke([
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt)
                ])
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]
                result = json.loads(content.strip())
                state["steps"] = result.get("steps", [])
                logs.append("已重新规划，生成 {} 步".format(len(state["steps"])))
            except Exception as e:
                print("[SubAgent-反控层] 重新规划失败: {}".format(e))
                state["steps"] = _placeholder_plan(text)
    else:
        logs.append("用户反控等待超时")
        state["logs"] = logs
        state["reversal_result"] = None
        state["result"] = "用户反控等待超时，任务终止"

    return state


# ==========================
# 5. 构建完整的 Agent 循环
# ==========================
def _build_agent() -> RunnableLambda:
    """
    构建完整的 LCEL Agent。

    工作流:
      1. planner: 调用 GLM-5.1 规划步骤
      2. executor_loop: 执行步骤循环，直到完成或需要反控
      3. 如果 need_reversal，进入 reversal_handler
    """
    from langchain_core.runnables import RunnableLambda, RunnableSequence

    # Planner: 规划步骤 (调用 LLM)
    planner = RunnableLambda(_planner_fn)

    # 执行循环: 反复执行直到完成
    def _run_loop(state: SubAgentState) -> SubAgentState:
        """执行步骤循环，直到完成或需要反控"""
        steps = state.get("steps", [])
        idx = state.get("current_step_index", 0)
        logs = state.get("logs", [])

        while idx < len(steps):
            step = steps[idx]
            print("[SubAgent-执行层] 执行第{}步: {}".format(idx + 1, step))

            # 模拟执行
            time.sleep(0.3)

            logs.append("成功执行: {}".format(step))
            idx += 1

            # 检查是否需要反控
            if state.get("need_reversal", False):
                state["current_step_index"] = idx
                state["logs"] = logs
                return state

        state["current_step_index"] = idx
        state["logs"] = logs
        state["result"] = "所有步骤执行完毕！日志: {}".format(logs)
        return state

    loop = RunnableLambda(_run_loop)

    # 组合: planner -> loop
    agent = planner | loop

    return agent


# 创建全局 agent 实例
internal_sub_agent = _build_agent()


# ==========================
# 6. 便捷函数: 同步执行
# ==========================
def invoke_agent(instruction: str) -> Dict[str, Any]:
    """
    同步执行 Agent 任务。

    Args:
        instruction: 自然语言指令

    Returns:
        执行结果字典
    """
    initial_state = SubAgentState(
        instruction=instruction,
        steps=[],
        current_step_index=0,
        logs=[],
        result=None,
        need_reversal=False,
        reversal_result=None,
    )

    # 同步调用
    final_state = internal_sub_agent.invoke(initial_state)
    return final_state


__all__ = [
    "SubAgentState",
    "planner_node",
    "executor_node",
    "reversal_handler_node",
    "internal_sub_agent",
    "invoke_agent",
    "_get_llm_client",
]