from __future__ import annotations

import random
from dataclasses import dataclass

_CN_DIGITS = "零一二三四五六七八九"
_ADD100_OPS = ("+", "−")


@dataclass(frozen=True)
class GeneratedQuestion:
    knowledge_point_code: str
    question_type: str
    difficulty: int
    stem: str
    standard_answer: str
    explanation: str


def _cn_number(value: int) -> str:
    if value < 0 or value > 99:
        raise ValueError("口诀数字超出范围")
    if value < 10:
        return _CN_DIGITS[value]
    tens, ones = divmod(value, 10)
    return ("十" if tens == 1 else f"{_CN_DIGITS[tens]}十") + (
        "" if ones == 0 else _CN_DIGITS[ones]
    )


def _multiplication_rhyme(a: int, b: int) -> str:
    small, large = sorted((a, b))
    product = small * large
    return (
        f"{_CN_DIGITS[small]}{_CN_DIGITS[large]}"
        f"{'得' if product < 10 else ''}{_cn_number(product)}"
    )


def _add_explanation(a: int, b: int) -> str:
    total = a + b
    if a < 10 and b < 10:
        if total < 10:
            return f"{a} + {b} = {total}。"
        return f"个位 {a} + {b} = {total}，满十向十位进 1，写 {total % 10}，所以是 {total}。"

    ones_sum = (a % 10) + (b % 10)
    carry, ones = divmod(ones_sum, 10)
    a_tens, b_tens = a // 10, b // 10
    tens_total = a_tens + b_tens + carry

    parts = [f"个位 {a % 10} + {b % 10} = {ones_sum}", f"写 {ones}"]
    if carry:
        parts[-1] += f" 向十位进 {carry}"
    if a_tens and b_tens:
        tens_expr = f"十位 {a_tens} + {b_tens}"
    elif a_tens:
        tens_expr = f"十位 {a_tens}"
    else:
        tens_expr = f"十位 {b_tens}"
    if carry:
        if a_tens and b_tens:
            parts.append(f"{tens_expr} + {carry} = {tens_total}")
        else:
            parts.append(f"{tens_expr} + 进位 {carry} = {tens_total}")
    elif a_tens or b_tens:
        if a_tens and b_tens:
            parts.append(f"{tens_expr} = {tens_total}")
        else:
            parts.append(f"十位是 {tens_total}")
    return "；".join(parts) + f"，所以是 {total}。"


def _sub_explanation(a: int, b: int) -> str:
    diff = a - b
    if a < 10 and b < 10:
        return f"{a} − {b} = {diff}。"

    a_ones, b_ones = a % 10, b % 10
    a_tens, b_tens = a // 10, b // 10
    if a_ones < b_ones:
        ones = a_ones + 10 - b_ones
        a_tens_after = a_tens - 1
        parts = [
            f"个位 {a_ones} 不够减 {b_ones}，向十位借 1 当 10，"
            f"{a_ones + 10} − {b_ones} = {ones}",
        ]
        if b_tens:
            parts.append(
                f"十位 {a_tens} 被借走 1 剩 {a_tens_after}，"
                f"{a_tens_after} − {b_tens} = {a_tens_after - b_tens}"
            )
        else:
            parts.append(f"十位 {a_tens} 被借走 1 剩 {a_tens_after}")
    else:
        ones = a_ones - b_ones
        parts = [f"个位 {a_ones} − {b_ones} = {ones}"]
        if b_tens:
            parts.append(f"十位 {a_tens} − {b_tens} = {a_tens - b_tens}")
        else:
            parts.append(f"十位是 {a_tens}")
    return "；".join(parts) + f"，所以是 {diff}。"


class QuestionGenerator:
    """二年级客观题的确定性生成器，不调用大模型。"""

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def generate(
        self, knowledge_point_code: str, question_type: str, difficulty: int
    ) -> GeneratedQuestion:
        if question_type not in ("oral", "vertical"):
            raise ValueError("目前只支持 oral / vertical")
        if not 1 <= difficulty <= 5:
            raise ValueError("difficulty 必须在 1–5")

        if knowledge_point_code == "add100":
            return self._generate_add100(question_type, difficulty)
        if knowledge_point_code == "mul":
            return self._generate_mul(question_type, difficulty)
        raise ValueError("目前只支持 add100 / mul")

    def generate_batch(
        self,
        knowledge_point_code: str,
        question_type: str,
        difficulty: int,
        count: int,
    ) -> list[GeneratedQuestion]:
        if count <= 0:
            return []
        seen: set[str] = set()
        results: list[GeneratedQuestion] = []
        attempts = 0
        max_attempts = count * 40
        while len(results) < count and attempts < max_attempts:
            attempts += 1
            question = self.generate(knowledge_point_code, question_type, difficulty)
            if question.stem in seen:
                continue
            seen.add(question.stem)
            results.append(question)
        if len(results) < count:
            raise ValueError("当前范围生成不重复题目的数量不足")
        return results

    def _generate_add100(
        self, question_type: str, difficulty: int
    ) -> GeneratedQuestion:
        operation = self.rng.choice(_ADD100_OPS)
        a, b = self._add100_operands(operation, difficulty)
        total = a + b if operation == "+" else a - b
        explanation = (
            _add_explanation(a, b) if operation == "+" else _sub_explanation(a, b)
        )
        prefix = "相同数位对齐，从个位算起。" if question_type == "vertical" else ""
        stem_prefix = "竖式计算：" if question_type == "vertical" else ""
        return GeneratedQuestion(
            knowledge_point_code="add100",
            question_type=question_type,
            difficulty=difficulty,
            stem=f"{stem_prefix}{a} {operation} {b} = ?",
            standard_answer=str(total),
            explanation=prefix + explanation,
        )

    def _add100_operands(self, operation: str, difficulty: int) -> tuple[int, int]:
        for _ in range(200):
            if difficulty <= 1:
                a = self.rng.randint(1, 9)
                b = self.rng.randint(1, 9)
            elif difficulty == 2:
                a = self.rng.randint(10, 99)
                b = self.rng.randint(1, 9)
            else:
                a = self.rng.randint(10, 99)
                b = self.rng.randint(10, 99)

            if operation == "−" and a < b:
                a, b = b, a
            if operation == "+" and a + b > 100:
                continue
            if operation == "−" and a - b < 0:
                continue
            if operation == "+" and a + b == 0:
                continue
            if operation == "−" and a - b == 0:
                continue
            return a, b
        raise ValueError("无法生成满足范围的加减法")

    def _generate_mul(self, question_type: str, difficulty: int) -> GeneratedQuestion:
        low, high = {
            1: (2, 5),
            2: (2, 6),
            3: (4, 9),
            4: (2, 9),
            5: (2, 9),
        }[difficulty]
        a = self.rng.randint(low, high)
        b = self.rng.randint(low, high)
        product = a * b
        rhyme = _multiplication_rhyme(a, b)

        if self.rng.choice(("multiply", "divide")) == "multiply":
            answer = product
            operation = "×"
            stem = f"{a} × {b} = ?"
            explanation = f"{rhyme}，所以 {a} × {b} = {product}。"
        else:
            answer = b
            operation = "÷"
            stem = f"{product} ÷ {a} = ?"
            explanation = f"想口诀：{rhyme}，所以 {product} ÷ {a} = {b}。"
        if question_type == "vertical":
            stem = f"竖式计算：{stem}"
            if operation == "×":
                explanation = "相同数位对齐，从个位算起。" + explanation
            else:
                explanation = "从最高位开始试商。" + explanation
        return GeneratedQuestion(
            knowledge_point_code="mul",
            question_type=question_type,
            difficulty=difficulty,
            stem=stem,
            standard_answer=str(answer),
            explanation=explanation,
        )
