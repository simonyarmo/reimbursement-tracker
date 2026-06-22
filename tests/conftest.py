import pytest
import constants


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(constants, "DB_PATH", db_path)
    import db
    db.init_db(db_path)
    return db_path
