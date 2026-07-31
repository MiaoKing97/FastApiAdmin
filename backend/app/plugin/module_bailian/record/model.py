from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import ModelMixin, TenantMixin, UserMixin


class BailianRecordModel(ModelMixin, TenantMixin, UserMixin):
    """百炼问答记录表"""

    __tablename__: str = "bailian_record"
    __table_args__: dict[str, str] = {"comment": "百炼问答记录表"}
    __loader_options__: list[str] = ["created_by", "updated_by", "deleted_by"]

    app_config_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bailian_app.id"), nullable=False, comment="应用配置ID"
    )
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="智能体名称")
    question: Mapped[str] = mapped_column(Text, nullable=False, comment="用户问题")
    answer: Mapped[str | None] = mapped_column(Text, nullable=True, comment="智能体回答")
    session_id: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="本地会话ID")
    bailian_session_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, comment="百炼会话ID"
    )
    source: Mapped[str] = mapped_column(
        String(16), nullable=False, default="web", comment="来源(web/api)"
    )
    caller: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="调用方标识")
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="响应耗时(ms)")
    call_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="success", comment="调用状态(success/failed)"
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True, comment="错误信息")
