# Database Design

SQLite stores transactional state: users, pipeline runs, findings, tickets, ticket-finding links, evidence metadata and append-only audit logs.
Parquet stores versioned analytical arrays. JSON manifests and evaluation output preserve run provenance.

Foreign keys are enabled, WAL mode is used, and tables include indexes and uniqueness constraints for usernames, ticket numbers and stable case keys.
Alembic configuration is provided in `alembic.ini`; `init_db()` is an application bootstrap for demo and fresh installations.

## Upgrade and historical QA

Stop all writers, set DATA_DIR and DATABASE_URL to the intended existing installation and run these commands from the repository. The backup command expects the database beneath DATA_DIR. For other layouts take a coordinated offline backup of the database, WAL and all associated directories first.

```powershell
.\.venv\Scripts\python.exe -m scripts.backup_demo
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

The backup creates a timestamped backups directory, checks copied bytes and runs SQLite integrity_check. Secure it like the source. Revision 0002_recovery adds the recoveries ledger and creates missing application tables. The previous initial revision was empty. Existing columns remain compatible. SQLite stores normalized UTC without an offset and the ORM restores UTC. Fresh bootstrap also creates missing tables. Downgrade by restoring the whole matching snapshot into a separate location and pointing both settings there.

Keep QA run d1c52455-26a4-4f71-82aa-06dcd3c48c63 and ticket 945f5f96-304f-46bf-adbc-3c871481c4d2 intact. The null actor cannot prove the viewer identity retrospectively. The unsupported historical 48 kWh has no ledger entry and earns no credit. An authorized reviewer can reopen the ticket with a reason referencing the incident. The prior state remains in its audit event. Historical observations without proof cannot be retroactively verified. Legacy invalid transformer and suspected-theft outputs are blocked from affected views. Publish a validated run for current dashboards. For a clean reset use a new directory and database URL as in README. Never reseed over disputed records to correct history.

## Run integrity

For schema 1.1 the simulated dataset fingerprint is SHA-256 over the UTF-8 colon-joined dataset mode, UTC start.isoformat(), UTC end.isoformat() and decimal seed. It fingerprints mock generation inputs. The fixed dataset version and adapter versions accompany it. Default rolling windows therefore change it. Execution IDs and timestamps are separate. Finding IDs are scoped by run to preserve history. Each output SHA-256 covers its actual bytes. The database manifest_sha256 covers the original manifest object serialized using Python json.dumps with sort_keys=True, compact comma and colon separators and no NaNs. manifest_file_sha256 covers the exact manifest.json bytes. Both digest fields live outside that file. Legacy 1.0 used Python dictionary formatting. Its file list and individual hashes are checked against the database without claiming a canonical digest.
