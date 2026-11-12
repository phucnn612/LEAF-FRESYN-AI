"""Check PostgreSQL DDL generation without connecting to a database."""

from sqlalchemy import create_mock_engine
from sqlalchemy.orm import configure_mappers

import app.models  # noqa: F401 -- register all model tables before compiling DDL
from app.database import Base


def test_postgresql_ddl_handles_dataset_run_foreign_key_cycle():
    statements: list[str] = []

    def capture(statement, *args, **kwargs):
        statements.append(str(statement.compile(dialect=engine.dialect)).strip())

    engine = create_mock_engine("postgresql+psycopg://", capture)
    configure_mappers()
    Base.metadata.create_all(engine, checkfirst=False)

    dataset_created = next(i for i, sql in enumerate(statements) if sql.startswith("CREATE TABLE dataset ("))
    run_created = next(i for i, sql in enumerate(statements) if sql.startswith("CREATE TABLE pipeline_run ("))
    fk_added = next(i for i, sql in enumerate(statements) if sql.startswith("ALTER TABLE dataset ADD CONSTRAINT fk_dataset_active_run"))
    assert fk_added > max(dataset_created, run_created)

    statements.clear()
    Base.metadata.drop_all(engine, checkfirst=False)
    fk_dropped = next(i for i, sql in enumerate(statements) if sql.startswith("ALTER TABLE dataset DROP CONSTRAINT fk_dataset_active_run"))
    first_table_dropped = next(i for i, sql in enumerate(statements) if sql.startswith("DROP TABLE"))
    assert fk_dropped < first_table_dropped
