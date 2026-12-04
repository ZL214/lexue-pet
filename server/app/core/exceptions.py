from typing import Any


class ApplicationError(Exception):
    """业务异常基类：统一映射为 {code, message, details} 错误响应。"""

    status_code: int = 500
    code: str = "INTERNAL_ERROR"
    message: str = "服务器内部错误"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class BadRequestError(ApplicationError):
    status_code = 400
    code = "BAD_REQUEST"
    message = "请求格式错误"


class UnauthenticatedError(ApplicationError):
    status_code = 401
    code = "UNAUTHENTICATED"
    message = "未登录或登录已过期"


class ForbiddenError(ApplicationError):
    status_code = 403
    code = "FORBIDDEN"
    message = "没有权限执行该操作"


class NotFoundError(ApplicationError):
    status_code = 404
    code = "NOT_FOUND"
    message = "资源不存在"


class ConflictError(ApplicationError):
    status_code = 409
    code = "CONFLICT"
    message = "操作与当前状态冲突"


class SensitiveContent(ApplicationError):
    status_code = 422
    code = "SENSITIVE_CONTENT"
    message = "内容包含不当用语，请修改后再提交"
