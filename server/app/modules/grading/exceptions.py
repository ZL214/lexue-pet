from app.core.exceptions import ApplicationError


class QuestionNotGradable(ApplicationError):
    status_code = 409
    code = "QUESTION_NOT_GRADABLE"
    message = "该题不支持自动判分（应用题仅用于辅导）"
