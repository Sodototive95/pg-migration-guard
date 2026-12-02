from pathlib import Path

from pg_migration_guard import Severity, analyze_sql
from pg_migration_guard.cli import main


def test_detects_blocking_create_and_drop_index() -> None:
    sql = """
    CREATE INDEX idx_users_email ON users (email);
    DROP INDEX idx_users_old;
    """
    findings = analyze_sql(sql)
    assert [f.rule for f in findings] == ["PG001", "PG002"]
    assert all(f.severity == Severity.HIGH for f in findings)


def test_allows_concurrent_index_operations() -> None:
    sql = """
    CREATE INDEX CONCURRENTLY idx_users_email ON users (email);
    DROP INDEX CONCURRENTLY idx_users_old;
    """
    assert analyze_sql(sql) == []


def test_detects_alter_column_type_and_constraints() -> None:
    sql = """
    ALTER TABLE orders ALTER COLUMN amount TYPE bigint;
    ALTER TABLE orders ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id);
    ALTER TABLE orders ALTER COLUMN status SET NOT NULL;
    """
    findings = analyze_sql(sql)
    assert [f.rule for f in findings] == ["PG003", "PG004", "PG005"]


def test_ignores_sql_comments() -> None:
    sql = "-- CREATE INDEX idx_ignored ON users (email);\nSELECT 1;\n"
    assert analyze_sql(sql) == []


def test_cli_exit_codes(tmp_path: Path) -> None:
    safe = tmp_path / "001_safe.sql"
    safe.write_text("CREATE INDEX CONCURRENTLY idx_ok ON t (a);\n", encoding="utf-8")
    assert main([str(safe)]) == 0

    unsafe = tmp_path / "002_unsafe.sql"
    unsafe.write_text("CREATE INDEX idx_bad ON t (a);\n", encoding="utf-8")
    assert main([str(unsafe)]) == 1
