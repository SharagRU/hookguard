import os, tempfile, pytest
@pytest.fixture(autouse=True)
def isolated_db(monkeypatch, tmp_path):
    monkeypatch.setenv("HOOKGUARD_DB", str(tmp_path / "test.db"))
    from app import database
    database.DATABASE_PATH = str(tmp_path / "test.db")
    database.init_db()
