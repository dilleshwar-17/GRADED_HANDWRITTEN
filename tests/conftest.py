"""Shared pytest fixtures for the handwritten evaluation test suite."""

import os
import sys

import pytest

# Ensure project root is importable
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


@pytest.fixture(scope="session")
def project_root():
    """Absolute path to the project root directory."""
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def dataset_dir(project_root):
    """Path to the evaluation dataset (may not exist in every checkout)."""
    path = os.path.join(project_root, "data", "dataset")
    if not os.path.isdir(path):
        pytest.skip("Evaluation dataset not available in this checkout")
    return path


@pytest.fixture()
def db_session():
    """In-memory SQLite session with all tables created."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.models import Base

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def api_client():
    """FastAPI TestClient backed by the development database."""
    from fastapi.testclient import TestClient

    from app.db import init_db
    from app.main import app

    init_db()
    return TestClient(app)
