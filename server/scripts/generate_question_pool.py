"""预生成规则题池（不依赖大模型/RAG）。

生成的题写入 question 表，status=approved；两个创建人都为空，
管理端据此显示来源为 generated（规则生成）。

运行示例：
  cd server
  uv run python scripts/generate_question_pool.py --add100 100 --mul 50
  uv run python scripts/generate_question_pool.py --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.common.audit import write_audit
from app.infra.database import AsyncSessionFactory, close_database
from app.modules.content.generator import GeneratedQuestion, QuestionGenerator
from app.modules.content.models import KnowledgePoint, Question

KP_CODES = ("add100", "mul")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="预生成二年级规则题池")
    parser.add_argument("--add100", type=int, default=100, help="每个题型生成数量")
    parser.add_argument("--mul", type=int, default=50, help="每个题型生成数量")
    parser.add_argument("--types", default="oral,vertical", help="oral,vertical")
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--dry-run", action="store_true", help="只预览，不写数据库")
    parser.add_argument("--sample", type=int, default=5, help="dry-run 打印样例数")
    return parser


def generate_unique(
    generator: QuestionGenerator,
    kp: str,
    question_type: str,
    count: int,
    seen: set[str],
) -> list[GeneratedQuestion]:
    results: list[GeneratedQuestion] = []
    attempts = 0
    max_attempts = max(count * 100, 1000)
    while len(results) < count and attempts < max_attempts:
        attempts += 1
        difficulty = (len(results) % 5) + 1
        question = generator.generate(kp, question_type, difficulty)
        if question.stem in seen:
            continue
        seen.add(question.stem)
        results.append(question)
    if len(results) < count:
        raise RuntimeError(
            f"{kp}/{question_type} 可生成的不重复题目不足：需要 {count}，只得到 {len(results)}"
        )
    return results


async def main() -> None:
    args = build_parser().parse_args()
    types = [item.strip() for item in args.types.split(",") if item.strip()]
    if not types or any(item not in ("oral", "vertical") for item in types):
        raise SystemExit("--types 只支持 oral,vertical")

    targets = {"add100": args.add100, "mul": args.mul}
    generator = QuestionGenerator(seed=args.seed)

    async with AsyncSessionFactory() as session:
        points = {
            point.code: point
            for point in (
                await session.scalars(
                    select(KnowledgePoint).where(KnowledgePoint.code.in_(KP_CODES))
                )
            ).all()
        }
        missing = [code for code in KP_CODES if code not in points]
        if missing:
            raise SystemExit(f"知识点不存在：{missing}")

        existing_stems = set(
            (await session.scalars(select(Question.stem))).all()
        )
        seen = set(existing_stems)
        generated: list[tuple[str, GeneratedQuestion]] = []
        for kp in KP_CODES:
            for question_type in types:
                batch = generate_unique(
                    generator, kp, question_type, targets[kp], seen
                )
                generated.extend((kp, question) for question in batch)

        print(f"准备生成 {len(generated)} 道：")
        for kp in KP_CODES:
            for question_type in types:
                count = sum(
                    1
                    for item_kp, question in generated
                    if item_kp == kp and question.question_type == question_type
                )
                print(f"  {kp}/{question_type}: {count}")
        if args.dry_run:
            for kp, question in generated[: args.sample]:
                print(f"[sample] {kp} {question.difficulty} {question.stem} -> {question.standard_answer}")
                print(f"         {question.explanation}")
            await close_database()
            return

        for kp, item in generated:
            point = points[kp]
            session.add(
                Question(
                    knowledge_point_id=point.id,
                    question_type=item.question_type,
                    difficulty=item.difficulty,
                    stem=item.stem,
                    options_json=None,
                    standard_answer=item.standard_answer,
                    explanation=item.explanation,
                    image_path=None,
                    tutoring_only=0,
                    status="approved",
                    version=1,
                    created_by_admin_id=None,
                    created_by_parent_id=None,
                    owner_child_id=None,
                    reviewed_by_admin_id=None,
                    reviewed_at=None,
                    review_note=None,
                )
            )
        await write_audit(
            session,
            actor_type="system",
            actor_id=None,
            action_type="question_generate",
            target_type="question",
            target_id=None,
            detail={
                "seed": args.seed,
                "counts": {
                    f"{kp}/{question_type}": sum(
                        1
                        for item_kp, question in generated
                        if item_kp == kp and question.question_type == question_type
                    )
                    for kp in KP_CODES
                    for question_type in types
                },
            },
        )
        await session.commit()
        print(f"已写入 {len(generated)} 道规则生成题。")
    await close_database()


if __name__ == "__main__":
    asyncio.run(main())
