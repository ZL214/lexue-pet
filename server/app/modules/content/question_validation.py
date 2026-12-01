import re
from typing import Any

from .exceptions import InvalidQuestion

ALLOWED_QUESTION_TYPES = {"oral", "choice", "judge", "vertical", "application"}
_NUMERIC_RE = re.compile(r"^\d+(\.\d+)?$")
_JUDGE_TRUE = {"true", "对", "正确", "√", "1", "是"}
_JUDGE_FALSE = {"false", "错", "错误", "×", "x", "0", "否"}


def validate_question_payload(
    *,
    question_type: str,
    difficulty: int,
    stem: str,
    options: dict[str, str] | None,
    standard_answer: str,
    explanation: str,
) -> dict[str, Any]:
    question_type = question_type.strip()
    if question_type not in ALLOWED_QUESTION_TYPES:
        raise InvalidQuestion("题型不合法")
    if not 1 <= int(difficulty) <= 5:
        raise InvalidQuestion("难度必须在 1–5 之间")

    stem = stem.strip()
    explanation = explanation.strip()
    standard_answer = standard_answer.strip()
    if not stem:
        raise InvalidQuestion("题干不能为空")
    if len(stem) > 2000:
        raise InvalidQuestion("题干不能超过 2000 字")
    if not explanation:
        raise InvalidQuestion("解析不能为空")
    if len(explanation) > 5000:
        raise InvalidQuestion("解析不能超过 5000 字")

    normalized_options: dict[str, str] | None = None
    if question_type == "choice":
        if not options:
            raise InvalidQuestion("选择题必须填写选项")
        normalized_options = {
            str(key).strip().upper(): str(value).strip()
            for key, value in options.items()
            if str(value).strip()
        }
        if not 2 <= len(normalized_options) <= 6:
            raise InvalidQuestion("选择题需要 2–6 个选项")
        answer = standard_answer.upper()
        if answer not in normalized_options:
            raise InvalidQuestion("选择题答案必须是选项字母")
    elif question_type == "judge":
        answer = standard_answer.lower()
        if answer in _JUDGE_TRUE:
            answer = "true"
        elif answer in _JUDGE_FALSE:
            answer = "false"
        else:
            raise InvalidQuestion("判断题答案只能填 true 或 false")
        if options:
            raise InvalidQuestion("判断题不需要选项")
    else:
        if options:
            raise InvalidQuestion("非选择题不需要选项")
        if not _NUMERIC_RE.fullmatch(standard_answer):
            raise InvalidQuestion("口算、竖式、应用题的答案只能填数字（不要带单位）")
        answer = standard_answer

    return {
        "question_type": question_type,
        "difficulty": int(difficulty),
        "stem": stem,
        "options_json": normalized_options,
        "standard_answer": answer,
        "explanation": explanation,
        "tutoring_only": 1 if question_type == "application" else 0,
    }
