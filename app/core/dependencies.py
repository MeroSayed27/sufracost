from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Provide one database session per API request."""

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()