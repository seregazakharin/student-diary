from sqlalchemy import create_engine

from alembic import context
from app.core.config import DB_PATH
from app.models.diary import Base

# Миграции выполняются один раз до запуска Uvicorn
engine = create_engine(f"sqlite:///{DB_PATH}")
with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()
