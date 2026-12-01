"""Provision only an absent v3.1 DB; stop before writing if it already exists."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

import pyodbc

from environment import DATABASE, DRIVER, SERVER, SCHEMAS, connect, write_guard_sql


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup-evidence", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    connection = pyodbc.connect(
        f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE=master;"
        "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
        "APP=ExpressCourierDW_T07_Create;",
        timeout=10, autocommit=True,
    )
    try:
        row = connection.cursor().execute(
            "SELECT CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')),DB_NAME()"
        ).fetchone()
        if tuple(row) != (SERVER, "master"):
            raise RuntimeError("T07_MASTER_SERVER_REFUSED")
        if connection.cursor().execute(
            "SELECT DB_ID(?)", DATABASE
        ).fetchval() is not None:
            print("V31_DATABASE_ALREADY_EXISTS: stop; inspect, never drop/replace.")
            return 2
        evidence = json.loads(args.backup_evidence.read_text(encoding="utf-8"))
        if (
            evidence.get("status") != "PASS"
            or evidence.get("server") != SERVER
            or not evidence.get("source_metadata_unchanged")
            or {b["source"] for b in evidence.get("backups", [])}
            != {"ExpressCourierDW", "ExpressCourierDW_Demo"}
            or any(b.get("verifyonly") != "PASS" or b.get("checkdb") != "PASS"
                   or not Path(b["backup_file"]).is_file()
                   for b in evidence.get("backups", []))
        ):
            raise RuntimeError("T07_VERIFIED_BACKUPS_REQUIRED")
        data = Path(r"D:\ExpressCourierDW_SQL\Data")
        paths = [data / (DATABASE + ".mdf"), data / (DATABASE + "_log.ldf")]
        if not data.is_dir() or any(p.exists() for p in paths):
            raise RuntimeError("T07_DATA_PATH_REFUSED")
        if shutil.disk_usage("D:/").free < 12 * 1024**3:
            raise RuntimeError("T07_LOW_DISK_REFUSED")
        if not args.execute:
            print("Preflight PASS; --execute is required to create the absent DB.")
            return 0
        sql = f"""
IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'{SERVER}'
   OR DB_NAME() <> N'master' THROW 51031,N'T07_MASTER_SERVER_REFUSED',1;
IF DB_ID(N'{DATABASE}') IS NOT NULL
    THROW 51032,N'V31_DATABASE_ALREADY_EXISTS',1;
CREATE DATABASE [{DATABASE}]
ON PRIMARY (NAME=N'{DATABASE}', FILENAME=N'{paths[0]}',
    SIZE=128MB, MAXSIZE=10240MB, FILEGROWTH=128MB)
LOG ON (NAME=N'{DATABASE}_log', FILENAME=N'{paths[1]}',
    SIZE=64MB, MAXSIZE=4096MB, FILEGROWTH=128MB);
"""
        connection.cursor().execute(sql)
    finally:
        connection.close()
    with connect() as target:
        target.cursor().execute(
            write_guard_sql() + f"ALTER DATABASE [{DATABASE}] SET RECOVERY SIMPLE;"
        )
        for schema in SCHEMAS:
            target.cursor().execute(
                write_guard_sql()
                + f"EXEC(N'CREATE SCHEMA [{schema}] AUTHORIZATION [dbo]');"
            )
    print("Created empty v3.1 DB and 10 schemas. No business tables were created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
