from __future__ import annotations

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from . import AIUnavailable
from .providers import build_text_model

_SYSTEM_PROMPT = """
你是“乐学萌宠”的学习总结助手，面向小学二年级学生的家长。
只输出 JSON：{"summary": "80–150 字的中文总结", "suggestions": ["建议1", "建议2"]}
规则：
1. 只依据给定的统计数据，不编造没有出现的学习记录。
2. 不宣称提高成绩，不使用“确保”“一定”“保证”等表述。
3. 语气温和、具体，建议 2–3 条，家长可以直接执行。
4. 不出现真实姓名等隐私信息，只谈学习行为与知识掌握。
"""


def _parse_summary(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", (text or "").strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    data = json.loads(cleaned)
    summary = str(data.get("summary") or "").strip()
    raw_suggestions = data.get("suggestions") or []
    suggestions = [str(item).strip() for item in raw_suggestions if str(item).strip()]
    if not summary or not suggestions:
        raise ValueError("模型未返回有效总结")
    return {"summary": summary, "suggestions": suggestions[:3]}


async def generate_learning_summary(*, period: str, stats: dict) -> dict:
    """用 LangChain 调用文本模型生成学习总结；失败时抛 AIUnavailable 由调用方降级。"""
    model = build_text_model()
    human = f"""
统计周期：{period}
完成任务天数：{stats["completed_tasks"]}
作答题目数：{stats["total_answered"]}
首答正确率：{round(float(stats["first_rate"]) * 100)}%
待复习错题：{stats["wrong_count"]}
"""
    try:
        response = await model.ainvoke(
            [SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=human)]
        )
    except Exception as exc:  # 模型不可用、超时等
        raise AIUnavailable("学习总结模型调用失败") from exc

    content = response.content
    if isinstance(content, list):
        content = "".join(str(item) for item in content)
    try:
        return _parse_summary(str(content))
    except Exception as exc:
        raise AIUnavailable("学习总结模型输出格式不正确") from exc