"""API 异常与越权只读验收脚本。

运行：cd server && uv run python tests/acceptance_api_readonly.py

约束：
- 使用 httpx.ASGITransport 进程内调用，不启动端口、不发真实网络请求。
- 只做登录（仅刷新 last_login_at）、读取与非法请求；不新建/修改任务、答案、奖励、题目。
- 不打印任何 token / 密钥。
"""

from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass, field
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 保证 Windows 控制台下中文日志可读（仅影响输出编码，不影响业务）
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # pragma: no cover - 极少数终端不支持时忽略
            pass

from app.infra.database import close_database  # noqa: E402
from app.main import app  # noqa: E402

BASE_URL = "http://test"
CHILD_ID = 1
MISSING_CHILD_ID = 999999
MISSING_ID = 999999


@dataclass
class Results:
    passed: int = 0
    failed: int = 0
    failures: list[str] = field(default_factory=list)

    def record(
        self,
        case_id: str,
        title: str,
        ok: bool,
        actual: str,
        note: str = "",
    ) -> None:
        if ok:
            self.passed += 1
        else:
            self.failed += 1
            self.failures.append(f"{case_id} {title} -> {actual} {note}".strip())
        suffix = f"（{note}）" if note else ""
        print(f"[{'PASS' if ok else 'FAIL'}] {case_id} {title} -> 实际 {actual}{suffix}")

    def summary(self, total: int) -> None:
        print("-" * 64)
        print(f"合计 {total} 项：通过 {self.passed}，失败 {self.failed}")
        if self.failures:
            print("失败明细：")
            for item in self.failures:
                print(f"  - {item}")


def error_of(response: httpx.Response) -> str:
    """提取错误码：统一响应取 code，HTTPException 取 detail。"""
    try:
        payload = response.json()
    except ValueError:
        return "<non-json>"
    if not isinstance(payload, dict):
        return "<non-dict>"
    code = payload.get("code")
    if code:
        return str(code)
    detail = payload.get("detail")
    if detail is None:
        return "<no-code>"
    if isinstance(detail, str):
        return detail if len(detail) <= 60 else f"{detail[:60]}…"
    return str(detail)[:60]


def actual_of(response: httpx.Response) -> str:
    return f"HTTP {response.status_code} / {error_of(response)}"


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def expect(
    results: Results,
    case_id: str,
    title: str,
    response: httpx.Response,
    allowed: set[int],
    *,
    expected_codes: set[str] | None = None,
    note: str = "",
    extra_ok: bool = True,
    extra_note: str = "",
) -> None:
    ok = response.status_code in allowed
    real_note = note
    if ok and not extra_ok:
        ok = False
        real_note = "; ".join(part for part in (note, extra_note) if part)
    if ok and expected_codes is not None and error_of(response) not in expected_codes:
        ok = False
        real_note = "; ".join(
            part
            for part in (
                note,
                f"错误码 {error_of(response)} 不在预期 {sorted(expected_codes)}",
            )
            if part
        )
    results.record(case_id, title, ok, actual_of(response), real_note)


async def login_student(client: httpx.AsyncClient) -> str:
    response = await client.post("/api/v1/auth/wechat/login", json={"code": "demo"})
    if response.status_code != 200:
        raise RuntimeError(f"学生登录失败：HTTP {response.status_code} / {error_of(response)}")
    token = (response.json().get("data") or {}).get("access_token")
    if not token:
        raise RuntimeError("学生登录响应缺少 data.access_token")
    return token


async def login_parent_mode(client: httpx.AsyncClient, student_token: str) -> str:
    response = await client.post(
        "/api/v1/auth/parent-mode",
        json={"pin": "1234"},
        headers=auth(student_token),
    )
    if response.status_code != 200:
        raise RuntimeError(f"家长模式失败：HTTP {response.status_code} / {error_of(response)}")
    data = response.json().get("data") or {}
    token = data.get("parent_mode_token") or data.get("access_token")
    if not token:
        raise RuntimeError("家长模式响应缺少 data.parent_mode_token")
    return token


async def login_admin(client: httpx.AsyncClient) -> str:
    response = await client.post(
        "/api/v1/admin/auth/login",
        json={"username": "admin", "password": "Admin@123"},
    )
    if response.status_code != 200:
        raise RuntimeError(f"管理员登录失败：HTTP {response.status_code} / {error_of(response)}")
    token = (response.json().get("data") or {}).get("access_token")
    if not token:
        raise RuntimeError("管理员登录响应缺少 data.access_token")
    return token


async def run() -> int:
    results = Results()
    total = 0

    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(
            transport=transport,
            base_url=BASE_URL,
            trust_env=False,
            timeout=30.0,
        ) as client:
            # 1. 健康检查：200 + 统一响应结构
            total += 1
            response = await client.get("/health")
            payload: dict = {}
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            keys_ok = {"code", "message", "data", "request_id"}.issubset(payload.keys())
            data_ok = isinstance(payload.get("data"), dict) and payload["data"].get("status") == "ok"
            results.record(
                "CASE-01",
                "GET /health 统一响应结构",
                response.status_code == 200 and keys_ok and data_ok,
                actual_of(response),
                "" if keys_ok and data_ok else f"缺少字段或 data.status 异常；keys={sorted(payload.keys())}",
            )

            # 登录准备（只发 token / 刷新登录时间，不改业务数据）
            try:
                student_token = await login_student(client)
                parent_token = await login_parent_mode(client, student_token)
                admin_token = await login_admin(client)
            except RuntimeError as exc:
                print(f"[FAIL] 登录准备 -> {exc}")
                results.summary(total)
                return 1

            student_headers = auth(student_token)
            parent_headers = auth(parent_token)
            admin_headers = auth(admin_token)

            # 2. 无 token
            total += 1
            response = await client.get(f"/api/v1/children/{CHILD_ID}/tasks/today")
            expect(results, "CASE-02", "无 token 访问学生接口", response, {401}, expected_codes={"UNAUTHENTICATED"})

            # 3. 伪造 token
            total += 1
            forged = (
                "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
                "eyJzdWIiOiIxIiwibW9kZSI6InN0dWRlbnQifQ."
                "forged-signature-not-valid"
            )
            response = await client.get(
                f"/api/v1/children/{CHILD_ID}/tasks/today",
                headers=auth(forged),
            )
            expect(results, "CASE-03", "伪造 token 访问学生接口", response, {401}, expected_codes={"UNAUTHENTICATED"})

            # 4. 学生 token 访问管理员接口
            total += 1
            response = await client.get(
                "/api/v1/admin/questions",
                params={"page": 1, "page_size": 1},
                headers=student_headers,
            )
            expect(results, "CASE-04", "学生 token 访问管理员列表", response, {403}, expected_codes={"FORBIDDEN"})

            # 5. 管理员 token 访问学生接口
            total += 1
            response = await client.get(
                f"/api/v1/children/{CHILD_ID}/tasks/today", headers=admin_headers
            )
            expect(results, "CASE-05", "管理员 token 访问学生接口", response, {403}, expected_codes={"FORBIDDEN"})

            # 6. 家长模式 token 访问学生专属接口
            total += 1
            response = await client.get(
                f"/api/v1/children/{CHILD_ID}/tasks/today", headers=parent_headers
            )
            expect(results, "CASE-06", "家长模式 token 访问学生专属接口", response, {403}, expected_codes={"FORBIDDEN"})

            # 7. 不存在孩子：不能返回 200
            total += 1
            response = await client.get(
                f"/api/v1/children/{MISSING_CHILD_ID}/tasks/today",
                headers=student_headers,
            )
            note = ""
            if response.status_code in (403, 404):
                note = "403/404 均视为合理（越权隐藏或不存在）"
            expect(
                results,
                "CASE-07",
                "学生访问不存在孩子的今日任务",
                response,
                {403, 404},
                expected_codes={"FORBIDDEN", "NOT_FOUND", "TASK_NOT_GENERATED"},
                note=note,
            )

            # 8. TUT-01：错误 MIME 的 image -> 415，且不应进入辅导（AI）逻辑
            from app.modules.tutoring.student_service import StudentTutoringService

            original_create_session = StudentTutoringService.create_session
            probe = {"calls": 0}

            async def _spy_create_session(self, *args, **kwargs):  # noqa: ANN001
                probe["calls"] += 1
                return {"spy": True}

            StudentTutoringService.create_session = _spy_create_session  # type: ignore[method-assign]
            total += 1
            try:
                response = await client.post(
                    f"/api/v1/children/{CHILD_ID}/tutoring/sessions",
                    headers=student_headers,
                    files={"image": ("bad.txt", b"this-is-not-an-image", "text/plain")},
                )
            finally:
                StudentTutoringService.create_session = original_create_session  # type: ignore[method-assign]
            expect(
                results,
                "CASE-08",
                "TUT-01 错误 MIME 图片",
                response,
                {415},
                extra_ok=probe["calls"] == 0,
                extra_note=f"create_session 被调用 {probe['calls']} 次（预期 0）",
            )

            # 9. TUT-04：ask_type 非法 -> 422
            total += 1
            response = await client.post(
                f"/api/v1/children/{CHILD_ID}/tutoring/sessions/{MISSING_ID}/student-turns",
                headers=student_headers,
                data={"ask_type": "bad"},
            )
            expect(results, "CASE-09", "TUT-04 ask_type=bad", response, {422})

            # 10. 缺少 Idempotency-Key 的判分请求 -> 422
            total += 1
            response = await client.post(
                f"/api/v1/children/{CHILD_ID}/task-items/{MISSING_ID}/answers",
                headers=student_headers,
                json={"answer_text": "1"},
            )
            expect(
                results,
                "CASE-10",
                "缺少 Idempotency-Key 提交作答",
                response,
                {422},
                expected_codes={"VALIDATION_ERROR"},
            )

            # 11. 家长模式提交缺必填字段的家长题 -> 422
            total += 1
            response = await client.post(
                f"/api/v1/parent/children/{CHILD_ID}/questions",
                headers=parent_headers,
                json={},
            )
            expect(results, "CASE-11", "家长题缺必填字段", response, {422}, expected_codes={"VALIDATION_ERROR"})

            # 12. 管理员访问不存在的题目详情 -> 404
            total += 1
            response = await client.get(
                f"/api/v1/admin/questions/{MISSING_ID}", headers=admin_headers
            )
            expect(results, "CASE-12", "管理员查看不存在题目详情", response, {404}, expected_codes={"NOT_FOUND"})
    finally:
        await close_database()

    results.summary(total)
    return 0 if results.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
