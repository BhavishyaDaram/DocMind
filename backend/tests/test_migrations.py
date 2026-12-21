"""The Alembic migration must create exactly the schema the models describe."""
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

BACKEND = Path(__file__).resolve().parents[1]


def _upgrade(db_url: str, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    command.upgrade(cfg, "head")
    return cfg


def test_upgrade_creates_tables_and_matches_models(tmp_path, monkeypatch):
    from app import models  # noqa: F401
    from app.database.base import Base

    url = f"sqlite:///{tmp_path}/migrated.db"
    _upgrade(url, monkeypatch)
    engine = create_engine(url)
    assert {"documents", "query_logs", "eval_runs"} <= set(inspect(engine).get_table_names())
    with engine.connect() as conn:
        drift = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert drift == [], f"models and migration disagree: {drift}"


def test_downgrade_removes_tables(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path}/down.db"
    cfg = _upgrade(url, monkeypatch)
    command.downgrade(cfg, "base")
    assert {"documents", "query_logs", "eval_runs"}.isdisjoint(inspect(create_engine(url)).get_table_names())
