import secrets
from typing import Any

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import ModelMixin, TenantMixin, UserMixin


class BailianAppModel(ModelMixin, TenantMixin, UserMixin):
    """百炼应用配置表"""

    __tablename__: str = "bailian_app"
    __table_args__: dict[str, str] = {"comment": "百炼应用配置表"}
    __loader_options__: list[str] = ["created_by", "updated_by", "deleted_by"]

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="智能体名称")
    app_id: Mapped[str] = mapped_column(String(128), nullable=False, comment="百炼应用ID")
    api_key: Mapped[str] = mapped_column(String(256), nullable=False, comment="百炼API Key")
    access_token: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=lambda: secrets.token_urlsafe(32),
        comment="对外调用令牌",
    )
    icon: Mapped[str | None] = mapped_column(String(256), nullable=True, comment="图标")
    default_parameters: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True, comment="百炼默认自定义参数"
    )
    retry_times: Mapped[int] = mapped_column(default=2, nullable=False, comment="接口重试次数")
    request_timeout: Mapped[int] = mapped_column(default=120, nullable=False, comment="读取超时时间(秒)")
    stream_enabled: Mapped[bool] = mapped_column(default=True, nullable=False, comment="是否启用流式响应")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="描述")
