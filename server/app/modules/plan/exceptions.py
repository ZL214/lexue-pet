from app.core.exceptions import ApplicationError


class TaskTemplateRequired(ApplicationError):
    status_code = 409
    code = "TASK_TEMPLATE_REQUIRED"
    message = "请先配置每日任务模板"


class TaskAlreadyStarted(ApplicationError):
    status_code = 409
    code = "TASK_ALREADY_STARTED"
    message = "今日任务已开始，不能重配"


class TaskExpired(ApplicationError):
    status_code = 409
    code = "TASK_EXPIRED"
    message = "任务已过期，不能再作答"


class TaskNotGenerated(ApplicationError):
    status_code = 404
    code = "TASK_NOT_GENERATED"
    message = "今日任务尚未生成"


class QuestionPoolInsufficient(ApplicationError):
    status_code = 409
    code = "QUESTION_POOL_INSUFFICIENT"
    message = "当前知识点范围内没有可用题目，请联系家长或管理员补充题库"
