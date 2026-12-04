"""PostgreSQL engine and request-scoped SQLAlchemy sessions."""

from dataclasses import dataclass

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings

@dataclass(frozen=True)
class DatabaseInfrastructure:
    """Database engine and session factory created for PostgreSQL."""
    engine: Engine
    session_factory: sessionmaker[Session]

def create_database(settings: Settings) -> DatabaseInfrastructure:
    """Create the engine and session factory for 1 app instance."""

    if settings.database_url is None:
        raise ValueError("Database URL must be provided in settings.")

    engine = create_engine(settings.database_url, echo=settings.database_echo_sql)
    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )
    return DatabaseInfrastructure(engine=engine, session_factory=session_factory)
    