"""Test environment. Runs before any ``app`` import because settings are read at import time.

The database comes from TEST_DATABASE_URL (SQL Server in CI) or defaults to a
temporary SQLite file.
"""

import os
import tempfile
from pathlib import Path

_TMP_DIR = Path(tempfile.mkdtemp(prefix="api-tests-"))
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters!"
os.environ["CORS_ORIGINS"] = '["http://localhost:3000"]'
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
)
