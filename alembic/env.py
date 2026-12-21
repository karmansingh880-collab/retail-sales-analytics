"""Alembic environment: reads the database URL and the models from the app."""

from logging.config import fileConfig

from alembic import context

import backend.models  # noqa: F401 - registers every table on Base.metadata
from backend.config import get_settings
from backend.database import Base
from backend.db_url import build_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


# Applies migrations to the database named by DATABASE_URL.
def run_migrations_online() -> None:
    engine = build_engine(get_settings().database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations_online()
