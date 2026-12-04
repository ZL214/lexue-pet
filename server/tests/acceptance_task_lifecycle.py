"""任务生命周期验收：跨天清零 + 题目下架跳过（不调用任何云端付费 API）。

运行：cd server && uv run python tests/acceptance_task_lifecycle.py

覆盖：
1. 昨日未完成任务：作答返回 409 TASK_EXPIRED，领奖返回 409 TASK_EXPIRED；
2. 打开/查看今日任务时，昨日未完成任务被标记为 expired（BR-04 次日清零）；
3. 今日任务正常作答、完成、领奖不受影响（回归保护）；
4. 管理员下架题目后，所有孩子未作答的该题任务项自动 skipped，任务可正常完成（FR-QU-06）。

约束：只创建临时孩子/任务并在结束时清理；不修改演示孩子的数据；不打印任何密钥。
"""

from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover
        pass

from app.common.utils import shanghai_today, utcnow  # noqa: E402
from app.infra.database import AsyncSessionFactory, close_database  # noqa: E402
from app.main import app  # noqa: E402

BASE = "http://test"
DEMO_PARENT_ID = 1
_results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str) -> None:
    _results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} -> {detail}")


def expect(
    name: str,
    response: httpx.Response,
    status: int,
    code: str,
    note: str = "",
) -> None:
    body = {}
    try:
        body = response.json()
    except Exception:
        pass
    ok = response.status_code == status and body.get("code") == code
    suffix = f"（{note}）" if note else ""
    check(
        name,
        ok,
        f"HTTP {response.status_code} / code={body.get('code')}{suffix}",
    )


async def create_child() -> int:
    suffix = uuid.uuid4().hex[:10]
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                INSERT INTO child_profile (parent_id, nickname, grade, subject, status)
                VALUES (:parent_id, :nickname, '二年级', '数学', 'active')
                """
            ),
            {"parent_id": DEMO_PARENT_ID, "nickname": f"生命周期{suffix}"},
        )
        child_id = result.lastrowid
        await session.commit()
        return child_id


async def pick_questions(count: int) -> list[dict]:
    """选题目：已审核、可判分、且当前不在任何待作答任务项里（避免影响演示数据）。"""
    async with AsyncSessionFactory() as session:
        rows = (
            await session.execute(
                text(
                    """
                    SELECT q.id, q.standard_answer
                    FROM question q
                    WHERE q.status = 'approved'
                      AND q.tutoring_only = 0
                      AND q.id NOT IN (
                        SELECT question_id FROM task_item WHERE status = 'pending'
                      )
                    ORDER BY q.id
                    LIMIT :limit
                    """
                ),
                {"limit": count},
            )
        ).fetchall()
    return [{"id": row[0], "answer": row[1]} for row in rows]


async def create_task(child_id: int, task_date, question_id: int) -> tuple[int, int]:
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
            {"child_id": child_id, "task_date": task_date, "generated_at": utcnow()},
        )
        task_id = result.lastrowid
        result = await session.execute(
            text(
                """
                INSERT INTO task_item
                  (daily_task_id, item_type, item_seq, question_id, status)
                VALUES (:task_id, 'practice', 1, :question_id, 'pending')
                """
            ),
            {"task_id": task_id, "question_id": question_id},
        )
        item_id = result.lastrowid
        await session.commit()
        return task_id, item_id


async def fetch_task_state(task_id: int) -> tuple[str, str, str]:
    async with AsyncSessionFactory() as session:
        row = (
            await session.execute(
                text(
                    "SELECT status, base_reward_status, extra_reward_status "
                    "FROM daily_task WHERE id = :task_id"
                ),
                {"task_id": task_id},
            )
        ).one()
        return row[0], row[1], row[2]


async def fetch_item_status(item_id: int) -> str:
    async with AsyncSessionFactory() as session:
        return await session.scalar(
            text("SELECT status FROM task_item WHERE id = :item_id"),
            {"item_id": item_id},
        )


async def pick_knowledge_point() -> int:
    async with AsyncSessionFactory() as session:
        value = await session.scalar(
            text(
                "SELECT id FROM knowledge_point WHERE status = 'active' "
                "ORDER BY id LIMIT 1"
            )
        )
    if value is None:
        raise RuntimeError("没有可用知识点")
    return int(value)


async def fetch_task_practice_count(task_id: int) -> int:
    async with AsyncSessionFactory() as session:
        return int(
            await session.scalar(
                text("SELECT practice_count FROM daily_task WHERE id = :task_id"),
                {"task_id": task_id},
            )
        )


async def force_pending_effective_today(child_id: int) -> None:
    async with AsyncSessionFactory() as session:
        await session.execute(
            text(
                "UPDATE task_template SET pending_effective_date = :today "
                "WHERE child_id = :child_id"
            ),
            {"today": shanghai_today(), "child_id": child_id},
        )
        await session.commit()


async def cleanup(child_ids: list[int], question_ids: list[int]) -> None:
    async with AsyncSessionFactory() as session:
        for child_id in child_ids:
            if not child_id:
                continue
            for statement in (
                "DELETE FROM answer_record WHERE child_id = :c",
                "DELETE FROM wrong_question WHERE child_id = :c",
                "DELETE FROM point_ledger WHERE child_id = :c",
                "DELETE FROM task_item WHERE daily_task_id IN "
                "(SELECT id FROM daily_task WHERE child_id = :c)",
                "DELETE FROM task_template_knowledge_point WHERE template_id IN "
                "(SELECT id FROM task_template WHERE child_id = :c)",
                "DELETE FROM task_template WHERE child_id = :c",
                "DELETE FROM daily_task WHERE child_id = :c",
                "DELETE FROM child_profile WHERE id = :c",
            ):
                await session.execute(text(statement), {"c": child_id})
        await session.commit()
    print(f"[INFO] 已清理临时孩子 {[c for c in child_ids if c]}")


async def main() -> int:
    child_a = child_b = child_c = child_d = child_e = 0
    questions: list[dict] = []
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=BASE, trust_env=False
        ) as client:
            login = await client.post(
                "/api/v1/auth/wechat/login", json={"code": "demo"}
            )
            token = login.json()["data"]["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            admin_login = await client.post(
                "/api/v1/admin/auth/login",
                json={"username": "admin", "password": "Admin@123"},
            )
            admin_headers = {
                "Authorization": f"Bearer {admin_login.json()['data']['access_token']}"
            }

            questions = await pick_questions(3)
            if len(questions) < 3:
                raise RuntimeError("题库中可用题目不足 3 道，无法执行生命周期验收")
            q1, q2, q3 = questions
            yesterday = shanghai_today() - timedelta(days=1)

            # ---------- 场景 A：昨日未完成任务不可作答、不可领奖 ----------
            child_a = await create_child()
            task_a, item_a = await create_task(child_a, yesterday, q1["id"])
            response = await client.post(
                f"/api/v1/children/{child_a}/task-items/{item_a}/answers",
                json={"answer_text": q1["answer"]},
                headers={
                    **headers,
                    "Idempotency-Key": f"lifecycle-a-{uuid.uuid4().hex[:12]}",
                },
            )
            expect("A1 昨日任务作答被拒绝", response, 409, "TASK_EXPIRED")

            response = await client.post(
                f"/api/v1/children/{child_a}/tasks/{task_a}/rewards/claim",
                json={"reward_type": "basic"},
                headers={
                    **headers,
                    "Idempotency-Key": f"lifecycle-a2-{uuid.uuid4().hex[:12]}",
                },
            )
            expect("A2 昨日任务领奖被拒绝（不补发）", response, 409, "TASK_EXPIRED")

            status, _, _ = await fetch_task_state(task_a)
            check("A3 昨日任务状态已置为 expired", status == "expired", f"status={status}")

            # ---------- 场景 D：查看今日任务时自动清零昨日遗留 ----------
            child_d = await create_child()
            task_d, _item_d = await create_task(child_d, yesterday, q1["id"])
            response = await client.get(
                f"/api/v1/children/{child_d}/tasks/today", headers=headers
            )
            expect("D1 今日任务未生成返回 404", response, 404, "TASK_NOT_GENERATED")
            status, _, _ = await fetch_task_state(task_d)
            check("D2 查看今日任务时昨日任务被清零", status == "expired", f"status={status}")

            # ---------- 场景 B：今日任务正常链路不受影响 ----------
            child_b = await create_child()
            task_b, item_b = await create_task(child_b, shanghai_today(), q2["id"])
            response = await client.post(
                f"/api/v1/children/{child_b}/task-items/{item_b}/answers",
                json={"answer_text": q2["answer"]},
                headers={
                    **headers,
                    "Idempotency-Key": f"lifecycle-b-{uuid.uuid4().hex[:12]}",
                },
            )
            expect("B1 今日任务正常作答", response, 200, "OK")

            response = await client.post(
                f"/api/v1/children/{child_b}/tasks/{task_b}/rewards/claim",
                json={"reward_type": "basic"},
                headers={
                    **headers,
                    "Idempotency-Key": f"lifecycle-b2-{uuid.uuid4().hex[:12]}",
                },
            )
            expect("B2 今日任务正常领奖", response, 200, "OK")

            # ---------- 场景 C：题目下架后任务项自动跳过 ----------
            child_c = await create_child()
            task_c, item_c = await create_task(child_c, shanghai_today(), q3["id"])
            response = await client.post(
                f"/api/v1/admin/questions/{q3['id']}/transitions",
                json={"to_status": "offline", "review_note": "生命周期验收：临时下架"},
                headers=admin_headers,
            )
            expect("C1 管理员下架题目成功", response, 200, "OK")

            item_status = await fetch_item_status(item_c)
            check(
                "C2 下架后任务项自动跳过",
                item_status == "skipped",
                f"task_item.status={item_status}",
            )
            status, base_status, _ = await fetch_task_state(task_c)
            check(
                "C3 下架后任务可正常完成并具备领奖资格",
                status == "completed" and base_status == "claimable",
                f"status={status}, base_reward_status={base_status}",
            )

            # 恢复题目状态，避免影响演示数据
            response = await client.post(
                f"/api/v1/admin/questions/{q3['id']}/transitions",
                json={"to_status": "approved", "review_note": None},
                headers=admin_headers,
            )
            expect("C4 题目状态已恢复为 approved", response, 200, "OK")

            # ---------- 场景 E：任务模板严格次日生效 ----------
            kp_id = await pick_knowledge_point()
            child_e = await create_child()
            parent_login = await client.post(
                "/api/v1/auth/parent-mode", json={"pin": "1234"}, headers=headers
            )
            parent_headers = {
                "Authorization": f"Bearer {parent_login.json()['data']['parent_mode_token']}"
            }

            response = await client.put(
                f"/api/v1/parent/children/{child_e}/task-template",
                json={
                    "practice_count": 2,
                    "review_count": 0,
                    "knowledge_point_ids": [kp_id],
                },
                headers=parent_headers,
            )
            expect("E1 首次创建模板立即生效", response, 200, "OK")
            first_pending = response.json()["data"].get("pending")
            check(
                "E2 首次创建无待生效项",
                first_pending is None,
                f"pending={first_pending}",
            )

            response = await client.post(
                f"/api/v1/children/{child_e}/tasks/today/open", headers=headers
            )
            ok = response.status_code in (200, 201) and response.json().get("code") == "OK"
            check(
                "E3 今日任务生成成功",
                ok,
                f"HTTP {response.status_code}",
            )
            task_e = int(response.json()["data"]["task"]["id"])
            count_e = await fetch_task_practice_count(task_e)
            check("E4 今日任务沿用原模板（2 题）", count_e == 2, f"practice_count={count_e}")

            response = await client.put(
                f"/api/v1/parent/children/{child_e}/task-template",
                json={
                    "practice_count": 5,
                    "review_count": 0,
                    "knowledge_point_ids": [kp_id],
                },
                headers=parent_headers,
            )
            expect("E5 修改模板返回待生效", response, 200, "OK")
            pending = response.json()["data"].get("pending") or {}
            check(
                "E6 待生效内容与日期正确",
                pending.get("practice_count") == 5
                and pending.get("effective_date") is not None,
                f"pending={pending}",
            )

            response = await client.get(
                f"/api/v1/parent/children/{child_e}/task-template",
                headers=parent_headers,
            )
            data = response.json()["data"]
            check(
                "E7 当天查询仍是旧值",
                data.get("practice_count") == 2,
                f"practice_count={data.get('practice_count')}",
            )

            await force_pending_effective_today(child_e)
            response = await client.get(
                f"/api/v1/parent/children/{child_e}/task-template",
                headers=parent_headers,
            )
            data = response.json()["data"]
            check(
                "E8 到生效日后提升为新值",
                data.get("practice_count") == 5 and data.get("pending") is None,
                f"practice_count={data.get('practice_count')}, pending={data.get('pending')}",
            )
    finally:
        await cleanup(
            [child_a, child_b, child_c, child_d, child_e],
            [q["id"] for q in questions],
        )
        await close_database()

    passed = sum(1 for _name, ok, _detail in _results if ok)
    failed = len(_results) - passed
    print("-" * 64)
    print(f"合计 {len(_results)} 项：通过 {passed}，失败 {failed}")
    if failed:
        print("失败明细：")
        for name, ok, detail in _results:
            if not ok:
                print(f"  - {name}: {detail}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))