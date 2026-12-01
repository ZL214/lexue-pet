"""导入 data/question_bank/questions.csv 到 MySQL question 表。

运行：cd server && uv run python scripts/import_question_bank.py
可重复执行：按题干去重，已存在的题干会跳过。
"""

from __future__ import annotations

import asyncio
import csv
import json
import sys
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.logging import configure_logging, get_logger
from app.infra.database import AsyncSessionFactory, close_database

configure_logging()
logger = get_logger(__name__)

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "data" / "question_bank" / "questions.csv"
ALLOWED_TYPES = {"oral", "choice", "judge", "vertical", "application"}


async def main() -> None:
    if not CSV_PATH.exists():
        raise SystemExit(f"题库文件不存在：{CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit("题库文件为空")

    async with AsyncSessionFactory() as session:
        admin_id = (
            await session.execute(
                text("SELECT id FROM admin_user WHERE username = 'admin'")
            )
        ).scalar_one()
        kp_rows = (
            await session.execute(text("SELECT id, code FROM knowledge_point"))
        ).all()
        kp_ids = {row.code: row.id for row in kp_rows}
        existing_stems = set(
            (await session.execute(text("SELECT stem FROM question"))).scalars().all()
        )

        inserted = 0
        skipped = 0
        for row in rows:
            stem = row["stem"].strip()
            code = row["knowledge_point_code"].strip()
            question_type = row["question_type"].strip()
            if stem in existing_stems:
                skipped += 1
                continue
            if code not in kp_ids:
                raise ValueError(f"知识点编码不存在：{code}")
            if question_type not in ALLOWED_TYPES:
                raise ValueError(f"题型不合法：{question_type}")

            options = {
                key.upper(): row[f"option_{key}"].strip()
                for key in ("a", "b", "c", "d")
                if row.get(f"option_{key}", "").strip()
            }
            answer = row["standard_answer"].strip()
            if question_type == "choice" and answer not in options:
                raise ValueError(f"选择题答案不在选项中：{stem}")
            if question_type != "choice" and options:
                raise ValueError(f"非选择题不应有选项：{stem}")

            await session.execute(
                text(
                    """
                    INSERT INTO question
                      (knowledge_point_id, question_type, difficulty, stem, options_json,
                       standard_answer, explanation, tutoring_only, status, version,
                       created_by_admin_id, reviewed_by_admin_id, reviewed_at)
                    VALUES
                      (:kp_id, :qtype, :difficulty, :stem, :options,
                       :answer, :explanation, :tutoring_only, 'approved', 1,
                       :admin_id, :admin_id, NOW(3))
                    """
                ),
                {
                    "kp_id": kp_ids[code],
                    "qtype": question_type,
                    "difficulty": int(row["difficulty"]),
                    "stem": stem,
                    "options": json.dumps(options, ensure_ascii=False) if options else None,
                    "answer": answer,
                    "explanation": row["explanation"].strip(),
                    "tutoring_only": int(row["tutoring_only"] or 0),
                    "admin_id": admin_id,
                },
            )
            existing_stems.add(stem)
            inserted += 1

        await session.commit()

        summary = (
            await session.execute(
                text(
                    """
                    SELECT kp.code, q.question_type, COUNT(*) AS total
                    FROM question q
                    JOIN knowledge_point kp ON kp.id = q.knowledge_point_id
                    GROUP BY kp.code, q.question_type
                    ORDER BY kp.code, q.question_type
                    """
                )
            )
        ).all()
        total = (
            await session.execute(text("SELECT COUNT(*) FROM question"))
        ).scalar_one()

    await close_database()

    logger.info(f"导入完成：新增 {inserted} 道，跳过重复 {skipped} 道，题库共 {total} 道")
    for row in summary:
        logger.info(f"  {row.code:8s} {row.question_type:12s} {row.total}")


if __name__ == "__main__":
    asyncio.run(main())
