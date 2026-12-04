from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import ForbiddenError, UnauthenticatedError
from app.core.security import decode_token

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    """当前登录主体：家长账号（student/parent 模式）或管理员账号（admin 模式）。"""

    account_id: int
    mode: str


async def get_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> Principal:
    if credentials is None:
        raise UnauthenticatedError()

    payload = decode_token(credentials.credentials)
    try:
        account_id = int(payload["sub"])
        mode = str(payload["mode"])
    except (KeyError, TypeError, ValueError) as exc:
        raise UnauthenticatedError() from exc

    principal = Principal(account_id=account_id, mode=mode)
    # 供异常处理器写入越权审计时识别操作者
    request.state.principal = principal
    return principal


async def require_student(principal: Principal = Depends(get_principal)) -> Principal:
    if principal.mode != "student":
        raise ForbiddenError("该接口仅支持学生模式")
    return principal


async def require_parent_mode(principal: Principal = Depends(get_principal)) -> Principal:
    if principal.mode != "parent":
        raise ForbiddenError("请先验证家长 PIN")
    return principal


async def require_family(principal: Principal = Depends(get_principal)) -> Principal:
    """学生模式或家长模式均可访问。"""
    if principal.mode not in ("student", "parent"):
        raise ForbiddenError("该接口仅家长账号可访问")
    return principal


async def require_admin(principal: Principal = Depends(get_principal)) -> Principal:
    if principal.mode != "admin":
        raise ForbiddenError("该接口仅管理员可访问")
    return principal
