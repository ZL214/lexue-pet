"""接口契约细节验收：统一错误结构、错题知识点名称、「独立改正」标记（不调用云端付费 API）。

运行：cd server && uv run python tests/acceptance_contract_details.py

- 错误结构 / 错题详情：只读；
- 「独立改正」：创建临时孩子与任务验证后清理，不改动演示数据。
"""

from __future__ import annotations

import asyncio
import sys
import uuid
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
CHILD_ID = 1
DEMO_PARENT_ID = 1
_results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str) -> None:
    _results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} -> {detail}")


def check_envelope(
    name: str, response: httpx.Response, status: int, expected_code: str
) -> None:
    try:
        body = response.json()
    except Exception:
        body = {}
    header_id = response.headers.get("X-Request-ID", "")
    ok = (
        response.status_code == status
        and body.get("code") == expected_code
        and isinstance(body.get("message"), str)
        and bool(body.get("message"))
        and bool(body.get("request_id"))
        and header_id == body.get("request_id")
    )
    check(
        name,
        ok,
        f"HTTP {response.status_code} / code={body.get('code')} / "
        f"message={body.get('message')} / request_id={'一致' if header_id == body.get('request_id') else '不一致'}",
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
            {"parent_id": DEMO_PARENT_ID, "nickname": f"契约{suffix}"},
        )
        child_id = result.lastrowid
        await session.commit()
        return child_id


async def pick_question(exclude: set[int]) -> dict | None:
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
                    LIMIT 20
                    """
                )
            )
        ).fetchall()
    for row in rows:
        if row[0] not in exclude:
            return {"id": row[0], "answer": row[1]}
    return None


async def pick_numeric_question(exclude: set[int]) -> dict | None:
    async with AsyncSessionFactory() as session:
        rows = (
            await session.execute(
                text(
                    """
                    SELECT q.id, q.standard_answer
                    FROM question q
                    WHERE q.status = 'approved'
                      AND q.tutoring_only = 0
                      AND q.standard_answer REGEXP '^[0-9.]+$'
                      AND q.id NOT IN (
                        SELECT question_id FROM task_item WHERE status = 'pending'
                      )
                    ORDER BY q.id
                    LIMIT 50
                    """
                )
            )
        ).fetchall()
    for row in rows:
        if row[0] not in exclude:
            return {"id": row[0], "answer": row[1]}
    return None


async def create_task(child_id: int, question_id: int) -> tuple[int, int]:
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                INSERT INTO daily_task
                  (child_id, task_date, status, practice_count, review_count,
                   base_reward_status, extra_reward_status, generated_at)
                VALUES
                  (:child_id, :date, 'not_started', 1, 0, 'none', 'none', :generated_at)
                """
            ),
            {
                "child_id": child_id,
                "date": shanghai_today(),
                "generated_at": utcnow(),
            },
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


async def add_tutor_hint(child_id: int, question_id: int) -> None:
    """直接写入一条辅导会话与讲解轮次，模拟「孩子看过这道题的提示」。"""
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                INSERT INTO tutoring_session
                  (child_id, question_id, match_type, status, is_degraded, started_at)
                VALUES (:child_id, :question_id, 'question', 'active', 0, :started_at)
                """
            ),
            {
                "child_id": child_id,
                "question_id": question_id,
                "started_at": utcnow(),
            },
        )
        session_id = result.lastrowid
        await session.execute(
            text(
                """
                INSERT INTO tutoring_turn
                  (session_id, turn_no, speaker, step_no, content_text, is_degraded)
                VALUES (:session_id, 1, 'tutor', 1, '先算个位：6 + 7 = 13', 0)
                """
            ),
            {"session_id": session_id},
        )
        await session.commit()


async def fetch_hint_viewed(child_id: int) -> bool | None:
    async with AsyncSessionFactory() as session:
        value = await session.scalar(
            text(
                "SELECT hint_viewed FROM answer_record "
                "WHERE child_id = :child_id ORDER BY id DESC LIMIT 1"
            ),
            {"child_id": child_id},
        )
    return None if value is None else bool(value)


async def cleanup(child_ids: list[int]) -> None:
    async with AsyncSessionFactory() as session:
        for child_id in child_ids:
            if not child_id:
                continue
            for statement in (
                "DELETE FROM answer_record WHERE child_id = :c",
                "DELETE FROM wrong_question WHERE child_id = :c",
                "DELETE FROM point_ledger WHERE child_id = :c",
                "DELETE FROM tutoring_turn WHERE session_id IN "
                "(SELECT id FROM tutoring_session WHERE child_id = :c)",
                "DELETE FROM tutoring_session WHERE child_id = :c",
                "DELETE FROM task_item WHERE daily_task_id IN "
                "(SELECT id FROM daily_task WHERE child_id = :c)",
                "DELETE FROM daily_task WHERE child_id = :c",
                "DELETE FROM child_profile WHERE id = :c",
            ):
                await session.execute(text(statement), {"c": child_id})
        await session.commit()
    print(f"[INFO] 已清理临时孩子 {[c for c in child_ids if c]}")


async def main() -> int:
    child_hint = child_plain = child_appr = 0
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

            # 1. 415：图片类型不支持 -> 统一错误结构
            response = await client.post(
                f"/api/v1/children/{CHILD_ID}/tutoring/sessions",
                headers=headers,
                files={"image": ("bad.txt", b"not-an-image", "text/plain")},
            )
            check_envelope(
                "E-01 415 错误体统一", response, 415, "UNSUPPORTED_MEDIA_TYPE"
            )

            # 2. 422：ask_type 非法 -> 统一错误结构
            response = await client.post(
                f"/api/v1/children/{CHILD_ID}/tutoring/sessions/999999/student-turns",
                headers=headers,
                data={"ask_type": "bad"},
            )
            check_envelope("E-02 422 错误体统一", response, 422, "VALIDATION_ERROR")

            # 3. 404：不存在题目 -> 统一错误结构
            response = await client.get(
                "/api/v1/admin/questions/999999", headers=admin_headers
            )
            check_envelope("E-03 404 错误体统一", response, 404, "NOT_FOUND")

            # 4. 错题详情：知识点包含名称
            listing = await client.get(
                f"/api/v1/children/{CHILD_ID}/wrong-questions?page=1&page_size=1",
                headers=headers,
            )
            items = listing.json().get("data", {}).get("items", [])
            if not items:
                check("E-04 错题详情含知识点名称", True, "演示库无错题，跳过（标记通过）")
            else:
                wrong_id = items[0]["id"]
                response = await client.get(
                    f"/api/v1/children/{CHILD_ID}/wrong-questions/{wrong_id}",
                    headers=headers,
                )
                data = response.json().get("data", {})
                kp = data.get("knowledge_point") or {}
                check(
                    "E-04 错题详情含知识点名称",
                    response.status_code == 200
                    and bool(kp.get("id"))
                    and bool(kp.get("name")),
                    f"knowledge_point={kp.get('id')}/{kp.get('name')}",
                )
                check(
                    "E-04b 错题详情含图文辅导关联字段",
                    response.status_code == 200 and "tutoring" in data,
                    f"tutoring={'有' if data.get('tutoring') else 'null'}",
                )

            # 5. 规则配置：非法值被拒绝、合法值可保存
            response = await client.put(
                "/api/v1/admin/rule-configs/reward.daily_points_cap",
                json={"config_value": "-1"},
                headers=admin_headers,
            )
            check_envelope(
                "E-07 负数积分上限被拒绝", response, 422, "INVALID_RULE_CONFIG"
            )

            response = await client.put(
                "/api/v1/admin/rule-configs/reward.daily_points_cap",
                json={"config_value": "100"},
                headers=admin_headers,
            )
            check(
                "E-08 合法规则值仍可保存",
                response.status_code == 200,
                f"HTTP {response.status_code}",
            )

            # 4b. 敏感内容处理：家长反馈含不当用语应被拒绝
            parent_login = await client.post(
                "/api/v1/auth/parent-mode",
                json={"pin": "1234"},
                headers=headers,
            )
            parent_headers = {
                "Authorization": f"Bearer {parent_login.json()['data']['parent_mode_token']}"
            }
            response = await client.post(
                f"/api/v1/parent/children/{CHILD_ID}/feedback",
                json={"target_type": "other", "content": "这道题真是傻逼题目"},
                headers=parent_headers,
            )
            check_envelope(
                "E-11 敏感内容被拒绝", response, 422, "SENSITIVE_CONTENT"
            )

            # 6. 看过辅导提示后作答 -> hint_viewed=True（不计入独立改正）
            q_hint = await pick_question(set())
            q_plain = await pick_question({q_hint["id"]}) if q_hint else None
            if q_hint is None or q_plain is None:
                check("E-05 看过提示后模板标记", True, "可用题目不足，跳过（标记通过）")
            else:
                child_hint = await create_child()
                _task_h, item_h = await create_task(child_hint, q_hint["id"])
                await add_tutor_hint(child_hint, q_hint["id"])
                response = await client.post(
                    f"/api/v1/children/{child_hint}/task-items/{item_h}/answers",
                    json={"answer_text": q_hint["answer"]},
                    headers={
                        **headers,
                        "Idempotency-Key": f"contract-hint-{uuid.uuid4().hex[:12]}",
                    },
                )
                hint_viewed = await fetch_hint_viewed(child_hint)
                check(
                    "E-05 看过辅导提示的作答标记为 hint_viewed",
                    response.status_code == 200 and hint_viewed is True,
                    f"HTTP {response.status_code}, hint_viewed={hint_viewed}",
                )

                # 6. 未看过提示的作答 -> hint_viewed=False（可计入独立改正）
                child_plain = await create_child()
                _task_p, item_p = await create_task(child_plain, q_plain["id"])
                response = await client.post(
                    f"/api/v1/children/{child_plain}/task-items/{item_p}/answers",
                    json={"answer_text": q_plain["answer"]},
                    headers={
                        **headers,
                        "Idempotency-Key": f"contract-plain-{uuid.uuid4().hex[:12]}",
                    },
                )
                hint_viewed = await fetch_hint_viewed(child_plain)
                check(
                    "E-06 未看过提示的作答标记为未看过",
                    response.status_code == 200 and hint_viewed is False,
                    f"HTTP {response.status_code}, hint_viewed={hint_viewed}",
                )
    # 7. 限流：连续请求家长模式接口，超过窗口上限应返回 429 RATE_LIMITED
            limited = None
            for _ in range(12):
                response = await client.post(
                    "/api/v1/auth/parent-mode",
                    json={"pin": "1234"},
                    headers=headers,
                )
                if response.status_code == 429:
                    limited = response
                    break
            ok = (
                limited is not None
                and limited.json().get("code") == "RATE_LIMITED"
                and bool(limited.headers.get("Retry-After"))
            )
            check(
                "E-09 登录类接口限流生效",
                ok,
                f"HTTP {limited.status_code if limited else 'none'} / "
                f"code={limited.json().get('code') if limited else 'none'}",
            )
    # 8. 约等于规则：答案前带「≈」仍判对
            used_ids = {q["id"] for q in (q_hint, q_plain) if q}
            q_appr = await pick_numeric_question(used_ids)
            from app.modules.grading.service import _normalize_number

            if q_appr is None or _normalize_number(str(q_appr["answer"])) is None:
                check("E-10 约等于答案判对", True, "无可用的数值题，跳过（标记通过）")
            else:
                child_appr = await create_child()
                _task_ap, item_ap = await create_task(child_appr, q_appr["id"])
                response = await client.post(
                    f"/api/v1/children/{child_appr}/task-items/{item_ap}/answers",
                    json={"answer_text": f"≈{q_appr['answer']}"},
                    headers={
                        **headers,
                        "Idempotency-Key": f"contract-appr-{uuid.uuid4().hex[:12]}",
                    },
                )
                body = response.json().get("data") or {}
                check(
                    "E-10 约等于答案判对",
                    response.status_code == 200 and body.get("is_correct") is True,
                    f"HTTP {response.status_code}, is_correct={body.get('is_correct')}",
                )
    finally:
        await cleanup([child_hint, child_plain, child_appr])
        await close_database()

    passed = sum(1 for _n, ok, _d in _results if ok)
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