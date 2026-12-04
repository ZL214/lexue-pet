"""AI 题目草稿：用本地文本模型按知识点/题型/难度生成一道客观题。

定位：只生成**草稿**，不直接入库；管理端审核（可编辑）后再调用创建接口入库，
符合需求「大模型生成内容经校验或审核后进入题库」与「AI 不直接决定判分」。
"""

from __future__ import annotations

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from . import AIUnavailable
from .providers import build_text_model

_TYPE_LABEL = {
    "oral": "口算填空（答案必须是纯数字）",
    "vertical": "竖式计算（答案必须是纯数字）",
    "choice": "单项选择题（2–4 个选项 A/B/C/D，答案必须是选项字母）",
    "judge": "判断题（答案必须是 true 或 false）",
    "application": "应用题（只用于辅导，答案必须是纯数字）",
}

_SYSTEM_PROMPT = """
你是小学二年级数学题库编辑。只输出 JSON，不要 Markdown、不要解释。
字段：
{
  "stem": "题干（简洁、无歧义、适合二年级）",
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."} 或 null,
  "standard_answer": "标准答案",
  "explanation": "分步解析，30–80 字，面向二年级学生"
}
规则：
1. 答案必须唯一、可机械校验；口算/竖式/应用题答案只写数字，不带单位。
2. 选择题选项 2–4 个，standard_answer 必须是选项字母（A/B/C…）。
3. 判断题 options 为 null，standard_answer 只能是 true 或 false。
4. 不出现真实姓名、昵称、地名等个人信息。
5. 不使用「约」以外的模糊表述，不出超纲内容。
"""


def _parse(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", (text or "").strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("模型未返回对象")
    return {
        "stem": str(data.get("stem") or "").strip(),
        "options": data.get("options"),
        "standard_answer": str(data.get("standard_answer") or "").strip(),
        "explanation": str(data.get("explanation") or "").strip(),
    }


async def draft_question(
    *, knowledge_point_name: str, question_type: str, difficulty: int
) -> dict:
    model = build_text_model()
    label = _TYPE_LABEL.get(question_type, question_type)
    human = (
        f"知识点：{knowledge_point_name}\n"
        f"题型：{label}\n"
        f"难度：{difficulty}（1 最简单，5 最难，面向小学二年级）\n"
        "请生成一道题。"
    )
    try:
        response = await model.ainvoke(
            [SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=human)]
        )
    except Exception as exc:
        raise AIUnavailable("AI 出题模型调用失败") from exc

    content = response.content
    if isinstance(content, list):
        content = "".join(str(item) for item in content)
    try:
        draft = _parse(str(content))
    except Exception as exc:
        raise AIUnavailable("AI 出题模型输出格式不正确") from exc
    if not draft["stem"] or not draft["standard_answer"] or not draft["explanation"]:
        raise AIUnavailable("AI 出题模型未返回完整字段")
    return draft