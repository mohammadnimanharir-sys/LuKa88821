"""expand device_type enum

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-04-27 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = 'b2c3d4e5f6a7'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('devices', schema=None) as batch_op:
        batch_op.alter_column(
            'device_type',
            existing_type=mysql.ENUM('WS63'),
            type_=mysql.ENUM('WS63', 'WS63E', 'WS63Pro', 'WS63Mini', 'WS63Plus'),
            existing_nullable=False
        )


def downgrade():
    with op.batch_alter_table('devices', schema=None) as batch_op:
        batch_op.alter_column(
            'device_type',
            existing_type=mysql.ENUM('WS63', 'WS63E', 'WS63Pro', 'WS63Mini', 'WS63Plus'),
            type_=mysql.ENUM('WS63'),
            existing_nullable=False
        )
