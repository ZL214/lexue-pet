from datetime import date, datetime, timedelta, timezone

SHANGHAI_TZ = timezone(timedelta(hours=8))


def utcnow() -> datetime:
    """当前 UTC 时间（naive，数据库 DATETIME 列使用）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def shanghai_today() -> date:
    """业务自然日（Asia/Shanghai）。"""
    return datetime.now(SHANGHAI_TZ).date()
