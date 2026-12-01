from datetime import timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthenticatedError
from app.core.security import create_access_token, hash_secret, verify_secret
from app.common.utils import utcnow

from .exceptions import (
    ChildLimitReached,
    ConsentAlreadyRecorded,
    InvalidConsentVersion,
    InvalidCredentials,
    InvalidPin,
    PinLocked,
    PinNotSet,
    WeChatAuthFailed,
)
from .models import ChildProfile, ConsentRecord, ParentAccount
from .repository import (
    AdminUserRepository,
    ChildProfileRepository,
    ConsentRecordRepository,
    ParentAccountRepository,
)


class AccountService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.admins = AdminUserRepository(session)
        self.parents = ParentAccountRepository(session)
        self.children = ChildProfileRepository(session)
        self.consents = ConsentRecordRepository(session)

    # ---------- 小程序登录 ----------
    async def wechat_login(self, code: str) -> dict:
        openid, unionid = await self._resolve_openid(code)

        parent = await self.parents.get_by_openid(openid)
        if parent is None:
            parent = ParentAccount(
                openid=openid,
                unionid=unionid,
                pin_hash=hash_secret(settings.app.demo_parent_pin)
                if settings.wechat.auth_mock_enabled
                else None,
            )
            self.parents.add(parent)
            await self.session.flush()
        if parent.status != "active":
            raise ForbiddenError("账号已停用")

        parent.last_login_at = utcnow()
        children = await self.children.list_by_parent(parent.id, 0, 100)
        consent = await self.consents.get(parent.id, settings.app.consent_version)
        await self.session.commit()

        token = create_access_token(
            subject=str(parent.id),
            mode="student",
            expires_delta=timedelta(days=settings.auth.student_token_days),
        )
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": settings.auth.student_token_days * 86400,
            "account": {
                "id": str(parent.id),
                "nickname": parent.nickname,
                "pin_set": bool(parent.pin_hash),
            },
            "children": [self._child_dict(child) for child in children],
            "consent": self._consent_status(consent),
        }

    async def _resolve_openid(self, code: str) -> tuple[str, str | None]:
        if settings.wechat.auth_mock_enabled:
            return settings.wechat.mock_openid, None

        if not settings.wechat.appid or not settings.wechat.secret:
            raise WeChatAuthFailed("微信登录未配置")

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    "https://api.weixin.qq.com/sns/jscode2session",
                    params={
                        "appid": settings.wechat.appid,
                        "secret": settings.wechat.secret,
                        "js_code": code,
                        "grant_type": "authorization_code",
                    },
                )
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise WeChatAuthFailed() from exc

        if data.get("errcode") or not data.get("openid"):
            raise WeChatAuthFailed()
        return str(data["openid"]), data.get("unionid")

    # ---------- 家长模式 ----------
    async def enter_parent_mode(self, parent_id: int, pin: str) -> dict:
        parent = await self.parents.get_by_id(parent_id)
        if parent is None or parent.status != "active":
            raise UnauthenticatedError()
        if not parent.pin_hash:
            raise PinNotSet()

        await self._verify_pin_or_raise(parent, pin)
        await self.session.commit()

        token = create_access_token(
            subject=str(parent.id),
            mode="parent",
            expires_delta=timedelta(minutes=settings.auth.parent_mode_minutes),
        )
        return {
            "parent_mode_token": token,
            "token_type": "Bearer",
            "expires_in": settings.auth.parent_mode_minutes * 60,
        }

    async def set_parent_pin(
        self, parent_id: int, new_pin: str, old_pin: str | None
    ) -> dict:
        parent = await self.parents.get_by_id(parent_id)
        if parent is None or parent.status != "active":
            raise UnauthenticatedError()

        if parent.pin_hash:
            if not old_pin:
                raise InvalidPin("修改家长 PIN 需要输入原 PIN")
            await self._verify_pin_or_raise(parent, old_pin)

        parent.pin_hash = hash_secret(new_pin)
        parent.pin_failed_count = 0
        parent.pin_locked_until = None
        await self.session.commit()
        return {"pin_set": True}

    async def _verify_pin_or_raise(self, parent: ParentAccount, pin: str) -> None:
        now = utcnow()
        if parent.pin_locked_until and parent.pin_locked_until > now:
            raise PinLocked()

        if not verify_secret(pin, parent.pin_hash or ""):
            parent.pin_failed_count += 1
            if parent.pin_failed_count >= settings.auth.pin_max_failures:
                parent.pin_locked_until = now + timedelta(minutes=settings.auth.pin_lock_minutes)
                parent.pin_failed_count = 0
                await self.session.commit()
                raise PinLocked()
            remaining = settings.auth.pin_max_failures - parent.pin_failed_count
            await self.session.commit()
            raise InvalidPin(f"PIN 错误，还可尝试 {remaining} 次")

        parent.pin_failed_count = 0
        parent.pin_locked_until = None

    async def me(self, parent_id: int) -> dict:
        parent = await self.parents.get_by_id(parent_id)
        if parent is None or parent.status != "active":
            raise UnauthenticatedError()

        children = await self.children.list_by_parent(parent_id, 0, 100)
        consent = await self.consents.get(parent_id, settings.app.consent_version)
        return {
            "account": {
                "id": str(parent.id),
                "nickname": parent.nickname,
                "pin_set": bool(parent.pin_hash),
            },
            "children": [self._child_dict(child) for child in children],
            "consent": self._consent_status(consent),
            "mode": "student",
        }

    # ---------- 监护同意 ----------
    async def consent_status(self, parent_id: int) -> dict:
        record = await self.consents.get(parent_id, settings.app.consent_version)
        return self._consent_status(record)

    async def record_consent(self, parent_id: int, version: str) -> dict:
        if version != settings.app.consent_version:
            raise InvalidConsentVersion()

        existing = await self.consents.get(parent_id, version)
        if existing is not None:
            raise ConsentAlreadyRecorded()

        record = ConsentRecord(
            parent_id=parent_id,
            consent_version=version,
            agreed_at=utcnow(),
        )
        self.consents.add(record)
        await self.session.flush()
        await self.session.commit()
        return {
            "id": str(record.id),
            "parent_id": str(record.parent_id),
            "consent_version": record.consent_version,
            "agreed_at": record.agreed_at,
        }

    # ---------- 孩子档案 ----------
    async def list_children(self, parent_id: int, page: int, page_size: int) -> dict:
        total = await self.children.count_by_parent(parent_id)
        items = await self.children.list_by_parent(parent_id, (page - 1) * page_size, page_size)
        return {
            "items": [self._child_dict(child) for child in items],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def create_child(self, parent_id: int, nickname: str) -> dict:
        total = await self.children.count_by_parent(parent_id)
        if total >= settings.app.demo_max_children:
            raise ChildLimitReached()

        child = ChildProfile(parent_id=parent_id, nickname=nickname)
        self.children.add(child)
        await self.session.flush()
        await self.session.commit()
        return self._child_dict(child)

    async def get_child(self, parent_id: int, child_id: int) -> dict:
        child = await self._require_child(parent_id, child_id)
        return self._child_dict(child)

    async def ensure_child(self, parent_id: int, child_id: int) -> None:
        await self._require_child(parent_id, child_id)

    async def update_child(self, parent_id: int, child_id: int, nickname: str) -> dict:
        child = await self._require_child(parent_id, child_id)
        child.nickname = nickname
        await self.session.commit()
        return self._child_dict(child)

    async def _require_child(self, parent_id: int, child_id: int) -> ChildProfile:
        child = await self.children.get_by_id(child_id)
        if child is None:
            raise NotFoundError("孩子档案不存在")
        if child.parent_id != parent_id:
            raise ForbiddenError("不能访问其他家长的孩子")
        return child

    # ---------- 管理员 ----------
    async def admin_login(self, username: str, password: str) -> dict:
        admin = await self.admins.get_by_username(username)
        if (
            admin is None
            or admin.status != "active"
            or not verify_secret(password, admin.password_hash)
        ):
            raise InvalidCredentials()

        admin.last_login_at = utcnow()
        await self.session.commit()

        token = create_access_token(
            subject=str(admin.id),
            mode="admin",
            expires_delta=timedelta(hours=settings.auth.admin_token_hours),
        )
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": settings.auth.admin_token_hours * 3600,
            "admin": {"id": str(admin.id), "display_name": admin.display_name},
        }

    async def admin_me(self, admin_id: int) -> dict:
        admin = await self.admins.get_by_id(admin_id)
        if admin is None or admin.status != "active":
            raise UnauthenticatedError()
        return {
            "id": str(admin.id),
            "username": admin.username,
            "display_name": admin.display_name,
            "status": admin.status,
        }

    # ---------- 序列化 ----------
    @staticmethod
    def _child_dict(child: ChildProfile) -> dict:
        return {
            "id": str(child.id),
            "nickname": child.nickname,
            "grade": child.grade,
            "subject": child.subject,
            "status": child.status,
        }

    @staticmethod
    def _consent_status(record: ConsentRecord | None) -> dict:
        return {
            "version": settings.app.consent_version,
            "required": True,
            "agreed": record is not None,
            "agreed_at": record.agreed_at if record is not None else None,
        }
