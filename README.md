# pg-migration-guard

Zero-dependency PostgreSQL migration lock-safety analyzer and CLI for zero-downtime deployments.

## Checks
- **PG001 (HIGH):** `CREATE INDEX` without `CONCURRENTLY`
- **PG002 (HIGH):** `DROP INDEX` without `CONCURRENTLY`
- **PG003 (HIGH):** `ALTER COLUMN ... TYPE` (full table rewrite under `ACCESS EXCLUSIVE` lock)
- **PG004 (MEDIUM):** `ADD CONSTRAINT` (`FOREIGN KEY` / `CHECK`) without `NOT VALID`
- **PG005 (MEDIUM):** `SET NOT NULL` without prior `CHECK ... NOT VALID` validation

## Usage
```bash
python3 -m pg_migration_guard.cli migrations/*.sql
```

## Tests
```bash
pytest
```
