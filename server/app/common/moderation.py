"""基础敏感内容检查。

用途：家长提交的题目与反馈属于用户生成内容，入库前做一次轻量用语检查，
命中时拒绝并留审计（需求「内容与运行管理」中的敏感内容处理）。
实现说明：默认词表内置（演示规模），可由规则配置 `content.sensitive_words`
用逗号/顿号/空格分隔覆盖；后续可替换为词库服务或模型分类，不影响调用方。
"""

from __future__ import annotations

import re

_DEFAULT_WORDS: tuple[str, ...] = (
    "傻逼",
    "操你",
    "去死",
    "滚蛋",
    "fuck",
    "shit",
)

_SPLIT = re.compile(r"[,，、\s]+")


def parse_words(raw: object) -> tuple[str, ...]:
    """把规则配置里的词串解析成词元组；空/非法时回退默认词表。"""
    if not isinstance(raw, str) or not raw.strip():
        return _DEFAULT_WORDS
    words = tuple(item.strip() for item in _SPLIT.split(raw.strip()) if item.strip())
    return words or _DEFAULT_WORDS


def find_sensitive(text: str, words: tuple[str, ...] | None = None) -> str | None:
    """返回命中的第一个敏感词；未命中返回 None。"""
    if not text:
        return None
    normalized = re.sub(r"\s+", "", text).lower()
    for word in words or _DEFAULT_WORDS:
        if word and word.lower() in normalized:
            return word
    return None