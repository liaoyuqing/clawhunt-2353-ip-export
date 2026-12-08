"""初始表结构：IP 项目、产出、章节、切片、字幕行、导出审计

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-08 09:40:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0001_initial'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _base_columns() -> list[sa.Column]:
    """业务表公共列：主键、租户/站点、审计与软删除。"""
    return [
        sa.Column('id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('org_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('site_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=64), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    op.create_table(
        'ip_project',
        *_base_columns(),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('guest_intro', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_ip_project_org_id', 'ip_project', ['org_id'])
    op.create_index('ix_ip_project_site_id', 'ip_project', ['site_id'])

    op.create_table(
        'ip_output',
        *_base_columns(),
        sa.Column('project_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('speaker', sa.String(length=80), nullable=True),
        sa.Column('at_ms', sa.Integer(), nullable=True),
        sa.Column('review_status', sa.String(length=16), nullable=False),
        sa.Column('guest_confirmed', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['ip_project.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id', 'kind', 'seq', name='uq_ip_output_project_kind_seq'),
        sa.CheckConstraint("kind in ('key_point', 'quote')", name='ck_ip_output_kind'),
        sa.CheckConstraint(
            "review_status in ('draft', 'pending', 'approved', 'rejected')",
            name='ck_ip_output_review_status',
        ),
    )
    op.create_index('ix_ip_output_org_id', 'ip_output', ['org_id'])
    op.create_index('ix_ip_output_site_id', 'ip_output', ['site_id'])
    op.create_index('ix_ip_output_project_id', 'ip_output', ['project_id'])

    op.create_table(
        'ip_chapter',
        *_base_columns(),
        sa.Column('project_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('start_ms', sa.Integer(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['ip_project.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id', 'seq', name='uq_ip_chapter_project_seq'),
    )
    op.create_index('ix_ip_chapter_org_id', 'ip_chapter', ['org_id'])
    op.create_index('ix_ip_chapter_site_id', 'ip_chapter', ['site_id'])
    op.create_index('ix_ip_chapter_project_id', 'ip_chapter', ['project_id'])

    op.create_table(
        'ip_slice',
        *_base_columns(),
        sa.Column('project_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('start_ms', sa.Integer(), nullable=False),
        sa.Column('end_ms', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['ip_project.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id', 'seq', name='uq_ip_slice_project_seq'),
    )
    op.create_index('ix_ip_slice_org_id', 'ip_slice', ['org_id'])
    op.create_index('ix_ip_slice_site_id', 'ip_slice', ['site_id'])
    op.create_index('ix_ip_slice_project_id', 'ip_slice', ['project_id'])

    op.create_table(
        'ip_slice_line',
        *_base_columns(),
        sa.Column('slice_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('start_ms', sa.Integer(), nullable=False),
        sa.Column('end_ms', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['slice_id'], ['ip_slice.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slice_id', 'seq', name='uq_ip_slice_line_slice_seq'),
    )
    op.create_index('ix_ip_slice_line_org_id', 'ip_slice_line', ['org_id'])
    op.create_index('ix_ip_slice_line_site_id', 'ip_slice_line', ['site_id'])
    op.create_index('ix_ip_slice_line_slice_id', 'ip_slice_line', ['slice_id'])

    op.create_table(
        'ip_export_audit',
        *_base_columns(),
        sa.Column('project_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('operator', sa.String(length=64), nullable=False),
        sa.Column('export_format', sa.String(length=8), nullable=False),
        sa.Column('filename', sa.String(length=160), nullable=False),
        sa.Column('byte_size', sa.Integer(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('exported_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['ip_project.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("export_format in ('md', 'docx', 'srt')", name='ck_ip_export_audit_format'),
    )
    op.create_index('ix_ip_export_audit_org_id', 'ip_export_audit', ['org_id'])
    op.create_index('ix_ip_export_audit_site_id', 'ip_export_audit', ['site_id'])
    op.create_index('ix_ip_export_audit_project_id', 'ip_export_audit', ['project_id'])


def downgrade() -> None:
    op.drop_table('ip_export_audit')
    op.drop_table('ip_slice_line')
    op.drop_table('ip_slice')
    op.drop_table('ip_chapter')
    op.drop_table('ip_output')
    op.drop_table('ip_project')
