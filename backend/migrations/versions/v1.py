import sqlalchemy as sa
from alembic import op

revision = "drishti_001"
down_revision = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("password", sa.String()),
    )
    op.create_table(
        "work_orders",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column(
            "worker",
            sa.String(80),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "reviewer",
            sa.String(80),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("details", sa.JSON, nullable=False),
    )
    op.create_table(
        "inspections",
        sa.Column(
            "id", sa.String(80), sa.ForeignKey("work_orders.id"), primary_key=True
        ),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.Column("data", sa.JSON, nullable=False),
    )


def downgrade():
    for t in ["inspections", "work_orders", "users"]:
        op.drop_table(t)
