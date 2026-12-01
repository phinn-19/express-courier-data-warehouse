"""Integration acceptance for T07 only: no source loading or business models."""
from __future__ import annotations

import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pyodbc
import yaml

from environment import (
    ROOT, SERVER, DATABASE, DRIVER, SCHEMAS, DestinationRefused,
    assert_connection, connect, validate_destination, write_guard_sql,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    baseline = json.loads((args.baseline / "backup_manifest.json").read_text(encoding="utf-8"))
    if baseline["status"] != "PASS":
        raise RuntimeError("Verified repository baseline required")
    stamp = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y%m%d_%H%M%S_%f")
    out = ROOT / "logs/t07" / ("acceptance_" + stamp)
    out.mkdir(parents=True, exist_ok=False)
    report = {"status": "RUNNING", "evidence_dir": str(out), "checks": []}

    def check(name, condition, detail=None):
        if not condition:
            report["status"] = "FAIL"
        report["checks"].append({"name": name, "status": "PASS" if condition else "FAIL",
                                 "detail": detail})
        (out / "acceptance.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
        if not condition:
            raise RuntimeError(name)

    def run(name, command, *, mode="v3_1", expected=0, marker=None):
        folder = out / name
        folder.mkdir(exist_ok=False)
        env = {
            **os.environ, "EXPRESS_DW_MODE": mode,
            "DBT_SEND_ANONYMOUS_USAGE_STATS": "false", "DBT_PARTIAL_PARSE": "false",
            "PYTHONDONTWRITEBYTECODE": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "DBT_LOG_PATH": str(folder / "logs"),
            "DBT_TARGET_PATH": str(folder / "artifacts"),
        }
        result = subprocess.run([str(v) for v in command], cwd=ROOT, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = result.stdout.decode("utf-8", errors="replace")
        (folder / "output.log").write_text(output, encoding="utf-8")
        (folder / "command.json").write_text(
            json.dumps([str(v) for v in command], indent=2), encoding="utf-8"
        )
        check(name, result.returncode == expected and (marker is None or marker in output),
              {"exit_code": result.returncode, "expected": expected, "marker": marker})
        return folder

    validate_destination(SERVER, DATABASE)
    for server, database in [
        (SERVER, "ExpressCourierDW"), (SERVER, "ExpressCourierDW_Demo"),
        (r".\SQLEXPRESS", DATABASE), ("T07_WRONG_SERVER", DATABASE),
    ]:
        refused = False
        try:
            validate_destination(server, database)
        except DestinationRefused:
            refused = True
        check("python_destination_refuses_" + server + "_" + database, refused)

    protected = []
    for relative, meta in baseline["files"].items():
        if (
            relative in ("README.md", "dbt/profiles.yml", "config/dbt_demo/profiles.yml",
                         "requirements.txt", "requirements-dbt.txt")
            or relative.startswith(("dbt/models/", "dbt/macros/", "dbt/tests/",
                                    "dbt/seeds/", "scripts/", "sql/"))
        ):
            path = ROOT / relative
            check("legacy_file_unchanged:" + relative,
                  path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"])
            protected.append(relative)
    report["legacy_protected_files"] = protected

    dbt_python = ROOT / ".venv-dbt/Scripts/python.exe"
    check("correct_dbt_interpreter",
          Path(sys.executable).resolve() == dbt_python.resolve(), sys.executable)
    for env_name in (".venv", ".venv-dbt"):
        run("pip_check_" + env_name.strip("."), [
            ROOT / env_name / "Scripts/python.exe", "-B", "-m", "pip", "check"
        ], marker="No broken requirements found")
    run("loader_validator_dependencies", [
        ROOT / ".venv/Scripts/python.exe", "-B", "-c",
        "import pandas,pyodbc;print(pandas.__version__,pyodbc.version)"
    ], marker="3.1.1")
    for action in ("debug", "parse", "guard"):
        run("v31_" + action, [dbt_python, "-B", ROOT / "scripts/v31/run_dbt.py", action])
    run("wrapper_rejects_build", [
        dbt_python, "-B", ROOT / "scripts/v31/run_dbt.py", "build"
    ], expected=2, marker="invalid choice")
    run("existing_database_refused", [
        dbt_python, "-B", ROOT / "scripts/v31/create_database.py",
        "--backup-evidence", args.baseline / "sql_backup_restore.json", "--execute",
    ], expected=2, marker="V31_DATABASE_ALREADY_EXISTS")

    executable = ROOT / ".venv-dbt/Scripts/dbt.exe"
    legacy = run("legacy_demo_parse", [
        executable, "--no-use-colors", "--no-send-anonymous-usage-stats", "parse",
        "--project-dir", ROOT / "dbt", "--profiles-dir", ROOT / "config/dbt_demo",
        "--target", "demo",
    ], mode="legacy")
    legacy_manifest = json.loads((legacy / "artifacts/manifest.json").read_text(encoding="utf-8"))
    restored_manifest = json.loads(
        (Path(baseline["restore_dir"]) / "dbt/target/manifest.json").read_text(encoding="utf-8")
    )
    model_ids = lambda manifest: {
        key for key, node in manifest["nodes"].items() if node["resource_type"] == "model"
    }
    check("legacy_model_set_unchanged",
          model_ids(legacy_manifest) == model_ids(restored_manifest),
          {"models": len(model_ids(legacy_manifest))})
    check("v31_macros_absent_from_legacy", not any(
        macro["package_name"] == "express_courier_dw" and macro["name"].startswith("v31_")
        for macro in legacy_manifest["macros"].values()
    ))
    for name, database, server, marker in [
        ("core", "ExpressCourierDW", SERVER, "V31_DATABASE_REFUSED"),
        ("demo", "ExpressCourierDW_Demo", SERVER, "V31_DATABASE_REFUSED"),
        ("server_alias", DATABASE, r".\SQLEXPRESS", "V31_SERVER_REFUSED"),
    ]:
        folder = out / ("bad_profile_" + name)
        folder.mkdir(exist_ok=False)
        profile = yaml.safe_load(
            (ROOT / "config/v3_1/profiles.yml").read_text(encoding="utf-8-sig")
        )
        profile["express_courier_dw"]["outputs"]["v3_1"].update(
            {"server": server, "database": database}
        )
        (folder / "profiles.yml").write_text(
            yaml.safe_dump(profile, sort_keys=False), encoding="utf-8"
        )
        run("dbt_refuses_" + name, [
            executable, "--no-use-colors", "--no-send-anonymous-usage-stats",
            "run-operation", "v31_check_connection", "--project-dir", ROOT / "dbt",
            "--profiles-dir", folder, "--target", "v3_1",
        ], expected=2, marker=marker)

    for actual_db, prefix, expected_write in [
        (DATABASE, write_guard_sql(), True),
        ("ExpressCourierDW", write_guard_sql(), False),
        ("ExpressCourierDW_Demo", write_guard_sql(), False),
        (DATABASE, write_guard_sql().replace(SERVER, "T07_WRONG_SERVER"), False),
    ]:
        connection = pyodbc.connect(
            f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={actual_db};"
            "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
            "APP=ExpressCourierDW_T07_GuardTest;",
            timeout=10, autocommit=True,
        )
        probe = "__T07_guard_" + stamp
        before = connection.cursor().execute(
            "SELECT OBJECT_ID(?,N'U')", "audit." + probe
        ).fetchval()
        check("probe_does_not_preexist_" + actual_db, before is None)
        wrote = False
        try:
            connection.cursor().execute(
                prefix + f"BEGIN TRANSACTION; CREATE TABLE [audit].[{probe}] "
                "(probe_id INT NOT NULL); ROLLBACK TRANSACTION;"
            )
            wrote = True
        except pyodbc.Error as exc:
            if "51031" not in str(exc):
                raise
        finally:
            connection.cursor().execute("IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;")
        after = connection.cursor().execute(
            "SELECT OBJECT_ID(?,N'U')", "audit." + probe
        ).fetchval()
        check("live_write_guard_" + actual_db + "_" + str(expected_write),
              wrote == expected_write and after is None,
              {"write_allowed": wrote, "probe_absent_after": after is None})
        connection.close()

    with connect() as connection:
        report["database"] = assert_connection(connection)
        actual_schemas = {r[0] for r in connection.cursor().execute("SELECT name FROM sys.schemas")}
        check("all_10_schemas", set(SCHEMAS) <= actual_schemas)
        tables = connection.cursor().execute(
            "SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped=0"
        ).fetchval()
        views = connection.cursor().execute(
            "SELECT COUNT(*) FROM sys.views WHERE is_ms_shipped=0"
        ).fetchval()
        check("no_T08_T11_objects", tables == 0 and views == 0,
              {"user_tables": tables, "user_views": views})
    report["status"] = "PASS"
    (out / "acceptance.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": report["status"], "checks": len(report["checks"]),
                      "evidence_dir": str(out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
