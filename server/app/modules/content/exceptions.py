from app.core.exceptions import ApplicationError


class InvalidQuestion(ApplicationError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "题目内容不合法"


class InvalidStatusTransition(ApplicationError):
    status_code = 409
    code = "INVALID_STATUS_TRANSITION"
    message = "题目状态流转不合法"


class QuestionNotEditable(ApplicationError):
    status_code = 409
    code = "QUESTION_NOT_EDITABLE"
    message = "只有待审核的题目可以修改或撤回"
