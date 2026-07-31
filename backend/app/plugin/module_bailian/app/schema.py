import secrets
from dataclasses import dataclass
from typing import Any

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.common.enums import QueueEnum
from app.core.base_schema import BaseSchema, UserBySchema
from app.core.validator import DateTimeStr


def _mask_secret(value: str | None) -> str | None:
    if not value:
        return value
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}****{value[-4:]}"


class BailianAppCreateSchema(BaseModel):
    """新增百炼应用配置"""

    name: str = Field(..., description="智能体名称")
    app_id: str = Field(..., description="百炼应用ID")
    api_key: str = Field(..., description="百炼API Key")
    icon: str | None = Field(default=None, description="图标")
    default_parameters: dict[str, Any] | None = Field(default=None, description="百炼默认自定义参数")
    retry_times: int = Field(default=2, ge=0, le=5, description="接口重试次数")
    request_timeout: int = Field(default=120, ge=10, le=300, description="读取超时时间(秒)")
    stream_enabled: bool = Field(default=True, description="是否启用流式响应")
    status: str = Field(default="0", description="是否启用(0:启用 1:禁用)")
    description: str | None = Field(default=None, description="描述")

    @field_validator("name", "app_id", "api_key")
    @classmethod
    def strip_required(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("不能为空")
        return v

    @field_validator("default_parameters")
    @classmethod
    def validate_default_parameters(
        cls, v: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        from ..biz_params import normalize_app_parameters

        return normalize_app_parameters(v)


class BailianAppUpdateSchema(BailianAppCreateSchema):
    """更新百炼应用配置"""

    api_key: str | None = Field(default=None, description="百炼API Key（留空则不修改）")

    @field_validator("api_key")
    @classmethod
    def optional_api_key(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        return v or None


class BailianAppOutSchema(BailianAppCreateSchema, BaseSchema, UserBySchema):
    """百炼应用配置响应"""

    access_token: str = Field(..., description="对外调用令牌")
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("api_key")
    def serialize_api_key(self, value: str) -> str:
        return _mask_secret(value) or "****"

    @field_serializer("access_token")
    def serialize_access_token(self, value: str) -> str:
        return _mask_secret(value) or "****"


class BailianAppDetailSchema(BailianAppOutSchema):
    """详情（含完整密钥，仅管理端详情接口使用）"""

    @field_serializer("api_key")
    def serialize_api_key(self, value: str) -> str:
        return value

    @field_serializer("access_token")
    def serialize_access_token(self, value: str) -> str:
        return value


class BailianBizFieldSchema(BaseModel):
    """业务参数字段定义（无对外默认值；test_placeholder 仅平台测试预填）"""

    key: str
    type: str = "string"
    label: str | None = None
    test_placeholder: str | None = Field(
        default=None,
        description="智能对话页预填占位，不随对外接口下发为固定值",
    )


class BailianAppSimpleSchema(BaseModel):
    """聊天页智能体列表（不含敏感信息）"""

    id: int
    name: str
    icon: str | None = None
    description: str | None = None
    status: str = "0"
    biz_params_enabled: bool = Field(
        default=False,
        description="百炼应用是否使用 input.biz_params",
    )
    biz_param_fields: list[BailianBizFieldSchema] = Field(
        default_factory=list,
        description="需在调用时填写的业务参数字段",
    )
    model_config = ConfigDict(from_attributes=True)


class BailianAppRegenerateTokenSchema(BaseModel):
    """重新生成对外令牌"""

    access_token: str = Field(default_factory=lambda: secrets.token_urlsafe(32))


@dataclass
class BailianAppQueryParam:
    """百炼应用查询参数"""

    def __init__(
        self,
        name: str | None = Query(None, description="智能体名称"),
        app_id: str | None = Query(None, description="百炼应用ID"),
        status: str | None = Query(None, description="是否启用"),
        created_time: list[DateTimeStr] | None = Query(
            None,
            description="创建时间范围",
            examples=["2025-01-01 00:00:00", "2025-12-31 23:59:59"],
        ),
    ) -> None:
        if name:
            self.name = (QueueEnum.like.value, name)
        if app_id:
            self.app_id = (QueueEnum.like.value, app_id)
        if status:
            self.status = (QueueEnum.eq.value, status)
        if created_time and len(created_time) == 2:
            self.created_time = (QueueEnum.between.value, (created_time[0], created_time[1]))
