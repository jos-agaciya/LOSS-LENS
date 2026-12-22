from alembic import op
from app.database.base import Base
from app import models

revision="0002_recovery"
down_revision="0001_initial"

def upgrade():
    Base.metadata.create_all(op.get_bind(),checkfirst=True)

def downgrade():
    raise RuntimeError("Restore a verified backup to preserve recovery history")
