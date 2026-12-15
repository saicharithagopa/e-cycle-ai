"""Model-number device catalog (post-Milestone 3 feature).

Creates the device_models table (the catalog fetched from a model number)
and adds the optional model_number column to assessments, so each run
records which model was looked up.

Revision ID: 0003_model_number
Revises: 0002_user_details
Create Date: 2026-10-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_model_number"
down_revision: Union[str, None] = "0002_user_details"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "device_models",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("model_number", sa.String(64), nullable=False),
        sa.Column("model_key", sa.String(64), nullable=False, unique=True),
        sa.Column("device_class", sa.String(64), nullable=False),
        sa.Column("brand", sa.String(64), nullable=False),
        sa.Column("display_name", sa.String(128), nullable=False),
        sa.Column("release_year", sa.Integer(), nullable=False),
    )
    op.create_index("ix_device_models_model_key", "device_models", ["model_key"])
    op.add_column("assessments", sa.Column("model_number", sa.String(64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("assessments") as batch_op:
        batch_op.drop_column("model_number")
    op.drop_index("ix_device_models_model_key", table_name="device_models")
    op.drop_table("device_models")
