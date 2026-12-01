from app.core.exceptions import ApplicationError


class InvalidFeedbackTarget(ApplicationError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "反馈对象不正确"


class FeedbackAlreadyProcessed(ApplicationError):
    status_code = 409
    code = "FEEDBACK_ALREADY_PROCESSED"
    message = "反馈已处理"
