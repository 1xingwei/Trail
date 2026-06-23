"""LangChain Agent 核心 (langchain 1.3+) — 懒加载"""
from langchain.agents import create_agent
from ..core.llm import get_llm
from .tools import TOOLS
from .prompts import SYSTEM_PROMPT

_agent_graph = None


def get_agent():
    """获取 Agent graph（懒加载）"""
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = create_agent(
            model=get_llm(),
            tools=TOOLS,
            system_prompt=SYSTEM_PROMPT,
        )
    return _agent_graph
