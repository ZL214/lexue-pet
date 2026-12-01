from app.core.exceptions import ApplicationError


class PetAlreadyAdopted(ApplicationError):
    status_code = 409
    code = "PET_ALREADY_ADOPTED"
    message = "已经领养过宠物了"


class PetNotAdopted(ApplicationError):
    status_code = 404
    code = "PET_NOT_ADOPTED"
    message = "还没有领养宠物"


class InvalidPetSkin(ApplicationError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "宠物外观不存在或已停用"


class BadgeNotClaimable(ApplicationError):
    status_code = 409
    code = "BADGE_NOT_CLAIMABLE"
    message = "徽章条件尚未达成"


class BadgeAlreadyClaimed(ApplicationError):
    status_code = 409
    code = "BADGE_ALREADY_CLAIMED"
    message = "徽章已领取"
