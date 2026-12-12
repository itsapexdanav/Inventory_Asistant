from alembic import context

from backend.app.config import settings
from backend.app.database import Base, engine
from backend.app.models import entities  # noqa: F401

config = context.config
if context.is_offline_mode():
    context.configure(
        url=settings.resolved_database_url, target_metadata=Base.metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=engine.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()
