"""Database connection and session management for SQLite."""

import sqlite3
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base
from .config import BASE_DIR

# SQLITE_URL = f"sqlite:///{BASE_DIR}/data/database.sqlite"
# For simple SQLite management, we use sqlalchemy:
DATABASE_URL = f"sqlite:///{(BASE_DIR / 'data' / 'database.sqlite').absolute()}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initializes the database, creating all tables."""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency for getting a database session in FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
