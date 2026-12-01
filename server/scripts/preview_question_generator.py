"""生成题目预览（不写数据库）。

运行示例：
  cd server
  uv run python scripts/preview_question_generator.py --kp add100 --type oral --count 12 --difficulty 2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.modules.content.generator import QuestionGenerator, GeneratedQuestion

KP_CHOICES = ("add100", "mul", "all")
TYPE_CHOICES = ("oral", "vertical", "all")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="二年级客观题生成器预览")
    parser.add_argument("--kp", choices=KP_CHOICES, default="add100")
    parser.add_argument("--type", dest="question_type", choices=TYPE_CHOICES, default="oral")
    parser.add_argument("--difficulty", type=int, choices=range(1, 6), default=2)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--out", type=Path, help="可选：写入文件")
    return parser


def generate(args) -> list[GeneratedQuestion]:
    generator = QuestionGenerator(seed=args.seed)
    kps = ("add100", "mul") if args.kp == "all" else (args.kp,)
    types = ("oral", "vertical") if args.question_type == "all" else (args.question_type,)
    results: list[GeneratedQuestion] = []
    for kp in kps:
        for question_type in types:
            results.extend(
                generator.generate_batch(
                    kp, question_type, args.difficulty, args.count
                )
            )
    return results


def render_markdown(questions: list[GeneratedQuestion]) -> str:
    lines = [
        "| 知识点 | 题型 | 难度 | 题干 | 答案 | 解析 |",
        "|---|---|---|---|---|---|",
    ]
    for question in questions:
        lines.append(
            f"| {question.knowledge_point_code} | {question.question_type} | "
            f"{question.difficulty} | {question.stem} | "
            f"{question.standard_answer} | {question.explanation} |"
        )
    return "\n".join(lines)


def main() -> None:
    args = build_parser().parse_args()
    questions = generate(args)
    output = (
        render_markdown(questions)
        if args.format == "markdown"
        else json.dumps(
            [question.__dict__ for question in questions],
            ensure_ascii=False,
            indent=2,
        )
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output + "\n", encoding="utf-8")
        print(f"wrote {len(questions)} questions to {args.out}")
    else:
        print(output)


if __name__ == "__main__":
    main()
