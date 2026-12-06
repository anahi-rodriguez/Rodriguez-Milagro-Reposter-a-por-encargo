"""20261201_01: allow cliente and optional usuarios.cliente_id.

Run with an explicit existing database path:
    python -m migraciones.v20261201_01_usuarios_cliente PATH_TO_DATABASE

The project database (or another target named reposteria.db) remains blocked by
default. A future operator must stop the app, ensure no SQLite connections or
sidecar files remain, request the exact target's challenge with
--show-protected-confirmation, review its paths and SHA256 state, then pass that
exact output with --confirm-protected. This is a deliberate challenge/response,
not a boolean flag. The two named backup/test databases are permanently blocked.
No challenge or migration is run during import.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import sqlite3
import stat
from pathlib import Path

MIGRATION_NAME = "20261201_01_usuarios_cliente"
TEMP_TABLE = "__usuarios_migracion_20261201_01"
PROJECT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "reposteria.db"
NEVER_MIGRATE_PATHS = (
    Path(r"C:\Respaldos_Dulce_Encargo\reposteria_original_2026-12-01_14-25-52.db"),
    Path(r"C:\Respaldos_Dulce_Encargo\reposteria_pruebas_migracion.db"),
)
NEVER_MIGRATE_NAMES = {path.name.casefold() for path in NEVER_MIGRATE_PATHS}


class MigrationError(RuntimeError):
    """The target database is incompatible with this migration."""


def _tables(connection):
    return [r[0] for r in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )]


def _columns(connection, table):
    return {r["name"] for r in connection.execute(f'PRAGMA table_info("{table}")')}


def _external_sql_dependencies(connection):
    dependencies = []
    objects = connection.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master "
        "WHERE type IN ('view','trigger') AND sql IS NOT NULL ORDER BY type,name"
    )
    for item in objects:
        is_external_trigger = (
            item["type"] == "trigger" and item["tbl_name"].casefold() != "usuarios"
        )
        is_view = item["type"] == "view"
        if (is_view or is_external_trigger) and re.search(
            r"\busuarios\b", item["sql"], flags=re.IGNORECASE
        ):
            dependencies.append(f"{item['type']} {item['name']}")
    return dependencies


def _has_exact_role_check(ddl, expected_roles):
    checks = re.findall(
        r"\bCHECK\s*\(\s*rol\s+IN\s*\(([^()]*)\)\s*\)", ddl, flags=re.IGNORECASE
    )
    all_role_checks = re.findall(
        r"\bCHECK\s*\(\s*rol\b", ddl, flags=re.IGNORECASE
    )
    all_checks = re.findall(r"\bCHECK\s*\(", ddl, flags=re.IGNORECASE)
    if len(checks) != 1 or len(all_role_checks) != 1 or len(all_checks) != 1:
        return False

    roles = []
    for item in checks[0].split(","):
        match = re.fullmatch(r"""\s*(['"])([^'"]+)\1\s*""", item)
        if not match:
            return False
        roles.append(match.group(2).lower())
    return len(roles) == len(expected_roles) and set(roles) == set(expected_roles)


def _schema_signature(connection, table):
    """Return SQLite metadata needed to compare an unaffected table."""
    quoted = '"' + table.replace('"', '""') + '"'
    columns = [
        tuple(row[key] for key in ("cid", "name", "type", "notnull", "dflt_value", "pk", "hidden"))
        for row in connection.execute(f"PRAGMA table_xinfo({quoted})")
    ]
    foreign_keys = [
        tuple(row[key] for key in ("id", "seq", "table", "from", "to", "on_update", "on_delete", "match"))
        for row in connection.execute(f"PRAGMA foreign_key_list({quoted})")
    ]
    indexes = []
    for index in connection.execute(f"PRAGMA index_list({quoted})"):
        name = index["name"].replace("'", "''")
        index_columns = [
            tuple(row[key] for key in ("seqno", "cid", "name"))
            for row in connection.execute(f"PRAGMA index_xinfo('{name}')")
        ]
        indexes.append((index["name"], index["unique"], index["origin"], index["partial"], index_columns))
    ddl = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()[0]
    index_sql = [
        tuple(row)
        for row in connection.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='index' AND tbl_name=? ORDER BY name",
            (table,),
        )
    ]
    triggers = [
        tuple(row)
        for row in connection.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='trigger' AND tbl_name=? ORDER BY name",
            (table,),
        )
    ]
    return ddl, columns, foreign_keys, sorted(indexes), index_sql, triggers


def _same_file(path, protected_path):
    try:
        return path.samefile(protected_path)
    except OSError:
        return False


def _permanently_protected(path):
    if path.name.casefold() in NEVER_MIGRATE_NAMES:
        return True
    return any(_same_file(path, protected) for protected in NEVER_MIGRATE_PATHS)


def _is_protected_project_database(path):
    return (
        path.name.casefold() == "reposteria.db"
        or _same_file(path, PROJECT_DATABASE_PATH)
    )


def _canonical_paths(database_path: str | Path):
    requested = Path(os.path.abspath(Path(database_path).expanduser()))
    try:
        resolved = requested.resolve(strict=True)
    except OSError as error:
        raise MigrationError(f"Cannot resolve explicit database path: {error}") from error
    return requested, resolved


def _file_snapshot(path: Path, *, required: bool):
    """Hash a file and verify its identity/metadata stayed stable while reading."""
    try:
        source = path.open("rb")
    except FileNotFoundError:
        if required:
            raise MigrationError(f"Required database file is missing: {path}")
        try:
            path.stat()
        except FileNotFoundError:
            return ("absent",)
        except OSError as error:
            raise MigrationError(f"Cannot check auxiliary file {path}: {error}") from error
        raise MigrationError(f"Auxiliary file changed state while being checked: {path}")
    except OSError as error:
        raise MigrationError(f"Cannot read file {path}: {error}") from error

    try:
        with source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise MigrationError(f"Expected a regular file: {path}")
            if not before.st_ino:
                raise MigrationError(f"Cannot verify filesystem identity for {path}")
            digest = hashlib.sha256()
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
            after = os.fstat(source.fileno())
        current = path.stat()
    except MigrationError:
        raise
    except OSError as error:
        raise MigrationError(f"Cannot reliably inspect file {path}: {error}") from error

    identity_before = (before.st_dev, before.st_ino)
    identity_after = (after.st_dev, after.st_ino)
    identity_at_path = (current.st_dev, current.st_ino)
    metadata_before = (before.st_size, before.st_mtime_ns)
    metadata_after = (after.st_size, after.st_mtime_ns)
    metadata_at_path = (current.st_size, current.st_mtime_ns)
    if (
        identity_before != identity_after
        or identity_before != identity_at_path
        or metadata_before != metadata_after
        or metadata_before != metadata_at_path
    ):
        raise MigrationError(f"File changed while being checked: {path}")
    return (
        "present", before.st_dev, before.st_ino, before.st_size,
        before.st_mtime_ns, digest.hexdigest(),
    )


def _target_snapshot(resolved_path: Path):
    states = []
    for suffix, required in (("", True), ("-wal", False), ("-shm", False), ("-journal", False)):
        candidate = Path(str(resolved_path) + suffix)
        states.append((suffix or "<database>", _file_snapshot(candidate, required=required)))
    return tuple(states)


def _snapshot_digest(requested_path: Path, resolved_path: Path, state) -> str:
    payload = {
        "requested_path": str(requested_path),
        "resolved_path": str(resolved_path),
        "files": state,
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _authorization_text(requested_path: Path, resolved_path: Path, state) -> str:
    digest = _snapshot_digest(requested_path, resolved_path, state)
    return (
        "AUTHORIZE_PROTECTED_SQLITE_MIGRATION|"
        f"REQUESTED={requested_path}|RESOLVED={resolved_path}|SHA256_STATE={digest}"
    )


def _require_no_sidecars(state):
    pending = [name for name, snapshot in state if snapshot[0] != "absent" and name != "<database>"]
    if pending:
        raise MigrationError(
            "SQLite auxiliary files are present; close the database cleanly first: "
            + ", ".join(pending)
        )


def authorization_challenge(database_path: str | Path) -> str:
    """Build a target-bound confirmation; this function never opens SQLite."""
    requested, resolved = _canonical_paths(database_path)
    if _permanently_protected(resolved):
        raise MigrationError("This target cannot receive a migration authorization")
    if not _is_protected_project_database(resolved):
        raise MigrationError("A confirmation challenge is only for a protected project database")
    state = _target_snapshot(resolved)
    return _authorization_text(requested, resolved, state)


def _is_applied(connection):
    info = list(connection.execute('PRAGMA table_xinfo("usuarios")'))
    expected = [
        ("id", "INTEGER", 0, 1, None, 0),
        ("username", "TEXT", 1, 0, None, 0),
        ("password_hash", "TEXT", 1, 0, None, 0),
        ("rol", "TEXT", 1, 0, None, 0),
        ("activo", "INTEGER", 1, 0, "1", 0),
        ("cliente_id", "INTEGER", 0, 0, None, 0),
    ]
    actual = [
        (
            row["name"], row["type"].upper(), row["notnull"], row["pk"],
            row["dflt_value"], row["hidden"],
        )
        for row in info
    ]
    if actual != expected:
        return False

    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()
    ddl = row[0] if row and row[0] else ""
    if "AUTOINCREMENT" not in ddl.upper() or not _has_exact_role_check(
        ddl, {"admin", "empleado", "cliente"}
    ):
        return False

    foreign_keys = list(connection.execute('PRAGMA foreign_key_list("usuarios")'))
    if len(foreign_keys) != 1:
        return False
    fk = foreign_keys[0]
    if not (
        fk["table"] == "clientes"
        and fk["from"] == "cliente_id"
        and fk["to"] == "id"
        and fk["on_update"].upper() == "NO ACTION"
        and fk["on_delete"].upper() == "NO ACTION"
    ):
        return False

    unique_indexes = []
    for index in connection.execute('PRAGMA index_list("usuarios")'):
        if not index["unique"]:
            continue
        if "partial" in index.keys() and index["partial"]:
            return False
        name = index["name"].replace('"', '""')
        unique_indexes.append([
            row["name"]
            for row in connection.execute(f'PRAGMA index_info("{name}")')
        ])
    return sorted(unique_indexes) == [["cliente_id"], ["username"]]


def _validate_source(connection):
    tables = set(_tables(connection))
    missing = {"usuarios", "clientes"} - tables
    if missing:
        raise MigrationError("Missing tables: " + ", ".join(sorted(missing)))
    dependencies = _external_sql_dependencies(connection)
    if dependencies:
        raise MigrationError(
            "External SQL dependencies on usuarios cannot be preserved safely: "
            + ", ".join(dependencies)
        )
    if "cliente_id" in _columns(connection, "usuarios"):
        if _is_applied(connection):
            return True
        raise MigrationError("cliente_id exists, but migration is incomplete")

    usuarios_info = list(connection.execute('PRAGMA table_xinfo("usuarios")'))
    expected_columns = [
        ("id", "INTEGER", 0, None, 1, 0),
        ("username", "TEXT", 1, None, 0, 0),
        ("password_hash", "TEXT", 1, None, 0, 0),
        ("rol", "TEXT", 1, None, 0, 0),
        ("activo", "INTEGER", 1, "1", 0, 0),
    ]
    actual_columns = [
        (row["name"], row["type"].upper(), row["notnull"], row["dflt_value"], row["pk"], row["hidden"])
        for row in usuarios_info
    ]
    if actual_columns != expected_columns:
        raise MigrationError(
            "Incompatible usuarios schema: columns, types, nullability, defaults, "
            "primary key, or hidden columns differ; no data was changed"
        )

    clientes_info = list(connection.execute('PRAGMA table_info("clientes")'))
    cliente_id = next((row for row in clientes_info if row["name"] == "id"), None)
    if cliente_id is None or cliente_id["type"].upper() != "INTEGER" or cliente_id["pk"] != 1:
        raise MigrationError("Incompatible clientes.id: expected INTEGER PRIMARY KEY")

    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()
    source_ddl = row[0] or ""
    if "autoincrement" not in source_ddl.lower():
        raise MigrationError("usuarios.id is not AUTOINCREMENT; manual review required")
    if not _has_exact_role_check(source_ddl, {"admin", "empleado"}):
        raise MigrationError(
            "Incompatible usuarios role CHECK: expected exactly admin and empleado"
        )
    compact_ddl = re.sub(r"\s+", "", source_ddl).casefold().rstrip(";")
    expected_ddl = (
        "createtableusuarios("
        "idintegerprimarykeyautoincrement,"
        "usernametextnotnullunique,"
        "password_hashtextnotnull,"
        "roltextnotnullcheck(rolin('admin','empleado'))," 
        "activointegernotnulldefault1)"
    )
    if compact_ddl != expected_ddl:
        raise MigrationError(
            "Incompatible usuarios table constraints or options; manual review required"
        )

    unique_indexes = []
    for index in connection.execute('PRAGMA index_list("usuarios")'):
        if not index["unique"]:
            continue
        if "partial" in index.keys() and index["partial"]:
            raise MigrationError("Partial UNIQUE index on usuarios is unsupported")
        index_name = index["name"].replace('"', '""')
        columns = [
            item["name"]
            for item in connection.execute(f'PRAGMA index_info("{index_name}")')
        ]
        unique_indexes.append(columns)
    if unique_indexes != [["username"]]:
        raise MigrationError(
            "Incompatible usuarios UNIQUE constraints: expected only UNIQUE(username)"
        )

    if list(connection.execute('PRAGMA foreign_key_list("usuarios")')):
        raise MigrationError(
            "Unexpected outgoing foreign key on usuarios; manual review required"
        )
    roles = [
        r[0] for r in connection.execute(
            "SELECT DISTINCT rol FROM usuarios WHERE rol NOT IN ('admin','empleado')"
        )
    ]
    if roles:
        raise MigrationError("Unexpected role value(s) in usuarios")

    incoming = []
    for table in tables:
        for fk in connection.execute(f'PRAGMA foreign_key_list("{table}")'):
            if fk["table"] == "usuarios":
                incoming.append(f'{table}.{fk["from"]}')
    if incoming:
        raise MigrationError("Incoming foreign keys to usuarios: " + ", ".join(incoming))
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TEMP_TABLE,)
    ).fetchone():
        raise MigrationError("Temporary migration table already exists")
    return False


def migrate_database(
    database_path: str | Path,
    *,
    protected_authorization: str | None = None,
) -> bool:
    """Apply to an explicit path; protected project DBs require a bound challenge."""
    requested, resolved = _canonical_paths(database_path)
    if not resolved.is_file():
        raise MigrationError(f"Database file does not exist: {resolved}")
    if _permanently_protected(resolved):
        raise MigrationError("Refusing a permanently protected backup/test database")
    protected = _is_protected_project_database(resolved)
    authorized_state = _target_snapshot(resolved)
    if protected:
        expected_authorization = _authorization_text(requested, resolved, authorized_state)
        if not isinstance(protected_authorization, str) or not hmac.compare_digest(
            protected_authorization, expected_authorization
        ):
            raise MigrationError(
                "Protected target rejected: an exact path-and-SHA256 confirmation is required"
            )
    elif protected_authorization is not None:
        raise MigrationError("A protected-target confirmation was supplied for an unprotected path")
    _require_no_sidecars(authorized_state)

    # mode=rw prevents sqlite3 from creating an empty file if the target vanishes.
    connection = sqlite3.connect(
        resolved.as_uri() + "?mode=rw", timeout=30, uri=True
    )
    connection.row_factory = sqlite3.Row
    try:
        main_database = next(
            (row["file"] for row in connection.execute("PRAGMA database_list")
             if row["name"] == "main"),
            None,
        )
        if not main_database:
            raise MigrationError("SQLite did not report the opened main database path")
        try:
            opened_path = Path(main_database).resolve(strict=True)
        except OSError as error:
            raise MigrationError(f"Cannot verify SQLite's opened database path: {error}") from error
        if opened_path != resolved:
            raise MigrationError("SQLite opened a different path than the authorized target")
        if _target_snapshot(resolved) != authorized_state:
            raise MigrationError("Database identity or file state changed while opening SQLite")
        _require_no_sidecars(authorized_state)

        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise MigrationError("Could not enable foreign keys")
        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        if str(journal_mode).lower() != "delete":
            raise MigrationError(
                "Migration requires SQLite journal_mode=DELETE and a cleanly closed database"
            )
        connection.execute("BEGIN EXCLUSIVE")
        if _target_snapshot(resolved) != authorized_state:
            raise MigrationError("Database or auxiliary state changed after acquiring the exclusive lock")
        _require_no_sidecars(authorized_state)

        if _validate_source(connection):
            if list(connection.execute("PRAGMA foreign_key_check")):
                raise MigrationError("Already-migrated database has FK violations")
            connection.rollback()
            return False

        # Recheck immediately before the first schema/data write.
        if _target_snapshot(resolved) != authorized_state:
            raise MigrationError("Database state changed before migration writes")
        _require_no_sidecars(authorized_state)

        old_seq_row = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='usuarios'"
        ).fetchone()
        old_seq = old_seq_row[0] if old_seq_row else 0
        objects = list(connection.execute(
            "SELECT sql FROM sqlite_master WHERE tbl_name='usuarios' "
            "AND type IN ('index','trigger') AND sql IS NOT NULL ORDER BY type,name"
        ))

        connection.execute(f"""CREATE TABLE "{TEMP_TABLE}" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL CHECK (rol IN ('admin','empleado','cliente')),
            activo INTEGER NOT NULL DEFAULT 1,
            cliente_id INTEGER UNIQUE,
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        )""")
        connection.execute(f"""INSERT INTO "{TEMP_TABLE}"
            (id,username,password_hash,rol,activo)
            SELECT id,username,password_hash,rol,activo FROM usuarios""")
        connection.execute("DROP TABLE usuarios")
        connection.execute(f'ALTER TABLE "{TEMP_TABLE}" RENAME TO usuarios')
        for obj in objects:
            connection.execute(obj[0])

        seq_row = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='usuarios'"
        ).fetchone()
        sequence = max(old_seq, seq_row[0] if seq_row else 0)
        if seq_row:
            connection.execute(
                "UPDATE sqlite_sequence SET seq=? WHERE name='usuarios'", (sequence,)
            )
        else:
            connection.execute(
                "INSERT INTO sqlite_sequence(name,seq) VALUES ('usuarios',?)",
                (sequence,),
            )

        if not _is_applied(connection):
            raise MigrationError("Migrated schema failed validation")
        if list(connection.execute("PRAGMA foreign_key_check")):
            raise MigrationError("Migration caused foreign-key violations")
        connection.commit()
        return True
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="explicit existing database path")
    parser.add_argument(
        "--show-protected-confirmation",
        action="store_true",
        help="print the path-and-file-state challenge; does not run the migration",
    )
    parser.add_argument(
        "--confirm-protected",
        help="exact challenge text previously reviewed for this exact database state",
    )
    args = parser.parse_args()
    try:
        if args.show_protected_confirmation:
            print(authorization_challenge(args.database))
            return
        applied = migrate_database(
            args.database, protected_authorization=args.confirm_protected
        )
    except (MigrationError, sqlite3.Error) as error:
        parser.exit(2, f"Migration error: {error}\n")
    state = "applied" if applied else "already applied; no changes"
    print(f"Migration {state}: {MIGRATION_NAME}")


if __name__ == "__main__":
    main()
