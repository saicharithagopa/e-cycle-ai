"""User detail fields on assessments (Milestone 3).

Adds the optional detail columns users can provide for a better
recommendation: battery health, brand, hardware specs (storage, RAM),
water damage, data-wiped flag, symptoms and accessories (JSON lists).

Revision ID: 0002_user_details
Revises: 0001_initial
Create Date: 2026-10-21
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_user_details"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_COLUMNS = [
    ("battery_health", sa.Integer()),
    ("brand", sa.String(64)),
    ("storage_gb", sa.Integer()),
    ("ram_gb", sa.Integer()),
    ("water_damage", sa.Boolean()),
    ("data_wiped", sa.Boolean()),
    ("symptoms_json", sa.Text()),
    ("accessories_json", sa.Text()),
]


def upgrade() -> None:
    for name, col_type in _COLUMNS:
        op.add_column("assessments", sa.Column(name, col_type, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("assessments") as batch_op:
        for name, _ in reversed(_COLUMNS):
            batch_op.drop_column(name)
