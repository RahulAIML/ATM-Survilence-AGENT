"""Test fixtures: isolated temp database + FastAPI TestClient."""

import os
import tempfile
from pathlib import Path

import pytest

_tmpdir = tempfile.mkdtemp(prefix="awarex_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmpdir, 'test.db').as_posix()}"
os.environ["MEDIA_DIR"] = str(Path(_tmpdir, "media"))
os.environ["DATA_DIR"] = str(Path(_tmpdir, "data"))
os.environ["CHROMA_DIR"] = str(Path(_tmpdir, "chroma"))
os.environ["THREAT_CONFIG_PATH"] = str(Path(_tmpdir, "threat_weights.json"))
os.environ["AUTH_ENABLED"] = "false"
os.environ["GEMINI_API_KEY"] = ""
os.environ["DEBUG"] = "true"


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
