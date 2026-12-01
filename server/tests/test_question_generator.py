import re

import pytest

from app.modules.content.generator import QuestionGenerator


def parse_stem(stem: str) -> tuple[int, str, int]:
    text = stem.replace("竖式计算：", "")
    match = re.fullmatch(r"(\d+) ([+−×÷]) (\d+) = \?", text)
    assert match, stem
    return int(match.group(1)), match.group(2), int(match.group(3))


def compute(a: int, op: str, b: int) -> int:
    if op == "+":
        return a + b
    if op == "−":
        return a - b
    if op == "×":
        return a * b
    return a // b


@pytest.mark.parametrize("question_type", ["oral", "vertical"])
@pytest.mark.parametrize("difficulty", [1, 2, 3, 4, 5])
def test_add100_is_deterministic_and_in_range(question_type: str, difficulty: int):
    generator = QuestionGenerator(seed=difficulty)
    for _ in range(30):
        question = generator.generate("add100", question_type, difficulty)
        a, op, b = parse_stem(question.stem)
        expected = compute(a, op, b)
        assert 0 <= expected <= 100
        assert question.standard_answer == str(expected)
        assert question.explanation
        if question_type == "vertical":
            assert question.stem.startswith("竖式计算：")
            assert question.explanation.startswith("相同数位对齐")


@pytest.mark.parametrize("question_type", ["oral", "vertical"])
@pytest.mark.parametrize("difficulty", [1, 2, 3, 4, 5])
def test_mul_table_answers(question_type: str, difficulty: int):
    generator = QuestionGenerator(seed=difficulty + 10)
    for _ in range(30):
        question = generator.generate("mul", question_type, difficulty)
        a, op, b = parse_stem(question.stem)
        expected = compute(a, op, b)
        assert question.standard_answer == str(expected)
        assert question.explanation
        if op == "÷":
            assert a % b == 0


def test_batch_has_unique_stems():
    generator = QuestionGenerator(seed=7)
    questions = generator.generate_batch("add100", "oral", 3, 30)
    stems = [question.stem for question in questions]
    assert len(stems) == len(set(stems)) == 30


def test_unsupported_inputs():
    generator = QuestionGenerator(seed=1)
    with pytest.raises(ValueError):
        generator.generate("length", "oral", 2)
    with pytest.raises(ValueError):
        generator.generate("add100", "judge", 2)
    with pytest.raises(ValueError):
        generator.generate("add100", "oral", 6)
