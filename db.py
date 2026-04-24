from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

try:
    import mysql.connector
    from mysql.connector import errors as mysql_errors
except ImportError:  # pragma: no cover - depende del entorno local
    mysql = None
    mysql_errors = None


ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
MYSQL_ENV_VARS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
RAW_DB_MODE = os.getenv("DB_MODE", "auto").strip().lower() or "auto"

if RAW_DB_MODE not in {"auto", "mysql", "sqlite"}:
    raise RuntimeError("DB_MODE debe ser auto, mysql o sqlite")


def _sqlite_path_from_env() -> Path:
    raw_path = os.getenv("SQLITE_PATH", "").strip()
    if raw_path:
        return Path(raw_path).expanduser().resolve()
    return (DATA_DIR / "reserveya.db").resolve()


def _mysql_env_configured() -> bool:
    return any(name in os.environ for name in MYSQL_ENV_VARS)


ACTIVE_DB_MODE = "mysql" if RAW_DB_MODE == "mysql" or (RAW_DB_MODE == "auto" and _mysql_env_configured()) else "sqlite"
SQLITE_PATH = _sqlite_path_from_env()
DB_HOST = os.getenv("DB_HOST", "127.0.0.1").strip() or "127.0.0.1"
DB_PORT = int(os.getenv("DB_PORT", "3306").strip() or "3306")
DB_NAME = os.getenv("DB_NAME", "reserveya").strip() or "reserveya"
DB_USER = os.getenv("DB_USER", "root").strip() or "root"
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_CHARSET = "utf8mb4"
DB_COLLATION = "utf8mb4_unicode_ci"


MYSQL_SCHEMA = """
CREATE TABLE IF NOT EXISTS businesses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    session_token VARCHAR(255) DEFAULT NULL,
    business_name VARCHAR(255) NOT NULL,
    owner_name VARCHAR(255) NOT NULL,
    category VARCHAR(255) NOT NULL,
    city VARCHAR(255) NOT NULL,
    address VARCHAR(255) NOT NULL,
    whatsapp VARCHAR(50) NOT NULL,
    cover_tag VARCHAR(255) NOT NULL,
    cover_image MEDIUMTEXT NOT NULL,
    about TEXT NOT NULL,
    public_headline VARCHAR(255) NOT NULL,
    public_subheadline TEXT NOT NULL,
    booking_panel_label VARCHAR(255) NOT NULL,
    confirmation_note TEXT NOT NULL,
    support_message TEXT NOT NULL,
    public_slug VARCHAR(255) NOT NULL UNIQUE,
    optional_email TINYINT(1) NOT NULL DEFAULT 1,
    allow_home_service TINYINT(1) NOT NULL DEFAULT 1,
    notify_booking_created_whatsapp TINYINT(1) NOT NULL DEFAULT 0,
    notify_booking_updates_whatsapp TINYINT(1) NOT NULL DEFAULT 0,
    notify_booking_reminders_whatsapp TINYINT(1) NOT NULL DEFAULT 0,
    reminder_lead_minutes INT NOT NULL DEFAULT 120,
    verification_status VARCHAR(20) NOT NULL DEFAULT 'pending',
    verification_method VARCHAR(20) NOT NULL DEFAULT 'email',
    verification_verified_at VARCHAR(40) NOT NULL DEFAULT '',
    created_at VARCHAR(40) NOT NULL,
    updated_at VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS subscriptions (
    business_id INT PRIMARY KEY,
    selected_plan VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    method VARCHAR(50) NOT NULL,
    payer_name VARCHAR(255) NOT NULL,
    payer_email VARCHAR(255) NOT NULL,
    invoice_number VARCHAR(100) NOT NULL,
    invoice_sent_to VARCHAR(255) NOT NULL,
    last_payment_date VARCHAR(40) NOT NULL,
    last_amount DECIMAL(10, 2) NOT NULL,
    next_billing_date VARCHAR(40) NOT NULL,
    promo_label VARCHAR(255) NOT NULL,
    updated_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_subscriptions_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    position INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    price VARCHAR(100) NOT NULL,
    duration VARCHAR(100) NOT NULL,
    badge VARCHAR(255) NOT NULL,
    mode VARCHAR(50) NOT NULL,
    image MEDIUMTEXT NOT NULL,
    description TEXT NOT NULL,
    CONSTRAINT fk_services_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    position INT NOT NULL,
    reviewer_name VARCHAR(255) NOT NULL,
    reviewer_city VARCHAR(255) NOT NULL,
    reviewer_avatar VARCHAR(50) NOT NULL,
    reviewer_photo MEDIUMTEXT NOT NULL,
    rating INT NOT NULL DEFAULT 5,
    content TEXT NOT NULL,
    review_date_label VARCHAR(100) NOT NULL,
    CONSTRAINT fk_reviews_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS portfolio_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    position INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    image MEDIUMTEXT NOT NULL,
    CONSTRAINT fk_portfolio_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS team_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    position INT NOT NULL,
    member_name VARCHAR(255) NOT NULL,
    member_role VARCHAR(255) NOT NULL,
    member_bio TEXT NOT NULL,
    member_image MEDIUMTEXT NOT NULL,
    CONSTRAINT fk_team_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS schedules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    position INT NOT NULL,
    day_label VARCHAR(50) NOT NULL,
    is_open TINYINT(1) NOT NULL,
    from_time VARCHAR(10) NOT NULL,
    to_time VARCHAR(10) NOT NULL,
    CONSTRAINT fk_schedules_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    customer_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    address VARCHAR(255) NOT NULL,
    service_name VARCHAR(255) NOT NULL,
    service_price VARCHAR(100) NOT NULL,
    service_mode VARCHAR(50) NOT NULL,
    day_label VARCHAR(50) NOT NULL,
    slot_label VARCHAR(100) NOT NULL,
    appointment_date VARCHAR(20) NOT NULL DEFAULT '',
    appointment_at VARCHAR(40) NOT NULL DEFAULT '',
    reminder_due_at VARCHAR(40) NOT NULL DEFAULT '',
    reminder_processed_at VARCHAR(40) NOT NULL DEFAULT '',
    status VARCHAR(50) NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_bookings_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS booking_notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    booking_id INT NOT NULL,
    channel VARCHAR(20) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    destination VARCHAR(255) NOT NULL,
    provider_sid VARCHAR(255) NOT NULL DEFAULT '',
    status VARCHAR(50) NOT NULL,
    message_preview TEXT NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_booking_notifications_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
    CONSTRAINT fk_booking_notifications_booking
        FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS billing_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    invoice_number VARCHAR(100) NOT NULL,
    plan_id VARCHAR(50) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    method VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    sent_to VARCHAR(255) NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_billing_events_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS payment_attempts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    reference VARCHAR(255) NOT NULL UNIQUE,
    selected_plan VARCHAR(50) NOT NULL,
    amount_cents BIGINT NOT NULL,
    currency VARCHAR(10) NOT NULL,
    status VARCHAR(50) NOT NULL,
    payer_name VARCHAR(255) NOT NULL,
    invoice_email VARCHAR(255) NOT NULL,
    redirect_url TEXT NOT NULL,
    expiration_time VARCHAR(40) NOT NULL,
    wompi_transaction_id VARCHAR(255) NOT NULL DEFAULT '',
    wompi_status VARCHAR(50) NOT NULL DEFAULT '',
    wompi_method_type VARCHAR(50) NOT NULL DEFAULT '',
    wompi_environment VARCHAR(20) NOT NULL DEFAULT '',
    invoice_number VARCHAR(100) NOT NULL DEFAULT '',
    raw_response LONGTEXT NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    updated_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_payment_attempts_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS verification_challenges (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_id INT NOT NULL,
    method VARCHAR(20) NOT NULL,
    destination VARCHAR(255) NOT NULL,
    provider VARCHAR(20) NOT NULL,
    provider_sid VARCHAR(255) NOT NULL DEFAULT '',
    code_hash VARCHAR(255) NOT NULL DEFAULT '',
    status VARCHAR(20) NOT NULL,
    attempt_count INT NOT NULL DEFAULT 0,
    expires_at VARCHAR(40) NOT NULL DEFAULT '',
    verified_at VARCHAR(40) NOT NULL DEFAULT '',
    created_at VARCHAR(40) NOT NULL,
    updated_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_verification_challenges_business
        FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS businesses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    session_token TEXT DEFAULT NULL,
    business_name TEXT NOT NULL,
    owner_name TEXT NOT NULL,
    category TEXT NOT NULL,
    city TEXT NOT NULL,
    address TEXT NOT NULL,
    whatsapp TEXT NOT NULL,
    cover_tag TEXT NOT NULL,
    cover_image TEXT NOT NULL,
    about TEXT NOT NULL,
    public_headline TEXT NOT NULL,
    public_subheadline TEXT NOT NULL,
    booking_panel_label TEXT NOT NULL,
    confirmation_note TEXT NOT NULL,
    support_message TEXT NOT NULL,
    public_slug TEXT NOT NULL UNIQUE,
    optional_email INTEGER NOT NULL DEFAULT 1,
    allow_home_service INTEGER NOT NULL DEFAULT 1,
    notify_booking_created_whatsapp INTEGER NOT NULL DEFAULT 0,
    notify_booking_updates_whatsapp INTEGER NOT NULL DEFAULT 0,
    notify_booking_reminders_whatsapp INTEGER NOT NULL DEFAULT 0,
    reminder_lead_minutes INTEGER NOT NULL DEFAULT 120,
    verification_status TEXT NOT NULL DEFAULT 'pending',
    verification_method TEXT NOT NULL DEFAULT 'email',
    verification_verified_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    business_id INTEGER PRIMARY KEY,
    selected_plan TEXT NOT NULL,
    status TEXT NOT NULL,
    method TEXT NOT NULL,
    payer_name TEXT NOT NULL,
    payer_email TEXT NOT NULL,
    invoice_number TEXT NOT NULL,
    invoice_sent_to TEXT NOT NULL,
    last_payment_date TEXT NOT NULL,
    last_amount REAL NOT NULL,
    next_billing_date TEXT NOT NULL,
    promo_label TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    name TEXT NOT NULL,
    price TEXT NOT NULL,
    duration TEXT NOT NULL,
    badge TEXT NOT NULL,
    mode TEXT NOT NULL,
    image TEXT NOT NULL,
    description TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    reviewer_name TEXT NOT NULL,
    reviewer_city TEXT NOT NULL,
    reviewer_avatar TEXT NOT NULL,
    reviewer_photo TEXT NOT NULL DEFAULT '',
    rating INTEGER NOT NULL DEFAULT 5,
    content TEXT NOT NULL,
    review_date_label TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS portfolio_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    image TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS team_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    member_name TEXT NOT NULL,
    member_role TEXT NOT NULL,
    member_bio TEXT NOT NULL,
    member_image TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    day_label TEXT NOT NULL,
    is_open INTEGER NOT NULL,
    from_time TEXT NOT NULL,
    to_time TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL,
    address TEXT NOT NULL,
    service_name TEXT NOT NULL,
    service_price TEXT NOT NULL,
    service_mode TEXT NOT NULL,
    day_label TEXT NOT NULL,
    slot_label TEXT NOT NULL,
    appointment_date TEXT NOT NULL DEFAULT '',
    appointment_at TEXT NOT NULL DEFAULT '',
    reminder_due_at TEXT NOT NULL DEFAULT '',
    reminder_processed_at TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS booking_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    booking_id INTEGER NOT NULL,
    channel TEXT NOT NULL,
    event_type TEXT NOT NULL,
    destination TEXT NOT NULL,
    provider_sid TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    message_preview TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS billing_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    invoice_number TEXT NOT NULL,
    plan_id TEXT NOT NULL,
    amount REAL NOT NULL,
    method TEXT NOT NULL,
    status TEXT NOT NULL,
    sent_to TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS payment_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    reference TEXT NOT NULL UNIQUE,
    selected_plan TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL,
    payer_name TEXT NOT NULL,
    invoice_email TEXT NOT NULL,
    redirect_url TEXT NOT NULL,
    expiration_time TEXT NOT NULL,
    wompi_transaction_id TEXT NOT NULL DEFAULT '',
    wompi_status TEXT NOT NULL DEFAULT '',
    wompi_method_type TEXT NOT NULL DEFAULT '',
    wompi_environment TEXT NOT NULL DEFAULT '',
    invoice_number TEXT NOT NULL DEFAULT '',
    raw_response TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS verification_challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    method TEXT NOT NULL,
    destination TEXT NOT NULL,
    provider TEXT NOT NULL,
    provider_sid TEXT NOT NULL DEFAULT '',
    code_hash TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT NOT NULL DEFAULT '',
    verified_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
"""


class DatabaseError(RuntimeError):
    pass


class DatabaseIntegrityError(DatabaseError):
    pass


class BBCursor:
    def __init__(self, raw_cursor: Any) -> None:
        self.raw_cursor = raw_cursor

    @property
    def lastrowid(self) -> int:
        return int(self.raw_cursor.lastrowid or 0)

    def fetchone(self) -> dict[str, Any] | None:
        row = self.raw_cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.raw_cursor.fetchall()]


class BBConnection:
    def __init__(self, raw_connection: Any, backend: str) -> None:
        self.raw_connection = raw_connection
        self.backend = backend

    def execute(self, query: str, params: list[Any] | tuple[Any, ...] = ()) -> BBCursor:
        normalized_query = query.replace("?", "%s") if self.backend == "mysql" else query
        cursor = self.raw_connection.cursor(dictionary=True) if self.backend == "mysql" else self.raw_connection.cursor()
        try:
            cursor.execute(normalized_query, tuple(params))
        except Exception as error:  # pragma: no cover - depende del entorno local
            if self.backend == "mysql" and mysql_errors and isinstance(error, mysql_errors.IntegrityError):
                raise DatabaseIntegrityError(str(error)) from error
            if self.backend == "sqlite" and isinstance(error, sqlite3.IntegrityError):
                raise DatabaseIntegrityError(str(error)) from error
            raise DatabaseError(str(error)) from error
        return BBCursor(cursor)

    def executescript(self, script: str) -> None:
        try:
            if self.backend == "sqlite":
                self.raw_connection.executescript(script)
                return
            statements = [chunk.strip() for chunk in script.split(";") if chunk.strip()]
            for statement in statements:
                self.execute(statement)
        except Exception as error:  # pragma: no cover - depende del entorno local
            raise DatabaseError(str(error)) from error

    def commit(self) -> None:
        self.raw_connection.commit()

    def rollback(self) -> None:
        self.raw_connection.rollback()

    def close(self) -> None:
        self.raw_connection.close()

    def __enter__(self) -> "BBConnection":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()


def db_mode() -> str:
    return ACTIVE_DB_MODE


def connection_summary() -> dict[str, Any]:
    if ACTIVE_DB_MODE == "sqlite":
        return {"path": str(SQLITE_PATH)}
    return {
        "host": DB_HOST,
        "port": DB_PORT,
        "database": DB_NAME,
        "user": DB_USER,
    }


def _require_connector() -> None:
    if mysql is None:
        raise RuntimeError(
            "Falta instalar mysql-connector-python. Ejecuta: pip install mysql-connector-python"
        )


def _validate_identifier(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise RuntimeError("Los identificadores solo pueden contener letras, numeros y guion bajo")
    return name


def _validate_database_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise RuntimeError("DB_NAME solo puede contener letras, numeros y guion bajo")
    return name


def _connect_mysql(include_database: bool = True) -> BBConnection:
    _require_connector()
    config: dict[str, Any] = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "charset": DB_CHARSET,
        "use_unicode": True,
        "autocommit": False,
        "connection_timeout": 5,
    }
    if include_database:
        config["database"] = DB_NAME
    try:
        return BBConnection(mysql.connector.connect(**config), "mysql")
    except Exception as error:  # pragma: no cover - depende del entorno local
        raise RuntimeError(f"No fue posible conectar con MySQL: {error}") from error


def _connect_sqlite() -> BBConnection:
    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(SQLITE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return BBConnection(connection, "sqlite")


def _connect(include_database: bool = True) -> BBConnection:
    if ACTIVE_DB_MODE == "mysql":
        return _connect_mysql(include_database=include_database)
    return _connect_sqlite()


def ensure_database_exists() -> None:
    if ACTIVE_DB_MODE == "sqlite":
        SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
        return
    database_name = _validate_database_name(DB_NAME)
    with _connect_mysql(include_database=False) as connection:
        connection.execute(
            f"CREATE DATABASE IF NOT EXISTS `{database_name}` CHARACTER SET {DB_CHARSET} COLLATE {DB_COLLATION}"
        )


def get_db() -> BBConnection:
    return _connect(include_database=True)


def table_exists(connection: BBConnection, table_name: str) -> bool:
    validated_name = _validate_identifier(table_name)
    if connection.backend == "sqlite":
        row = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (validated_name,),
        ).fetchone()
        return row is not None

    row = connection.execute(
        """
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        (DB_NAME, validated_name),
    ).fetchone()
    return row is not None


def column_exists(connection: BBConnection, table_name: str, column_name: str) -> bool:
    validated_table_name = _validate_identifier(table_name)
    validated_column_name = _validate_identifier(column_name)
    if connection.backend == "sqlite":
        rows = connection.execute(f"PRAGMA table_info({validated_table_name})").fetchall()
        return any(str(row["name"]) == validated_column_name for row in rows)

    row = connection.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = ? AND table_name = ? AND column_name = ?
        """,
        (DB_NAME, validated_table_name, validated_column_name),
    ).fetchone()
    return row is not None


def _add_column_if_missing(
    connection: BBConnection,
    table_name: str,
    column_name: str,
    mysql_definition: str,
    sqlite_definition: str,
) -> None:
    if column_exists(connection, table_name, column_name):
        return
    definition = mysql_definition if connection.backend == "mysql" else sqlite_definition
    connection.execute(f"ALTER TABLE {_validate_identifier(table_name)} ADD COLUMN {definition}")


def apply_migrations(connection: BBConnection) -> None:
    if connection.backend == "mysql":
        if column_exists(connection, "businesses", "cover_image"):
            connection.execute("ALTER TABLE businesses MODIFY COLUMN cover_image MEDIUMTEXT NOT NULL")
        if column_exists(connection, "services", "image"):
            connection.execute("ALTER TABLE services MODIFY COLUMN image MEDIUMTEXT NOT NULL")

    _add_column_if_missing(
        connection,
        "businesses",
        "notify_booking_created_whatsapp",
        "notify_booking_created_whatsapp TINYINT(1) NOT NULL DEFAULT 0",
        "notify_booking_created_whatsapp INTEGER NOT NULL DEFAULT 0",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "notify_booking_updates_whatsapp",
        "notify_booking_updates_whatsapp TINYINT(1) NOT NULL DEFAULT 0",
        "notify_booking_updates_whatsapp INTEGER NOT NULL DEFAULT 0",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "notify_booking_reminders_whatsapp",
        "notify_booking_reminders_whatsapp TINYINT(1) NOT NULL DEFAULT 0",
        "notify_booking_reminders_whatsapp INTEGER NOT NULL DEFAULT 0",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "reminder_lead_minutes",
        "reminder_lead_minutes INT NOT NULL DEFAULT 120",
        "reminder_lead_minutes INTEGER NOT NULL DEFAULT 120",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "verification_status",
        "verification_status VARCHAR(20) NOT NULL DEFAULT 'pending'",
        "verification_status TEXT NOT NULL DEFAULT 'pending'",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "verification_method",
        "verification_method VARCHAR(20) NOT NULL DEFAULT 'email'",
        "verification_method TEXT NOT NULL DEFAULT 'email'",
    )
    _add_column_if_missing(
        connection,
        "businesses",
        "verification_verified_at",
        "verification_verified_at VARCHAR(40) NOT NULL DEFAULT ''",
        "verification_verified_at TEXT NOT NULL DEFAULT ''",
    )
    _add_column_if_missing(
        connection,
        "reviews",
        "reviewer_photo",
        "reviewer_photo MEDIUMTEXT NOT NULL DEFAULT ''",
        "reviewer_photo TEXT NOT NULL DEFAULT ''",
    )
    _add_column_if_missing(
        connection,
        "bookings",
        "appointment_date",
        "appointment_date VARCHAR(20) NOT NULL DEFAULT ''",
        "appointment_date TEXT NOT NULL DEFAULT ''",
    )
    _add_column_if_missing(
        connection,
        "bookings",
        "appointment_at",
        "appointment_at VARCHAR(40) NOT NULL DEFAULT ''",
        "appointment_at TEXT NOT NULL DEFAULT ''",
    )
    _add_column_if_missing(
        connection,
        "bookings",
        "reminder_due_at",
        "reminder_due_at VARCHAR(40) NOT NULL DEFAULT ''",
        "reminder_due_at TEXT NOT NULL DEFAULT ''",
    )
    _add_column_if_missing(
        connection,
        "bookings",
        "reminder_processed_at",
        "reminder_processed_at VARCHAR(40) NOT NULL DEFAULT ''",
        "reminder_processed_at TEXT NOT NULL DEFAULT ''",
    )


def init_db() -> None:
    ensure_database_exists()
    schema = MYSQL_SCHEMA if ACTIVE_DB_MODE == "mysql" else SQLITE_SCHEMA
    with get_db() as connection:
        connection.executescript(schema)
        apply_migrations(connection)
