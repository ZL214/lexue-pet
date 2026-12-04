from typing import Any, Literal

from pydantic import Field

from app.common.schemas import RequestSchema


class BadgeCreateRequest(RequestSchema):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=255)
    condition: dict[str, Any]
    reward_points: int = Field(default=0, ge=0)
    icon_path: str | None = Field(default=None, max_length=512)
    sort_order: int = 0


class BadgeUpdateRequest(RequestSchema):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=255)
    condition: dict[str, Any] | None = None
    reward_points: int | None = Field(default=None, ge=0)
    icon_path: str | None = Field(default=None, max_length=512)
    status: Literal["active", "disabled"] | None = None
    sort_order: int | None = None


class PetSkinCreateRequest(RequestSchema):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=50)
    # 外观的 asset_path 是「配饰」路径，空字符串表示不戴配饰（原样），故只限制长度不限制非空
    asset_path: str = Field(max_length=512)
    sort_order: int = 0


class PetSkinUpdateRequest(RequestSchema):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    asset_path: str | None = Field(default=None, max_length=512)
    status: Literal["active", "disabled"] | None = None
    sort_order: int | None = None


class PetStageAssetUpdateRequest(RequestSchema):
    """阶段形象素材更新：asset_path 必传（缺字段仍 422），但允许空字符串表示暂不配置。"""

    asset_path: str = Field(max_length=512)
