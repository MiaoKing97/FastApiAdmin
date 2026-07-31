"""multi-tenant: migrate remaining single-column unique indexes to composite

Revision ID: 001
Revises:
Create Date: 2026-05-23

大多数表的 (tenant_id, field) 组合唯一索引已由 ORM (TenantMixin + UniqueConstraint)
通过 create_tables() 自动创建。本迁移仅处理剩下两个尚未迁移的索引。
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UNIQUE_RECREATE = [
    ("task_workflow", "code", "uq_task_workflow_code", "uq_task_workflow_tenant_code"),
    ("task_workflow_node_type", "code", "code", "ix_task_workflow_node_type_tenant_code"),
]


def _table_exists(conn, table_name: str) -> bool:
    return bool(
        conn.execute(
            sa.text(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = DATABASE() AND table_name = :t LIMIT 1"
            ),
            {"t": table_name},
        ).scalar()
    )


def _index_exists(conn, table_name: str, index_name: str) -> bool:
    return bool(
        conn.execute(
            sa.text(
                "SELECT 1 FROM information_schema.statistics "
                "WHERE table_schema = DATABASE() AND table_name = :t AND index_name = :i LIMIT 1"
            ),
            {"t": table_name, "i": index_name},
        ).scalar()
    )


def upgrade() -> None:
    conn = op.get_bind()
    for table_name, field, old_name, new_name in UNIQUE_RECREATE:
        if not _table_exists(conn, table_name):
            continue
        if _index_exists(conn, table_name, new_name):
            continue
        if _index_exists(conn, table_name, old_name):
            op.execute(sa.text(f"ALTER TABLE {table_name} DROP INDEX {old_name}"))
        op.execute(
            sa.text(f"ALTER TABLE {table_name} ADD UNIQUE INDEX {new_name} (tenant_id, {field})")
        )


def downgrade() -> None:
    conn = op.get_bind()
    for table_name, field, old_name, new_name in reversed(UNIQUE_RECREATE):
        if not _table_exists(conn, table_name):
            continue
        if _index_exists(conn, table_name, new_name):
            op.execute(sa.text(f"ALTER TABLE {table_name} DROP INDEX {new_name}"))
        if not _index_exists(conn, table_name, old_name):
            op.execute(sa.text(f"ALTER TABLE {table_name} ADD UNIQUE INDEX {old_name} ({field})"))
