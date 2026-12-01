from app.core.exceptions import ApplicationError


class AIUnavailable(ApplicationError):
    status_code = 503
    code = "AI_UNAVAILABLE"
    message = "AI 能力暂不可用"
