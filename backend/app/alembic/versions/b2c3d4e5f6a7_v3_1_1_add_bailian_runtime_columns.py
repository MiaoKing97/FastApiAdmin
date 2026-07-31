"""v3_1_1_add_bailian_runtime_columns

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-06-18 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(table_name: str, column_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return any(column["name"] == column_name for column in inspector.get_columns(table_name))


def upgrade() -> None:
    if not _has_column("bailian_app", "default_parameters"):
        op.add_column(
            "bailian_app",
            sa.Column("default_parameters", sa.JSON(), nullable=True, comment="百炼默认自定义参数"),
        )
    if not _has_column("bailian_app", "retry_times"):
        op.add_column(
            "bailian_app",
            sa.Column("retry_times", sa.Integer(), nullable=False, server_default="2", comment="接口重试次数"),
        )
    if not _has_column("bailian_app", "request_timeout"):
        op.add_column(
            "bailian_app",
            sa.Column("request_timeout", sa.Integer(), nullable=False, server_default="120", comment="读取超时时间(秒)"),
        )
    if not _has_column("bailian_app", "stream_enabled"):
        op.add_column(
            "bailian_app",
            sa.Column("stream_enabled", sa.Boolean(), nullable=False, server_default=sa.text("1"), comment="是否启用流式响应"),
        )


def downgrade() -> None:
    if _has_column("bailian_app", "stream_enabled"):
        op.drop_column("bailian_app", "stream_enabled")
    if _has_column("bailian_app", "request_timeout"):
        op.drop_column("bailian_app", "request_timeout")
    if _has_column("bailian_app", "retry_times"):
        op.drop_column("bailian_app", "retry_times")
    if _has_column("bailian_app", "default_parameters"):
        op.drop_column("bailian_app", "default_parameters")
