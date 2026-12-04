from contextlib import asynccontextmanager
from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.common.audit import write_audit
from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import RateLimitMiddleware
from app.core.response import RequestIdMiddleware, error, success
from app.infra.database import AsyncSessionFactory

configure_logging(settings.logging.level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】启动中（{settings.app.environment}）...")
    from app.infra.database import check_database, close_database

    try:
        await check_database()
    except Exception as exc:  # 数据库未就绪时允许先启动，便于分步联调
        logger.warning(f"数据库暂不可用，服务继续启动：{exc}")

    yield

    logger.info("应用关闭中...")
    await close_database()


app = FastAPI(
    title=settings.app.name,
    version="0.1.0",
    debug=settings.app.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:5180",
        "http://127.0.0.1:5180",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIdMiddleware)


@app.get("/health", summary="健康检查")
async def health_check():
    return success(
        {
            "status": "ok",
            "version": app.version,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@app.exception_handler(ApplicationError)
async def handle_application_error(request: Request, exc: ApplicationError):
    logger.warning(f"业务异常 {request.method} {request.url.path}: [{exc.code}] {exc.message}")
    if exc.status_code == 403:
        await _audit_forbidden(request, exc)
    return error(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def _audit_forbidden(request: Request, exc: ApplicationError) -> None:
    """越权访问写审计日志（文档 §5 要求）；审计失败不影响原错误返回。"""
    try:
        principal = getattr(request.state, "principal", None)
        actor_type = "admin" if principal is not None and principal.mode == "admin" else "parent"
        async with AsyncSessionFactory() as session:
            await write_audit(
                session,
                actor_type=actor_type,
                actor_id=principal.account_id if principal is not None else None,
                action_type="forbidden_access",
                target_type="endpoint",
                outcome="denied",
                detail={
                    "method": request.method,
                    "path": request.url.path,
                    "mode": getattr(principal, "mode", None),
                    "message": exc.message,
                },
            )
            await session.commit()
    except Exception as audit_exc:  # pragma: no cover - 审计失败只记日志
        logger.warning(f"越权审计写入失败：{audit_exc}")


_HTTP_ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
}


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException):
    """把手写的 HTTPException（415/413/422 等）纳入统一错误结构，保证前端拿得到 code/message。"""
    code = _HTTP_ERROR_CODES.get(exc.status_code, f"HTTP_{exc.status_code}")
    detail = exc.detail
    message = detail if isinstance(detail, str) and detail else "请求处理失败"
    logger.warning(f"HTTP 异常 {request.method} {request.url.path}: [{code}] {message}")
    response = error(status_code=exc.status_code, code=code, message=message)
    if exc.headers:
        response.headers.update(exc.headers)
    return response


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(str(part) for part in err["loc"] if part != "body"),
            "reason": err["msg"],
        }
        for err in exc.errors()
    ]
    logger.warning(f"参数校验失败 {request.method} {request.url.path}: {details}")
    return error(
        status_code=422,
        code="VALIDATION_ERROR",
        message="参数校验失败",
        details=details,
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    logger.exception(f"未预期异常 {request.method} {request.url.path}: {exc}")
    return error(
        status_code=500,
        code="INTERNAL_ERROR",
        message="服务器内部错误",
    )


from app.modules.accounts.router import router as accounts_router
from app.modules.content.admin_content_router import router as content_admin_content_router
from app.modules.content.admin_router import router as content_admin_router
from app.modules.content.router import router as content_router
from app.modules.grading.router import router as grading_router
from app.modules.ops.admin_router import router as ops_admin_router
from app.modules.ops.router import router as ops_router
from app.modules.parents.router import router as parents_router
from app.modules.pet.admin_router import router as pet_admin_router
from app.modules.pet.router import router as pet_router
from app.modules.plan.router import router as plan_router
from app.modules.rewards.admin_router import router as rewards_admin_router
from app.modules.rewards.router import router as rewards_router
from app.modules.stats.router import router as stats_router
from app.modules.tutoring.admin_router import router as tutoring_admin_router
from app.modules.tutoring.router import router as tutoring_router
from app.modules.tutoring.student_router import router as tutoring_student_router
from app.modules.wrongbook.router import router as wrongbook_router

app.include_router(accounts_router)
app.include_router(content_router)
app.include_router(content_admin_router)
app.include_router(content_admin_content_router)
app.include_router(plan_router)
app.include_router(grading_router)
app.include_router(wrongbook_router)
app.include_router(rewards_router)
app.include_router(rewards_admin_router)
app.include_router(pet_router)
app.include_router(pet_admin_router)
app.include_router(parents_router)
app.include_router(stats_router)
app.include_router(tutoring_router)
app.include_router(tutoring_student_router)
app.include_router(tutoring_admin_router)
app.include_router(ops_router)
app.include_router(ops_admin_router)


if __name__ == "__main__":
    import sys

    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop="asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )
