import json
import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import RuleConfig

_CACHE_TTL_SECONDS = 60


def _normalize(raw: Any) -> Any:
    """数据库里文本型配置可能带 JSON 引号（如 "session"），读取时统一还原。"""
    if not isinstance(raw, str):
        return raw
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


class RuleConfigService:
    """读取 rule_config 的全局参数（进程内缓存 60 秒）。"""

    _cache: dict[str, Any] = {}
    _loaded_at: float = 0.0

    def __init__(self, session: AsyncSession):
        self.session = session

    async def _load(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._cache and now - self._loaded_at < _CACHE_TTL_SECONDS:
            return self._cache

        result = await self.session.scalars(select(RuleConfig))
        values = {row.config_key: _normalize(row.config_value) for row in result.all()}
        type(self)._cache = values
        type(self)._loaded_at = now
        return values

    async def get(self, key: str, default: Any = None) -> Any:
        values = await self._load()
        return values.get(key, default)

    async def get_number(self, key: str, default: float = 0.0) -> float:
        value = await self.get(key, default)
        if isinstance(value, dict) and "value" in value:
            value = value["value"]
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def invalidate(cls) -> None:
        cls._cache = {}
        cls._loaded_at = 0.0
