from app.core.exceptions import ApplicationError


class RewardNotClaimable(ApplicationError):
    status_code = 409
    code = "REWARD_NOT_CLAIMABLE"
    message = "奖励暂不可领取"


class RewardAlreadyClaimed(ApplicationError):
    status_code = 409
    code = "REWARD_ALREADY_CLAIMED"
    message = "奖励已领取"


class DailyPointsCapReached(ApplicationError):
    status_code = 409
    code = "DAILY_POINTS_CAP_REACHED"
    message = "今日积分已达上限"


class InsufficientPoints(ApplicationError):
    status_code = 409
    code = "INSUFFICIENT_POINTS"
    message = "积分不足"


class InvalidRuleConfig(ApplicationError):
    status_code = 422
    code = "INVALID_RULE_CONFIG"
    message = "规则配置值不合法"
