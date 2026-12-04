"""轻量请求限流：保护登录、PIN 验证、辅导上传等高成本/高风险入口。

实现为进程内滑动窗口（演示与单实例部署足够），不依赖 Redis 等外部组件。
命中限制时返回统一错误结构 `429 RATE_LIMITED` 并带 `Retry-After`。
"""

from __future__ import annotations

import re
import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.response import error

# (规则名, 方法, 路径正则, 窗口内最大次数, 窗口秒数)
_RULES: list[tuple[str, str, re.Pattern[str], int, int]] = [
    ("login", "POST", re.compile(r"^/api/v1/auth/wechat/login$"), 10, 60),
    ("parent_mode", "POST", re.compile(r"^/api/v1/auth/parent-mode$"), 10, 60),
    ("admin_login", "POST", re.compile(r"^/api/v1/admin/auth/login$"), 10, 60),
    (
        "tutoring_upload",
        "POST",
        re.compile(r"^/api/v1/children/\d+/tutoring/sessions$"),
        10,
        60,
    ),
    (
        "tutoring_reply",
        "POST",
        re.compile(r"^/api/v1/children/\d+/tutoring/sessions/\d+/tutor-replies$"),
        10,
        60,
    ),
    (
        "tutoring_voice",
        "POST",
        re.compile(r"^/api/v1/children/\d+/tutoring/sessions/\d+/student-turns$"),
        20,
        60,
    ),
]


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def _match(self, request: Request) -> tuple[str, int, int] | None:
        for name, method, pattern, limit, window in _RULES:
            if request.method == method and pattern.match(request.url.path):
                return name, limit, window
        return None

    async def dispatch(self, request: Request, call_next):
        rule = self._match(request)
        if rule is not None:
            name, limit, window = rule
            client = request.client.host if request.client else "unknown"
            bucket = self._hits[(client, name)]
            now = time.monotonic()
            while bucket and now - bucket[0] > window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window - (now - bucket[0])))
                response = error(
                    status_code=429,
                    code="RATE_LIMITED",
                    message="请求过于频繁，请稍后再试",
                )
                response.headers["Retry-After"] = str(retry_after)
                return response
            bucket.append(now)
        return await call_next(request)