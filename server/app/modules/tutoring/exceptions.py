from app.core.exceptions import ApplicationError


class SessionEnded(ApplicationError):
    status_code = 409
    code = "SESSION_ENDED"
    message = "辅导会话已结束"


class TranscriptUnconfirmed(ApplicationError):
    status_code = 409
    code = "TRANSCRIPT_UNCONFIRMED"
    message = "请先确认语音转写文本"


class FollowUpLimitReached(ApplicationError):
    status_code = 409
    code = "FOLLOW_UP_LIMIT_REACHED"
    message = "本次辅导追问次数已达上限"


class DailyTutoringLimitReached(ApplicationError):
    status_code = 429
    code = "DAILY_TUTORING_LIMIT_REACHED"
    message = "今日辅导次数已达上限，请明天再来"


class MultipleQuestionsDetected(ApplicationError):
    status_code = 422
    code = "MULTIPLE_QUESTIONS_DETECTED"
    message = "照片中检测到多道题，请只拍一道题后重试"


class AudioTooLong(ApplicationError):
    status_code = 422
    code = "AUDIO_TOO_LONG"
    message = "录音时长超过上限，请缩短后重试"
