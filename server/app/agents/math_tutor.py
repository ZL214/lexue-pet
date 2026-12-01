from __future__ import annotations

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from . import AIUnavailable
from .providers import build_text_model

_SYSTEM_PROMPT = """
你是“乐学萌宠”的二年级数学辅导老师。
只输出 JSON：{"steps": ["第一步提示", "第二步提示", "第三步提示"]}。
规则：
1. 面向二年级学生，语言简短、温柔、具体。
2. 只给 1–3 步提示，不直接说出最终答案，不代替学生完成计算。
3. 优先使用提供的学习资料；资料不足时用二年级能理解的方法。
4. 不评判孩子，不使用“笨”“错得离谱”等负面表达。
"""


def _parse_steps(text: str) -> list[str]:
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            steps = data.get("steps")
        else:
            steps = data
        if isinstance(steps, list):
            result = [str(item).strip() for item in steps if str(item).strip()]
            if result:
                return result[:3]
    except json.JSONDecodeError:
        pass
    lines = [
        re.sub(r"^[\d一二三四五、.．\s]+", "", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]
    return [line for line in lines if line][:3]


async def generate_step_hints(
    *,
    question_text: str,
    student_question: str,
    materials: list[dict],
) -> list[str]:
    model = build_text_model()
    context = "\n\n".join(
        f"资料：{item.get('title')}\n{item.get('text')}" for item in materials
    )
    human = f"""
题目/确认文本：
{question_text}

学生的问题：
{student_question}

可参考资料：
{context or "（暂无检索资料）"}

请生成 1–3 步提示，不要直接给出最终答案。
"""
    try:
        response = await model.ainvoke(
            [SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=human)]
        )
    except Exception as exc:
        raise AIUnavailable("辅导模型调用失败") from exc
    content = response.content
    if isinstance(content, list):
        content = "".join(str(item) for item in content)
    steps = _parse_steps(str(content))
    if not steps:
        raise AIUnavailable("辅导模型未返回有效步骤")
    return steps
