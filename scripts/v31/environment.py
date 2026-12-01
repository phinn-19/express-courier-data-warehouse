"""Destination checks for the v3.1 path; no loading or transformation."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER = r"LAPTOP-FEPL79DG\SQLEXPRESS"
DATABASE = "ExpressCourierDW_V3_1"
DRIVER = "ODBC Driver 18 for SQL Server"
SCHEMAS = (
    "raw", "stg", "transform", "dw", "audit", "quarantine",
    "mart_delivery", "mart_hub", "mart_transfer", "mart_staff",
)


class DestinationRefused(RuntimeError):
    pass


def validate_destination(server: str, database: str) -> None:
    # Deliberately reject aliases and alternative instances before connecting.
    if server.casefold() != SERVER.casefold():
        raise DestinationRefused(f"V31_SERVER_REFUSED: {server!r}")
    if database.casefold() != DATABASE.casefold():
        raise DestinationRefused(f"V31_DATABASE_REFUSED: {database!r}")


def write_guard_sql() -> str:
    """Prefix each v3.1 write batch, even after a Python connection check."""
    return (
        f"IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'{SERVER}' "
        f"OR DB_NAME() <> N'{DATABASE}' "
        "THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;\n"
    )


def assert_connection(connection, *, check_capacity: bool = True) -> dict:
    row = connection.cursor().execute(
        "SELECT CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')),DB_NAME()"
    ).fetchone()
    validate_destination(str(row[0]), str(row[1]))
    files = connection.cursor().execute(
        "SELECT type_desc,size*8.0/1024,"
        "FILEPROPERTY(name,'SpaceUsed')*8.0/1024 FROM sys.database_files"
    ).fetchall()
    data_allocated = sum(float(r[1]) for r in files if r[0] == "ROWS")
    data_used = sum(float(r[2] or 0) for r in files if r[0] == "ROWS")
    free_gib = shutil.disk_usage("D:/").free / 1024**3
    if check_capacity and (data_used >= 9216 or free_gib < 10):
        raise DestinationRefused(
            f"V31_CAPACITY_REFUSED: used={data_used:.2f} MiB; D free={free_gib:.2f} GiB"
        )
    return {
        "server": str(row[0]), "database": str(row[1]),
        "data_allocated_mib": data_allocated, "data_used_mib": data_used,
        "data_limit_mib": 10240, "stop_used_mib": 9216, "d_free_gib": free_gib,
    }


def connect():
    import pyodbc
    validate_destination(SERVER, DATABASE)
    connection = pyodbc.connect(
        f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};"
        "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
        "APP=ExpressCourierDW_V3_1;",
        timeout=10, autocommit=True,
    )
    try:
        assert_connection(connection)
    except Exception:
        connection.close()
        raise
    return connection
