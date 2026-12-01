"""跨家庭/多孩子越权验收：用临时数据验证 child_id 归属校验。

运行：cd server && uv run python tests/acceptance_api_ownership.py
"""

import asyncio
import sys
import uuid
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.common.utils import shanghai_today, utcnow
from app.infra.database import AsyncSessionFactory, close_database
from app.main import app

BASE = "http://test"


async def create_other_family() -> tuple[int, int]:
    suffix = uuid.uuid4().hex[:10]
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                INSERT INTO parent_account (openid, nickname, status)
                VALUES (:openid, :nickname, 'active')
                """
            ),
            {"openid": f"test-parent-{suffix}", "nickname": f"测试家长{suffix}"},
        )
        parent_id = result.lastrowid
        result = await session.execute(
            text(
                """
                INSERT INTO child_profile (parent_id, nickname, grade, subject, status)
                VALUES (:parent_id, :nickname, '二年级', '数学', 'active')
                """
            ),
            {"parent_id": parent_id, "nickname": f"测试孩子{suffix}"},
        )
        child_id = result.lastrowid
        await session.commit()
        return parent_id, child_id


async def create_same_family_child() -> int:
    async with AsyncSessionFactory() as session:
        suffix = uuid.uuid4().hex[:10]
        result = await session.execute(
            text(
                """
                INSERT INTO child_profile (parent_id, nickname, grade, subject, status)
                VALUES (1, :nickname, '二年级', '数学', 'active')
                """
            ),
            {"nickname": f"验收孩子{suffix}"},
        )
        child_id = result.lastrowid
        await session.commit()
        return child_id


async def create_task_item(child_id: int) -> tuple[int, int]:
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                INSERT INTO daily_task
                  (child_id, task_date, status, practice_count, review_count,
                   base_reward_status, extra_reward_status, generated_at)
                VALUES
                  (:child_id, :task_date, 'not_started', 1, 0, 'none', 'none', :generated_at)
                """
            ),
            {
                "child_id": child_id,
                "task_date": shanghai_today(),
                "generated_at": utcnow(),
            },
        )
        task_id = result.lastrowid
        result = await session.execute(
            text(
                """
                INSERT INTO task_item
                  (daily_task_id, item_type, item_seq, question_id, status)
                VALUES (:task_id, 'practice', 1, 1, 'pending')
                """
            ),
            {"task_id": task_id},
        )
        item_id = result.lastrowid
        await session.commit()
        return task_id, item_id


async def cleanup(parent_id: int, other_child_id: int, same_child_id: int) -> None:
    async with AsyncSessionFactory() as session:
        await session.execute(
            text("DELETE FROM answer_record WHERE child_id = :child_id"),
            {"child_id": same_child_id},
        )
        await session.execute(
            text("DELETE FROM wrong_question WHERE child_id = :child_id"),
            {"child_id": same_child_id},
        )
        await session.execute(
            text("DELETE FROM point_ledger WHERE child_id = :child_id"),
            {"child_id": same_child_id},
        )
        await session.execute(
            text(
                "DELETE FROM task_item WHERE daily_task_id IN "
                "(SELECT id FROM daily_task WHERE child_id = :child_id)"
            ),
            {"child_id": same_child_id},
        )
        await session.execute(
            text("DELETE FROM daily_task WHERE child_id = :child_id"),
            {"child_id": same_child_id},
        )
        await session.execute(
            text("DELETE FROM child_profile WHERE id IN (:other_id, :same_id)"),
            {"other_id": other_child_id, "same_id": same_child_id},
        )
        await session.execute(
            text("DELETE FROM parent_account WHERE id = :parent_id"),
            {"parent_id": parent_id},
        )
        await session.commit()


def check(results: list[tuple[str, bool, str]], name: str, ok: bool, detail: str) -> None:
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} -> {detail}")


async def main() -> None:
    parent_id = other_child_id = same_child_id = 0
    results: list[tuple[str, bool, str]] = []
    try:
        parent_id, other_child_id = await create_other_family()
        same_child_id = await create_same_family_child()
        _task_id, item_id = await create_task_item(same_child_id)
        task_id = _task_id

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url=BASE,
            trust_env=False,
        ) as client:
            login = await client.post(
                "/api/v1/auth/wechat/login", json={"code": "demo"}
            )
            token = login.json()["data"]["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            parent_login = await client.post(
                "/api/v1/auth/parent-mode",
                json={"pin": "1234"},
                headers=headers,
            )
            parent_headers = {
                "Authorization": f"Bearer {parent_login.json()['data']['parent_mode_token']}"
            }

            response = await client.get(
                f"/api/v1/children/{other_child_id}/tasks/today", headers=headers
            )
            check(
                results,
                "跨家庭读今日任务",
                response.status_code == 403,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            response = await client.get(
                f"/api/v1/children/{other_child_id}/wrong-questions",
                headers=headers,
            )
            check(
                results,
                "跨家庭读错题本",
                response.status_code == 403,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            response = await client.get(
                f"/api/v1/children/{other_child_id}/wrong-questions/999999",
                headers=headers,
            )
            check(
                results,
                "跨家庭读错题详情",
                response.status_code == 403,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            response = await client.get(
                "/api/v1/children/1/wrong-questions", headers=parent_headers
            )
            check(
                results,
                "家长读自己孩子错题本",
                response.status_code == 200,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            answer_key = uuid.uuid4().hex
            response = await client.post(
                f"/api/v1/children/{same_child_id}/task-items/{item_id}/answers",
                headers={**headers, "Idempotency-Key": answer_key},
                json={"answer_text": "19"},
            )
            first_answer = response.json()
            check(
                results,
                "同一家长多孩子可正常判分",
                response.status_code == 200,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            response = await client.post(
                f"/api/v1/children/{same_child_id}/task-items/{item_id}/answers",
                headers={**headers, "Idempotency-Key": answer_key},
                json={"answer_text": "19"},
            )
            second_answer = response.json()
            async with AsyncSessionFactory() as session:
                answer_count = (
                    await session.execute(
                        text(
                            "SELECT COUNT(*) FROM answer_record "
                            "WHERE task_item_id = :item_id"
                        ),
                        {"item_id": item_id},
                    )
                ).scalar_one()
            check(
                results,
                "重复作答键只落一条记录",
                response.status_code == 200
                and second_answer["data"]["attempt_no"]
                == first_answer["data"]["attempt_no"]
                and answer_count == 1,
                f"HTTP {response.status_code} / answer_count={answer_count}",
            )

            reward_key = uuid.uuid4().hex
            response = await client.post(
                f"/api/v1/children/{same_child_id}/tasks/{task_id}/rewards/claim",
                headers={**headers, "Idempotency-Key": reward_key},
                json={"reward_type": "basic"},
            )
            check(
                results,
                "领取基础奖励",
                response.status_code == 200,
                f"HTTP {response.status_code} / {response.json().get('code')}",
            )

            response = await client.post(
                f"/api/v1/children/{same_child_id}/tasks/{task_id}/rewards/claim",
                headers={**headers, "Idempotency-Key": reward_key},
                json={"reward_type": "basic"},
            )
            async with AsyncSessionFactory() as session:
                ledger_count = (
                    await session.execute(
                        text(
                            "SELECT COUNT(*) FROM point_ledger "
                            "WHERE child_id = :child_id"
                        ),
                        {"child_id": same_child_id},
                    )
                ).scalar_one()
            check(
                results,
                "重复领奖不重复发积分",
                response.status_code == 409
                and response.json().get("code") == "REWARD_ALREADY_CLAIMED"
                and ledger_count == 1,
                f"HTTP {response.status_code} / {response.json().get('code')} / "
                f"ledger_count={ledger_count}",
            )
    finally:
        if parent_id:
            await cleanup(parent_id, other_child_id, same_child_id)
        await close_database()

    passed = sum(1 for _, ok, _ in results if ok)
    print("-" * 60)
    print(f"合计 {len(results)} 项：通过 {passed}，失败 {len(results) - passed}")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
