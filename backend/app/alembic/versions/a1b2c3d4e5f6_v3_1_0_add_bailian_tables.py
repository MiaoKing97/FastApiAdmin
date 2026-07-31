"""v3_1_0_add_bailian_tables

Revision ID: a1b2c3d4e5f6
Revises: 0306640395d9
Create Date: 2026-06-17 10:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "0306640395d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_COMMON_COLUMNS = [
    sa.Column("id", sa.Integer(), autoincrement=True, nullable=False, comment="主键ID"),
    sa.Column("uuid", sa.String(length=64), nullable=False, comment="UUID全局唯一标识"),
    sa.Column("status", sa.String(length=10), nullable=False, server_default="0", comment="状态(0:正常 1:禁用)"),
    sa.Column("description", sa.Text(), nullable=True, comment="备注/描述"),
    sa.Column("created_time", sa.DateTime(), nullable=False, comment="创建时间"),
    sa.Column("updated_time", sa.DateTime(), nullable=False, comment="更新时间"),
    sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.text("0"), comment="是否已删除"),
    sa.Column("deleted_time", sa.DateTime(), nullable=True, comment="删除时间"),
    sa.Column("tenant_id", sa.Integer(), nullable=False, server_default="1", comment="租户ID"),
    sa.Column("created_id", sa.Integer(), nullable=True, comment="创建人ID"),
    sa.Column("updated_id", sa.Integer(), nullable=True, comment="更新人ID"),
    sa.Column("deleted_id", sa.Integer(), nullable=True, comment="删除人ID"),
]


def upgrade() -> None:
    op.create_table(
        "bailian_app",
        *_COMMON_COLUMNS,
        sa.Column("name", sa.String(length=64), nullable=False, comment="智能体名称"),
        sa.Column("app_id", sa.String(length=128), nullable=False, comment="百炼应用ID"),
        sa.Column("api_key", sa.String(length=256), nullable=False, comment="百炼API Key"),
        sa.Column("access_token", sa.String(length=64), nullable=False, comment="对外调用令牌"),
        sa.Column("icon", sa.String(length=256), nullable=True, comment="图标"),
        sa.Column("default_parameters", sa.JSON(), nullable=True, comment="百炼默认自定义参数"),
        sa.Column("retry_times", sa.Integer(), nullable=False, server_default="2", comment="接口重试次数"),
        sa.Column("request_timeout", sa.Integer(), nullable=False, server_default="120", comment="读取超时时间(秒)"),
        sa.Column("stream_enabled", sa.Boolean(), nullable=False, server_default=sa.text("1"), comment="是否启用流式响应"),
        sa.ForeignKeyConstraint(["tenant_id"], ["sys_tenant.id"], onupdate="CASCADE", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["deleted_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        comment="百炼应用配置表",
    )
    op.create_index(op.f("ix_bailian_app_id"), "bailian_app", ["id"], unique=False)
    op.create_index(op.f("ix_bailian_app_uuid"), "bailian_app", ["uuid"], unique=True)
    op.create_index(op.f("ix_bailian_app_status"), "bailian_app", ["status"], unique=False)
    op.create_index(op.f("ix_bailian_app_created_time"), "bailian_app", ["created_time"], unique=False)
    op.create_index(op.f("ix_bailian_app_is_deleted"), "bailian_app", ["is_deleted"], unique=False)
    op.create_index(op.f("ix_bailian_app_tenant_id"), "bailian_app", ["tenant_id"], unique=False)

    op.create_table(
        "bailian_record",
        *_COMMON_COLUMNS,
        sa.Column("app_config_id", sa.Integer(), nullable=False, comment="应用配置ID"),
        sa.Column("agent_name", sa.String(length=64), nullable=False, comment="智能体名称"),
        sa.Column("question", sa.Text(), nullable=False, comment="用户问题"),
        sa.Column("answer", sa.Text(), nullable=True, comment="智能体回答"),
        sa.Column("session_id", sa.String(length=128), nullable=True, comment="本地会话ID"),
        sa.Column("bailian_session_id", sa.String(length=128), nullable=True, comment="百炼会话ID"),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="web", comment="来源(web/api)"),
        sa.Column("caller", sa.String(length=128), nullable=True, comment="调用方标识"),
        sa.Column("response_time_ms", sa.Integer(), nullable=True, comment="响应耗时(ms)"),
        sa.Column("call_status", sa.String(length=16), nullable=False, server_default="success", comment="调用状态"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="错误信息"),
        sa.ForeignKeyConstraint(["app_config_id"], ["bailian_app.id"]),
        sa.ForeignKeyConstraint(["tenant_id"], ["sys_tenant.id"], onupdate="CASCADE", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["deleted_id"], ["sys_user.id"], onupdate="CASCADE", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        comment="百炼问答记录表",
    )
    op.create_index(op.f("ix_bailian_record_id"), "bailian_record", ["id"], unique=False)
    op.create_index(op.f("ix_bailian_record_uuid"), "bailian_record", ["uuid"], unique=True)
    op.create_index(op.f("ix_bailian_record_status"), "bailian_record", ["status"], unique=False)
    op.create_index(op.f("ix_bailian_record_created_time"), "bailian_record", ["created_time"], unique=False)
    op.create_index(op.f("ix_bailian_record_is_deleted"), "bailian_record", ["is_deleted"], unique=False)
    op.create_index(op.f("ix_bailian_record_tenant_id"), "bailian_record", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_bailian_record_session_id"), "bailian_record", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_bailian_record_session_id"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_tenant_id"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_is_deleted"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_created_time"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_status"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_uuid"), table_name="bailian_record")
    op.drop_index(op.f("ix_bailian_record_id"), table_name="bailian_record")
    op.drop_table("bailian_record")

    op.drop_index(op.f("ix_bailian_app_tenant_id"), table_name="bailian_app")
    op.drop_index(op.f("ix_bailian_app_is_deleted"), table_name="bailian_app")
    op.drop_index(op.f("ix_bailian_app_created_time"), table_name="bailian_app")
    op.drop_index(op.f("ix_bailian_app_status"), table_name="bailian_app")
    op.drop_index(op.f("ix_bailian_app_uuid"), table_name="bailian_app")
    op.drop_index(op.f("ix_bailian_app_id"), table_name="bailian_app")
    op.drop_table("bailian_app")
