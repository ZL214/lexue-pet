"""重置演示孩子的学习/辅导/奖励/宠物数据，保留账号、题库、资料和任务模板。

默认只预览；加 --confirm 才执行。数据库备份后再运行。
运行：
  cd server
  uv run python scripts/reset_demo_state.py                # 预览
  uv run python scripts/reset_demo_state.py --confirm      # 执行
  uv run python scripts/reset_demo_state.py --confirm --purge-media
"""

from __future__ import annotations

import argparse
import asyncio
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.core.config import settings
from app.infra.database import AsyncSessionFactory, close_database

TABLES = [
    ("tutoring_turn", "session_id IN (SELECT id FROM tutoring_session WHERE child_id = :cid)"),
    ("tutoring_session", "child_id = :cid"),
    ("feedback", "child_id = :cid"),
    ("ai_call_log", "child_id = :cid"),
    ("answer_record", "child_id = :cid"),
    ("wrong_question", "child_id = :cid"),
    ("point_ledger", "child_id = :cid"),
    ("task_item", "daily_task_id IN (SELECT id FROM daily_task WHERE child_id = :cid)"),
    ("daily_task", "child_id = :cid"),
    ("child_badge", "child_id = :cid"),
    ("pet_action_log", "pet_id IN (SELECT id FROM pet WHERE child_id = :cid)"),
    ("pet", "child_id = :cid"),
]


async def resolve_child(session, child_id: int | None) -> tuple[int, str]:
    if child_id is not None:
        row = (
            await session.execute(
                text("SELECT id, nickname FROM child_profile WHERE id = :cid"),
                {"cid": child_id},
            )
        ).first()
    else:
        row = (
            await session.execute(
                text("SELECT id, nickname FROM child_profile ORDER BY id LIMIT 1")
            )
        ).first()
    if row is None:
        raise SystemExit("找不到孩子档案；请用 --child-id 指定")
    return int(row.id), str(row.nickname)


async def main() -> None:
    parser = argparse.ArgumentParser(description="重置演示孩子数据")
    parser.add_argument("--child-id", type=int, default=None, help="默认第一个孩子")
    parser.add_argument("--confirm", action="store_true", help="确认执行删除")
    parser.add_argument(
        "--purge-media",
        action="store_true",
        help="同时删除该孩子的辅导媒体文件（默认只清数据库）",
    )
    args = parser.parse_args()

    async with AsyncSessionFactory() as session:
        child_id, nickname = await resolve_child(session, args.child_id)
        print(f"目标孩子：id={child_id}, nickname={nickname}")
        print("将清理：辅导会话/轮次、反馈、AI 调用日志、作答、错题、积分流水、任务、徽章、宠物与互动记录")
        print("保留：账号、同意记录、题库、资料、任务模板、规则配置")
        if args.purge_media:
            print("同时删除：server/var/uploads/tutoring/{child_id}/")

        counts = {}
        for table, condition in TABLES:
            count = (
                await session.execute(
                    text(f"SELECT COUNT(*) FROM {table} WHERE {condition}"),
                    {"cid": child_id},
                )
            ).scalar_one()
            counts[table] = count
        for table, count in counts.items():
            print(f"  {table}: {count}")

        if not args.confirm:
            print("预览完成，未删除任何数据；确认后加 --confirm 执行。")
            await close_database()
            return

        for table, condition in TABLES:
            await session.execute(
                text(f"DELETE FROM {table} WHERE {condition}"),
                {"cid": child_id},
            )
        await session.commit()
        print("数据库数据已清理。")

    if args.purge_media:
        media_dir = settings.storage.root_path / "tutoring" / str(child_id)
        if media_dir.exists():
            shutil.rmtree(media_dir)
            print(f"已删除媒体目录：{media_dir}")
        else:
            print(f"媒体目录不存在：{media_dir}")

    await close_database()
    print("重置完成。刷新 H5/管理后台即可看到干净状态。")


if __name__ == "__main__":
    asyncio.run(main())
