"""敏感内容检查与 AI 出题解析的单元测试（不调用模型、不访问数据库）。"""

import pytest

from app.agents.question_drafter import _parse
from app.common.moderation import find_sensitive, parse_words


def test_default_words_blocked():
    assert find_sensitive("这道题真是傻逼") == "傻逼"
    assert find_sensitive("请把 fuck 去掉") is not None


def test_normal_text_passes():
    assert find_sensitive("这道题的解析看不懂") is None
    assert find_sensitive("") is None


def test_fullwidth_and_spaces_normalized():
    # 全角/空格插入不应绕过检查
    assert find_sensitive("傻 逼 题 目") == "傻逼"


def test_custom_words_override():
    words = parse_words("笨蛋、马虎")
    assert words == ("笨蛋", "马虎")
    assert find_sensitive("真是个笨蛋", words) == "笨蛋"
    # 自定义词表生效时，默认词不再拦截
    assert find_sensitive("傻逼", words) is None


def test_empty_config_falls_back_to_default():
    assert parse_words(None) != ()
    assert parse_words("   ") != ()
    assert "傻逼" in parse_words("")


def test_drafter_parse_strips_code_fence():
    raw = '```json\n{"stem":"1+1=?","options":null,"standard_answer":"2","explanation":"1 加 1 等于 2"}\n```'
    data = _parse(raw)
    assert data["stem"] == "1+1=?"
    assert data["standard_answer"] == "2"
    assert data["options"] is None


def test_drafter_parse_rejects_non_object():
    with pytest.raises(Exception):
        _parse("[1, 2, 3]")