from app.core.exceptions import ApplicationError


class WeChatAuthFailed(ApplicationError):
    status_code = 401
    code = "WECHAT_AUTH_FAILED"
    message = "微信登录失败，请重试"


class InvalidCredentials(ApplicationError):
    status_code = 401
    code = "INVALID_CREDENTIALS"
    message = "账号或密码错误"


class InvalidPin(ApplicationError):
    status_code = 401
    code = "INVALID_PIN"
    message = "PIN 错误"


class PinLocked(ApplicationError):
    status_code = 423
    code = "PIN_LOCKED"
    message = "PIN 连续错误次数过多，请稍后再试"


class PinNotSet(ApplicationError):
    status_code = 409
    code = "PIN_NOT_SET"
    message = "尚未设置家长 PIN"


class ChildLimitReached(ApplicationError):
    status_code = 409
    code = "CHILD_LIMIT_REACHED"
    message = "演示期每个家长仅支持一个孩子"


class ConsentAlreadyRecorded(ApplicationError):
    status_code = 409
    code = "CONSENT_ALREADY_RECORDED"
    message = "该版本同意书已记录"


class InvalidConsentVersion(ApplicationError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "同意书版本不存在"
