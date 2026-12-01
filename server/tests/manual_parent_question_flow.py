"""手工联调脚本：家长投稿 → 任务标记 → 判分 → 管理员审核 → 驳回跳过/撤回。

运行：cd server && uv run python tests/manual_parent_question_flow.py
"""

import asyncio
import sys
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.common.utils import shanghai_today, utcnow
from app.infra.database import AsyncSessionFactory, close_database
from app.modules.content.service import ContentService
from app.modules.plan.models import DailyTask, TaskItem
from app.modules.plan.service import PlanService

BASE = "http://127.0.0.1:8000/api/v1"


async def wait_server(client: httpx.AsyncClient) -> None:
    for _ in range(30):
        try:
            if (await client.get("http://127.0.0.1:8000/health")).status_code == 200:
                return
        except Exception:
            pass
        await asyncio.sleep(0.5)
    raise RuntimeError("server not ready")


async def call(client: httpx.AsyncClient, method: str, path: str, **kwargs):
    response = await client.request(method, BASE + path, **kwargs)
    try:
        body = response.json()
    except Exception:
        body = {"raw": response.text}
    print(f"[{response.status_code}] {method} {path} -> {body.get('code')} {body.get('message')}")
    return response, body


async def create_temp_task(child_id: int, question_id: int, day_offset: int):
    async with AsyncSessionFactory() as session:
        task = DailyTask(
            child_id=child_id,
            task_date=shanghai_today() + timedelta(days=day_offset),
            status="not_started",
            practice_count=1,
            review_count=0,
            base_reward_status="none",
            extra_reward_status="none",
            generated_at=utcnow(),
        )
        session.add(task)
        await session.flush()
        item = TaskItem(
            daily_task_id=task.id,
            item_type="practice",
            item_seq=1,
            question_id=question_id,
            status="pending",
        )
        session.add(item)
        await session.commit()
        return task.id, item.id


async def cleanup_task(task_id: int) -> None:
    async with AsyncSessionFactory() as session:
        item_ids = (
            await session.execute(
                text("SELECT id FROM task_item WHERE daily_task_id=:tid"),
                {"tid": task_id},
            )
        ).scalars().all()
        for item_id in item_ids:
            await session.execute(
                text("DELETE FROM answer_record WHERE task_item_id=:iid"),
                {"iid": item_id},
            )
        await session.execute(
            text("DELETE FROM task_item WHERE daily_task_id=:tid"), {"tid": task_id}
        )
        await session.execute(
            text("DELETE FROM daily_task WHERE id=:tid"), {"tid": task_id}
        )
        await session.commit()


async def main() -> None:
    temp_tasks: list[int] = []
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=30) as client:
            await wait_server(client)

            _, body = await call(client, "POST", "/auth/wechat/login", json={"code": "demo"})
            student = {"Authorization": f"Bearer {body['data']['access_token']}"}

            _, body = await call(
                client, "POST", "/auth/parent-mode", json={"pin": "1234"}, headers=student
            )
            parent = {"Authorization": f"Bearer {body['data']['parent_mode_token']}"}

            _, body = await call(
                client,
                "POST",
                "/admin/auth/login",
                json={"username": "admin", "password": "Admin@123"},
            )
            admin = {"Authorization": f"Bearer {body['data']['access_token']}"}

            child_id = 1

            _, body = await call(
                client, "GET", f"/children/{child_id}/pet/skins", headers=student
            )
            print("default_name:", body["data"].get("default_name"))
            _, body = await call(
                client, "GET", f"/children/{child_id}/progress", headers=student
            )
            print("progress pet_name:", body["data"].get("pet_name"))

            q1_payload = {
                "knowledge_point_id": 1,
                "question_type": "oral",
                "difficulty": 1,
                "stem": "88 + 7 = ?",
                "options": None,
                "standard_answer": "95",
                "explanation": "个位 8+7=15，写5进1；十位8+1=9，所以是95。",
            }
            response, body = await call(
                client,
                "POST",
                f"/parent/children/{child_id}/questions",
                json=q1_payload,
                headers=parent,
            )
            q1 = int(body["data"]["id"])
            print("q1 status:", body["data"]["status"])

            task1_id, item1_id = await create_temp_task(child_id, q1, 1)
            temp_tasks.append(task1_id)
            async with AsyncSessionFactory() as session:
                task = await session.get(DailyTask, task1_id)
                detail = await PlanService(session).task_detail(task)
                question = detail["task"]["items"][0]["question"]
                print("task pet_name:", detail["task"]["pet_name"])
                print(
                    "derived:",
                    {
                        key: question[key]
                        for key in ("source", "is_parent_pending", "tutoring_available")
                    },
                )

            response, body = await call(
                client,
                "POST",
                f"/children/{child_id}/task-items/{item1_id}/answers",
                json={"answer_text": "95"},
                headers={**student, "Idempotency-Key": uuid.uuid4().hex},
            )
            print(
                "pending question graded:",
                response.status_code,
                body["data"]["is_correct"],
                body["data"]["task"]["status"],
            )
            await cleanup_task(task1_id)
            temp_tasks.remove(task1_id)

            _, body = await call(
                client, "GET", "/admin/questions?status=pending&source=parent", headers=admin
            )
            print(
                "pending parent list:",
                [(item["id"], item["stem"], item["child_nickname"]) for item in body["data"]["items"]],
            )

            response, body = await call(
                client,
                "POST",
                f"/admin/questions/{q1}/transitions",
                json={"to_status": "approved"},
                headers=admin,
            )
            print("q1 after approve:", body["data"]["status"], "note:", body["data"]["review_note"])
            async with AsyncSessionFactory() as session:
                ids = await ContentService(session).get_active_question_ids([1], 999)
                print("q1 public for other child:", q1 in ids)

            q2_payload = dict(q1_payload)
            q2_payload["stem"] = "77 + 8 = ?"
            q2_payload["standard_answer"] = "85"
            q2_payload["explanation"] = "个位 7+8=15，写5进1；十位7+1=8，所以是85。"
            _, body = await call(
                client,
                "POST",
                f"/parent/children/{child_id}/questions",
                json=q2_payload,
                headers=parent,
            )
            q2 = int(body["data"]["id"])
            task2_id, item2_id = await create_temp_task(child_id, q2, 2)
            temp_tasks.append(task2_id)
            response, body = await call(
                client,
                "POST",
                f"/admin/questions/{q2}/transitions",
                json={
                    "to_status": "rejected",
                    "review_note": "题干表述需要更清楚，请修改后重新提交。",
                },
                headers=admin,
            )
            print("q2 rejected:", body["data"]["status"], body["data"]["review_note"])
            async with AsyncSessionFactory() as session:
                item = await session.get(TaskItem, item2_id)
                task = await session.get(DailyTask, task2_id)
                print(
                    "rejected task item:",
                    item.status,
                    "task:",
                    task.status,
                    task.base_reward_status,
                )
            await cleanup_task(task2_id)
            temp_tasks.remove(task2_id)

            q3_payload = dict(q1_payload)
            q3_payload["stem"] = "66 + 6 = ?"
            q3_payload["standard_answer"] = "72"
            q3_payload["explanation"] = "个位 6+6=12，写2进1；十位6+1=7，所以是72。"
            _, body = await call(
                client,
                "POST",
                f"/parent/children/{child_id}/questions",
                json=q3_payload,
                headers=parent,
            )
            q3 = int(body["data"]["id"])
            q3_payload["stem"] = "66 + 6 = （ ）"
            _, body = await call(
                client,
                "PATCH",
                f"/parent/children/{child_id}/questions/{q3}",
                json=q3_payload,
                headers=parent,
            )
            print("q3 edited:", body["data"]["status"], body["data"]["version"], body["data"]["stem"])
            _, body = await call(
                client,
                "POST",
                f"/parent/children/{child_id}/questions/{q3}/withdraw",
                headers=parent,
            )
            print("q3 withdrawn:", body["data"]["status"], body["data"]["review_note"])

            bad_payload = dict(q1_payload)
            bad_payload["stem"] = "99 + 1 = ?"
            bad_payload["standard_answer"] = "100厘米"
            response, _ = await call(
                client,
                "POST",
                f"/parent/children/{child_id}/questions",
                json=bad_payload,
                headers=parent,
            )
            print("invalid numeric answer status:", response.status_code)

            admin_question = {
                "knowledge_point_id": 1,
                "question_type": "oral",
                "difficulty": 1,
                "stem": "55 + 5 = ?",
                "options": None,
                "standard_answer": "60",
                "explanation": "个位 5+5=10，写0进1；十位5+1=6，所以是60。",
                "publish": True,
            }
            _, body = await call(
                client, "POST", "/admin/questions", json=admin_question, headers=admin
            )
            print("admin create status:", body["data"]["status"], "source:", body["data"]["source"])

            _, body = await call(
                client, "GET", f"/parent/children/{child_id}/questions", headers=parent
            )
            print(
                "parent submissions:",
                [
                    (item["id"], item["status"], item["review_note"])
                    for item in body["data"]["items"]
                ],
            )
    finally:
        for task_id in temp_tasks:
            await cleanup_task(task_id)
        await close_database()


if __name__ == "__main__":
    asyncio.run(main())
