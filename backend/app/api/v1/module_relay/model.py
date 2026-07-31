"""接口中转站 ORM 模型"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import ModelMixin, TenantMixin


class RelayConfigModel(ModelMixin, TenantMixin):
    """接口配置表"""

    __tablename__: str = "relay_config"
    __table_args__: dict[str, str] = {"comment": "接口中转站配置表"}
    __loader_options__: list[str] = ["created_by", "updated_by", "deleted_by"]

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="接口名称")
    code: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="接口编码")
    target_url: Mapped[str] = mapped_column(String(500), nullable=False, comment="目标接口地址")
    relay_path: Mapped[str | None] = mapped_column(String(200), nullable=True, comment="中转路径")
    headers: Mapped[str | None] = mapped_column(Text, nullable=True, comment="自定义请求头(JSON数组)")
    request_body: Mapped[str | None] = mapped_column(Text, nullable=True, comment="请求体(JSON)")
    method: Mapped[str | None] = mapped_column(String(20), nullable=True, default="ALL", comment="请求方法")
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="状态(1启用 0禁用)")
    timeout: Mapped[int] = mapped_column(Integer, nullable=False, default=30, comment="超时时间(秒)")
    log_enabled: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="是否记录日志(1是 0否)")
    access_token: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="访问令牌")
    token_enabled: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="是否启用令牌验证(1是 0否)")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="描述")


class RelayLogModel(ModelMixin, TenantMixin):
    """接口调用日志表"""

    __tablename__: str = "relay_log"
    __table_args__: dict[str, str] = {"comment": "接口中转站调用日志表"}
    __loader_options__: list[str] = ["created_by", "updated_by", "deleted_by"]

    config_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="接口配置ID")
    config_name: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="接口名称")
    relay_path: Mapped[str | None] = mapped_column(String(200), nullable=True, comment="中转路径")
    target_url: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="目标地址")
    request_method: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="请求方法")
    request_headers: Mapped[str | None] = mapped_column(Text, nullable=True, comment="请求头JSON")
    request_query: Mapped[str | None] = mapped_column(Text, nullable=True, comment="查询参数JSON")
    request_body: Mapped[str | None] = mapped_column(Text, nullable=True, comment="请求体JSON")
    caller_ip: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="调用方IP")
    caller_ua: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="User-Agent")
    response_code: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="响应状态码")
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True, comment="响应体JSON")
    response_time: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="耗时")
    status: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="状态(success/failed/timeout)")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True, comment="错误信息")
