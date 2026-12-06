import sqlite3
import os
import shutil

import pytest

import migraciones.v20261201_01_usuarios_cliente as migration_module
from migraciones.v20261201_01_usuarios_cliente import MigrationError, migrate_database


@pytest.fixture
def database_path(tmp_path):
    path = tmp_path / "migration_test.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        PRAGMA foreign_keys=ON;
        CREATE TABLE clientes (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL);
        CREATE TABLE productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            tipo TEXT NOT NULL CHECK (tipo IN ('pastel','cupcake','galleta','postre','otro')),
            precio_base REAL NOT NULL CHECK (precio_base > 0),
            dias_preparacion INTEGER NOT NULL DEFAULT 2 CHECK (dias_preparacion BETWEEN 1 AND 30)
        );
        CREATE TABLE ingredientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            unidad TEXT NOT NULL,
            existencia REAL NOT NULL CHECK (existencia >= 0)
        );
        CREATE TABLE receta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            ingrediente_id INTEGER NOT NULL,
            cantidad REAL NOT NULL CHECK (cantidad > 0),
            UNIQUE (producto_id, ingrediente_id),
            FOREIGN KEY (producto_id) REFERENCES productos(id),
            FOREIGN KEY (ingrediente_id) REFERENCES ingredientes(id)
        );
        CREATE TABLE pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER NOT NULL,
            fecha_pedido TEXT NOT NULL,
            fecha_entrega TEXT NOT NULL,
            direccion TEXT NOT NULL,
            anticipo REAL NOT NULL CHECK (anticipo > 0),
            total REAL NOT NULL CHECK (total > 0),
            estado TEXT NOT NULL DEFAULT 'pendiente'
                CHECK (estado IN ('pendiente','confirmado','en_preparacion','entregado','cancelado')),
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        );
        CREATE TABLE detalle_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL CHECK (cantidad > 0),
            precio_unitario REAL NOT NULL CHECK (precio_unitario >= 0),
            personalizacion TEXT,
            FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        );
        CREATE TABLE usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL CHECK (rol IN ('admin','empleado')),
            activo INTEGER NOT NULL DEFAULT 1
        );
        INSERT INTO clientes (id,nombre) VALUES (4,'historical 1'),(8,'historical 2');
        INSERT INTO usuarios VALUES
            (2,'admin_actual','hash_admin_exact','admin',1),
            (3,'empleado_actual','hash_empleado_exact','empleado',0);
        INSERT INTO usuarios VALUES (30,'deleted_id','unused','empleado',1);
        DELETE FROM usuarios WHERE id=30;
        INSERT INTO productos VALUES (1,'Pastel cacao','pastel',450,2),(2,'Galletas','galleta',250,1);
        INSERT INTO ingredientes VALUES (1,'Harina','kg',20),(2,'Cacao','kg',5);
        INSERT INTO receta VALUES (1,1,1,0.5),(2,2,1,0.25);
        INSERT INTO pedidos VALUES (1,4,'2026-11-01','2026-11-05','Direccion antigua',225,450,'pendiente');
        INSERT INTO detalle_pedido VALUES (1,1,1,1,450,'Chocolate'),(2,1,2,2,250,NULL);
        """
    )
    connection.commit()
    connection.close()
    return path


def connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


BUSINESS_TABLES = (
    "clientes", "productos", "ingredientes", "receta", "pedidos", "detalle_pedido"
)
ALL_TABLES = (*BUSINESS_TABLES, "usuarios")


def capture_database(path):
    connection = connect(path)
    try:
        counts = {
            table: connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            for table in ALL_TABLES
        }
        business_data = {
            table: [tuple(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY rowid')]
            for table in BUSINESS_TABLES
        }
        business_schema = {
            table: migration_module._schema_signature(connection, table)
            for table in BUSINESS_TABLES
        }
        sequences = {
            row["name"]: row["seq"]
            for row in connection.execute("SELECT name,seq FROM sqlite_sequence")
        }
        users = [
            tuple(row)
            for row in connection.execute(
                "SELECT id,username,password_hash,rol,activo FROM usuarios ORDER BY id"
            )
        ]
        foreign_keys = [tuple(row) for row in connection.execute("PRAGMA foreign_key_check")]
        return counts, business_data, business_schema, sequences, users, foreign_keys
    finally:
        connection.close()


def external_sql_objects(path):
    connection = connect(path)
    try:
        return [
            tuple(row)
            for row in connection.execute(
                "SELECT type,name,tbl_name,sql FROM sqlite_master "
                "WHERE type IN ('view','trigger') ORDER BY type,name"
            )
        ]
    finally:
        connection.close()


def test_preserves_ids_usernames_hashes_roles_status_and_sequence(database_path):
    before = capture_database(database_path)
    users_before = before[4]
    sequence_before = before[3]["usuarios"]

    assert migrate_database(database_path) is True
    connection = connect(database_path)
    after = [tuple(row) for row in connection.execute(
        "SELECT id,username,password_hash,rol,activo FROM usuarios ORDER BY id"
    )]
    assert after == users_before
    assert connection.execute(
        "SELECT seq FROM sqlite_sequence WHERE name='usuarios'"
    ).fetchone()[0] == sequence_before
    assert connection.execute(
        "SELECT COUNT(*) FROM usuarios WHERE cliente_id IS NOT NULL"
    ).fetchone()[0] == 0
    connection.close()

    after_snapshot = capture_database(database_path)
    assert after_snapshot[0] == before[0]
    assert after_snapshot[1] == before[1]
    assert after_snapshot[2] == before[2]
    assert {name: value for name, value in after_snapshot[3].items() if name != "usuarios"} == {
        name: value for name, value in before[3].items() if name != "usuarios"
    }
    assert after_snapshot[4] == before[4]
    assert after_snapshot[5] == []


@pytest.mark.parametrize("role", ["admin", "empleado", "cliente"])
def test_accepts_allowed_roles(database_path, role):
    migrate_database(database_path)
    connection = connect(database_path)
    connection.execute(
        "INSERT INTO usuarios(username,password_hash,rol) VALUES(?,?,?)",
        (f"user_{role}", "sample_hash", role),
    )
    connection.commit()
    connection.close()


def test_rejects_invalid_role(database_path):
    migrate_database(database_path)
    connection = connect(database_path)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO usuarios(username,password_hash,rol) VALUES('bad','h','root')"
        )
    connection.rollback()
    connection.close()


def test_client_reference_is_optional_or_valid(database_path):
    migrate_database(database_path)
    connection = connect(database_path)
    connection.execute(
        "INSERT INTO usuarios(username,password_hash,rol) VALUES('no_link','h','cliente')"
    )
    connection.execute(
        "INSERT INTO usuarios(username,password_hash,rol,cliente_id) "
        "VALUES('linked','h','cliente',4)"
    )
    connection.commit()
    assert connection.execute(
        "SELECT cliente_id FROM usuarios WHERE username='no_link'"
    ).fetchone()[0] is None
    assert connection.execute(
        "SELECT cliente_id FROM usuarios WHERE username='linked'"
    ).fetchone()[0] == 4
    connection.close()


def test_same_client_cannot_link_to_two_users(database_path):
    migrate_database(database_path)
    connection = connect(database_path)
    connection.execute(
        "INSERT INTO usuarios(username,password_hash,rol,cliente_id) "
        "VALUES('first','h','cliente',4)"
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO usuarios(username,password_hash,rol,cliente_id) "
            "VALUES('second','h','cliente',4)"
        )
    connection.rollback()
    connection.close()


def test_missing_client_reference_is_rejected(database_path):
    migrate_database(database_path)
    connection = connect(database_path)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO usuarios(username,password_hash,rol,cliente_id) "
            "VALUES('orphan','h','cliente',999)"
        )
    connection.rollback()
    connection.close()


def test_fk_integrity_and_no_historical_associations(database_path):
    migrate_database(database_path)
    connection = connect(database_path)
    assert list(connection.execute("PRAGMA foreign_key_check")) == []
    assert connection.execute(
        "SELECT COUNT(*) FROM usuarios WHERE cliente_id IS NOT NULL"
    ).fetchone()[0] == 0
    connection.close()


def test_second_run_is_idempotent(database_path):
    assert migrate_database(database_path) is True
    connection = connect(database_path)
    before = [tuple(row) for row in connection.execute(
        "SELECT id,username,password_hash,rol,activo,cliente_id FROM usuarios ORDER BY id"
    )]
    connection.close()

    assert migrate_database(database_path) is False
    connection = connect(database_path)
    after = [tuple(row) for row in connection.execute(
        "SELECT id,username,password_hash,rol,activo,cliente_id FROM usuarios ORDER BY id"
    )]
    assert after == before
    assert list(connection.execute("PRAGMA foreign_key_check")) == []
    connection.close()


def test_partial_schema_is_rejected_without_changes(database_path):
    connection = connect(database_path)
    connection.execute("ALTER TABLE usuarios ADD COLUMN cliente_id INTEGER")
    connection.commit()
    before = [tuple(row) for row in connection.execute(
        "SELECT * FROM usuarios ORDER BY id"
    )]
    connection.close()

    with pytest.raises(MigrationError, match="cliente_id exists"):
        migrate_database(database_path)
    connection = connect(database_path)
    after = [tuple(row) for row in connection.execute(
        "SELECT * FROM usuarios ORDER BY id"
    )]
    assert after == before
    connection.close()



def test_foreign_key_failure_rolls_back_schema_and_rows(database_path):
    connection = connect(database_path)
    connection.execute("PRAGMA foreign_keys=OFF")
    connection.execute(
        "CREATE TABLE orphan_refs (client_id INTEGER REFERENCES clientes(id))"
    )
    connection.execute("INSERT INTO orphan_refs(client_id) VALUES(999)")
    connection.commit()
    connection.close()
    before = capture_database(database_path)

    with pytest.raises(MigrationError, match="foreign-key violations"):
        migrate_database(database_path)

    connection = connect(database_path)
    after = capture_database(database_path)
    assert after[:5] == before[:5]
    assert "cliente_id" not in {
        row["name"] for row in connection.execute('PRAGMA table_info("usuarios")')
    }
    assert connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' "
        "AND name='__usuarios_migracion_20261201_01'"
    ).fetchone() is None
    connection.close()



def _create_migrated_variant(
    path,
    role_check="CHECK (rol IN ('admin','empleado','cliente'))",
    fk_target="clientes(id)",
    cliente_id_column="INTEGER UNIQUE",
):
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys=OFF")
    connection.execute("DROP TABLE usuarios")
    connection.execute(f"""CREATE TABLE usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        rol TEXT NOT NULL {role_check},
        activo INTEGER NOT NULL DEFAULT 1,
        cliente_id {cliente_id_column},
        FOREIGN KEY (cliente_id) REFERENCES {fk_target}
    )""")
    if cliente_id_column == "INTEGER":
        connection.execute(
            "CREATE INDEX users_cliente_id_nonunique ON usuarios(cliente_id)"
        )
    connection.commit()
    connection.close()


def test_rejects_temporary_path_named_reposteria_db(database_path, tmp_path):
    import shutil

    candidate = tmp_path / "reposteria.db"
    shutil.copy2(database_path, candidate)
    original_bytes = candidate.read_bytes()
    with pytest.raises(MigrationError, match="Protected target rejected"):
        migrate_database(candidate)
    assert candidate.read_bytes() == original_bytes


def test_rejects_same_file_identity_for_project_database(database_path, monkeypatch):
    monkeypatch.setattr(migration_module, "PROJECT_DATABASE_PATH", database_path)
    original_bytes = database_path.read_bytes()
    with pytest.raises(MigrationError, match="Protected target rejected"):
        migrate_database(database_path)
    assert database_path.read_bytes() == original_bytes


def test_recognizes_exact_migrated_schema(database_path):
    assert migrate_database(database_path) is True
    connection = connect(database_path)
    assert migration_module._is_applied(connection) is True
    connection.close()


def test_rejects_role_check_containing_cliente_but_allowing_extra_role(database_path):
    _create_migrated_variant(
        database_path,
        role_check="CHECK (rol IN ('admin','empleado','cliente','root'))",
    )
    connection = connect(database_path)
    ddl_before = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()[0]
    connection.close()

    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)
    connection = connect(database_path)
    ddl_after = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()[0]
    assert ddl_after == ddl_before
    connection.close()


def test_rejects_incorrect_client_foreign_key(database_path):
    _create_migrated_variant(database_path, fk_target="clientes(nombre)")
    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)


def test_rejects_nonunique_client_index(database_path):
    _create_migrated_variant(database_path, cliente_id_column="INTEGER")
    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)


def test_rejects_nonnullable_client_id(database_path):
    _create_migrated_variant(database_path, cliente_id_column="INTEGER NOT NULL UNIQUE")
    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)


def test_rejects_additional_incompatible_role_check(database_path):
    _create_migrated_variant(
        database_path,
        role_check=(
            "CHECK (rol IN ('admin','empleado','cliente')) "
            "CHECK (rol != 'admin')"
        ),
    )
    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)


def test_rejects_unexpected_cliente_id_default(database_path):
    _create_migrated_variant(
        database_path, cliente_id_column="INTEGER DEFAULT 4 UNIQUE"
    )
    with pytest.raises(MigrationError, match="migration is incomplete"):
        migrate_database(database_path)



def test_rejects_temporary_hardlink_to_project_database(database_path, tmp_path, monkeypatch):
    import os

    alias = tmp_path / "renamed_alias.sqlite"
    try:
        os.link(database_path, alias)
    except OSError as error:
        pytest.skip(f"Hard links are unavailable here: {error}")

    monkeypatch.setattr(migration_module, "PROJECT_DATABASE_PATH", database_path)
    original_bytes = alias.read_bytes()
    with pytest.raises(MigrationError, match="Protected target rejected"):
        migrate_database(alias)
    assert alias.read_bytes() == original_bytes


@pytest.mark.parametrize(
    "name",
    [
        "reposteria_original_2026-12-01_14-25-52.db",
        "reposteria_pruebas_migracion.db",
    ],
)
def test_never_migrates_permanently_protected_backup_names(database_path, tmp_path, name):
    import shutil

    candidate = tmp_path / name
    shutil.copy2(database_path, candidate)
    before = candidate.read_bytes()
    with pytest.raises(MigrationError, match="permanently protected"):
        migrate_database(candidate)
    with pytest.raises(MigrationError, match="cannot receive"):
        migration_module.authorization_challenge(candidate)
    assert candidate.read_bytes() == before


def test_protected_name_requires_exact_state_bound_confirmation(database_path, tmp_path):
    import shutil

    candidate = tmp_path / "reposteria.db"
    shutil.copy2(database_path, candidate)
    with pytest.raises(MigrationError, match="exact path-and-SHA256"):
        migrate_database(candidate, protected_authorization=True)
    with pytest.raises(MigrationError, match="exact path-and-SHA256"):
        migrate_database(candidate, protected_authorization="approve")

    confirmation = migration_module.authorization_challenge(candidate)
    assert migrate_database(candidate, protected_authorization=confirmation) is True
    connection = connect(candidate)
    assert "cliente_id" in {
        row["name"] for row in connection.execute('PRAGMA table_info("usuarios")')
    }
    connection.close()


def test_state_bound_confirmation_expires_when_target_changes(database_path, tmp_path):
    import shutil

    candidate = tmp_path / "reposteria.db"
    shutil.copy2(database_path, candidate)
    confirmation = migration_module.authorization_challenge(candidate)
    connection = connect(candidate)
    connection.execute("UPDATE clientes SET nombre='changed only in temp test DB' WHERE id=4")
    connection.commit()
    connection.close()
    with pytest.raises(MigrationError, match="exact path-and-SHA256"):
        migrate_database(candidate, protected_authorization=confirmation)


def test_rejects_users_schema_with_additional_column_without_changes(database_path):
    connection = connect(database_path)
    connection.execute("ALTER TABLE usuarios ADD COLUMN nota TEXT")
    connection.commit()
    before = [tuple(row) for row in connection.execute("SELECT * FROM usuarios ORDER BY id")]
    schema_before = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()[0]
    connection.close()

    with pytest.raises(MigrationError, match="columns, types"):
        migrate_database(database_path)

    connection = connect(database_path)
    assert [tuple(row) for row in connection.execute("SELECT * FROM usuarios ORDER BY id")] == before
    assert connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
    ).fetchone()[0] == schema_before
    assert connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (migration_module.TEMP_TABLE,),
    ).fetchone() is None
    connection.close()


def test_rejects_unexpected_unique_constraint_before_changes(database_path):
    connection = connect(database_path)
    connection.execute("CREATE UNIQUE INDEX unique_role_test ON usuarios(rol)")
    connection.commit()
    before = [tuple(row) for row in connection.execute("SELECT * FROM usuarios ORDER BY id")]
    connection.close()
    with pytest.raises(MigrationError, match="UNIQUE constraints"):
        migrate_database(database_path)
    connection = connect(database_path)
    assert [tuple(row) for row in connection.execute("SELECT * FROM usuarios ORDER BY id")] == before
    assert connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='index' AND name='unique_role_test'"
    ).fetchone() is not None
    connection.close()


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
@pytest.mark.parametrize("contents", [b"", b"sidecar changed after confirmation"])
def test_change_to_any_sqlite_sidecar_invalidates_challenge(
    database_path, tmp_path, suffix, contents
):
    candidate = tmp_path / "reposteria.db"
    shutil.copy2(database_path, candidate)
    confirmation = migration_module.authorization_challenge(candidate)
    base_file_before = candidate.read_bytes()
    sidecar = type(candidate)(str(candidate) + suffix)
    sidecar.write_bytes(contents)

    with pytest.raises(MigrationError, match="exact path-and-SHA256"):
        migrate_database(candidate, protected_authorization=confirmation)

    assert candidate.read_bytes() == base_file_before


def test_confirmation_cannot_be_reused_for_another_route(database_path, tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    first_dir.mkdir()
    second_dir.mkdir()
    first = first_dir / "reposteria.db"
    second = second_dir / "reposteria.db"
    shutil.copy2(database_path, first)
    shutil.copy2(database_path, second)
    confirmation = migration_module.authorization_challenge(first)
    before = capture_database(second)

    with pytest.raises(MigrationError, match="exact path-and-SHA256"):
        migrate_database(second, protected_authorization=confirmation)

    assert capture_database(second) == before


def test_rejects_auxiliary_whose_state_cannot_be_read(database_path, tmp_path):
    candidate = tmp_path / "reposteria.db"
    shutil.copy2(database_path, candidate)
    confirmation = migration_module.authorization_challenge(candidate)
    base_file_before = candidate.read_bytes()
    inaccessible_aux = type(candidate)(str(candidate) + "-journal")
    inaccessible_aux.mkdir()

    with pytest.raises(MigrationError, match="Cannot read file"):
        migrate_database(candidate, protected_authorization=confirmation)

    assert candidate.read_bytes() == base_file_before


def test_rejects_replacement_between_authorization_and_connection(
    database_path, tmp_path, monkeypatch
):
    candidate_dir = tmp_path / "authorized"
    candidate_dir.mkdir()
    candidate = candidate_dir / "reposteria.db"
    replacement = tmp_path / "replacement.db"
    shutil.copy2(database_path, candidate)
    shutil.copy2(database_path, replacement)
    connection = connect(replacement)
    connection.execute("UPDATE clientes SET nombre='replacement state' WHERE id=4")
    connection.commit()
    connection.close()
    replacement_snapshot = capture_database(replacement)
    confirmation = migration_module.authorization_challenge(candidate)
    real_connect = sqlite3.connect
    migration_uri = candidate.resolve().as_uri() + "?mode=rw"
    swapped = False

    def replace_then_connect(database, *args, **kwargs):
        nonlocal swapped
        if database == migration_uri and not swapped:
            os.replace(replacement, candidate)
            swapped = True
        return real_connect(database, *args, **kwargs)

    monkeypatch.setattr(migration_module.sqlite3, "connect", replace_then_connect)
    with pytest.raises(MigrationError, match="identity or file state changed"):
        migrate_database(candidate, protected_authorization=confirmation)

    assert swapped
    assert capture_database(candidate) == replacement_snapshot


@pytest.mark.parametrize("object_type", ["view", "trigger"])
def test_rejects_external_sql_dependency_without_changes(database_path, object_type):
    connection = connect(database_path)
    if object_type == "view":
        connection.execute(
            "CREATE VIEW vista_usuarios AS SELECT username FROM usuarios"
        )
    else:
        connection.execute(
            """CREATE TRIGGER producto_consulta_usuario AFTER UPDATE ON productos
               BEGIN UPDATE usuarios SET activo=0 WHERE username='admin_actual'; END"""
        )
    connection.commit()
    connection.close()
    before = capture_database(database_path)
    objects_before = external_sql_objects(database_path)

    with pytest.raises(MigrationError, match="External SQL dependencies"):
        migrate_database(database_path)

    assert capture_database(database_path) == before
    assert external_sql_objects(database_path) == objects_before
