"""Tambah tabel yang belum tercakup migrasi awal (users, ba_templates, report_files)
dan perbesar kolom BLOB di MySQL.

Migrasi ini idempoten: database lama yang tabelnya sudah dibuat lewat db.create_all()
tidak akan gagal karena tabel sudah ada.

Revision ID: b7d1c2e9a4f0
Revises: 742bc284ea4c
Create Date: 2026-12-03 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = 'b7d1c2e9a4f0'
down_revision = '742bc284ea4c'
branch_labels = None
depends_on = None


def _binary():
    return sa.LargeBinary().with_variant(mysql.LONGBLOB(), 'mysql')


def _has_table(name):
    return sa.inspect(op.get_bind()).has_table(name)


def upgrade():
    if not _has_table('users'):
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('username', sa.String(length=100), nullable=False),
            sa.Column('password_hash', sa.String(length=255), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('username'),
        )

    if not _has_table('ba_templates'):
        op.create_table(
            'ba_templates',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('olo_alias', sa.String(length=100), nullable=False),
            sa.Column('filename', sa.String(length=255), nullable=False),
            sa.Column('file_content', _binary(), nullable=False),
            sa.Column('file_size', sa.Integer(), nullable=True),
            sa.Column('is_master', sa.Boolean(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('olo_alias'),
        )

    if not _has_table('report_files'):
        op.create_table(
            'report_files',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('filename', sa.String(length=255), nullable=False),
            sa.Column('file_type', sa.String(length=10), nullable=False),
            sa.Column('file_content', _binary(), nullable=False),
            sa.Column('size_bytes', sa.Integer(), nullable=True),
            sa.Column('history_report_id', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['history_report_id'], ['history_reports.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('filename'),
        )

    # Database MySQL lama: BLOB (64 KB) → LONGBLOB
    if op.get_bind().dialect.name == 'mysql':
        for table in ('ba_templates', 'report_files'):
            op.alter_column(table, 'file_content', existing_type=sa.LargeBinary(),
                            type_=mysql.LONGBLOB(), existing_nullable=False)

    # Index untuk pencarian per filename / nama OLO (dibuat bila belum ada)
    insp = sa.inspect(op.get_bind())
    existing = {ix['name'] for ix in insp.get_indexes('history_reports')}
    if 'ix_history_reports_filename' not in existing:
        op.create_index('ix_history_reports_filename', 'history_reports', ['filename'])
    existing = {ix['name'] for ix in insp.get_indexes('master_olo')}
    if 'ix_master_olo_name' not in existing:
        op.create_index('ix_master_olo_name', 'master_olo', ['name'])


def downgrade():
    op.drop_index('ix_master_olo_name', table_name='master_olo')
    op.drop_index('ix_history_reports_filename', table_name='history_reports')
    op.drop_table('report_files')
    op.drop_table('ba_templates')
    op.drop_table('users')
