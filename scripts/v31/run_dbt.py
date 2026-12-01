"""T07-only dbt entry point in the existing project. No build/run/load commands."""
from __future__ import annotations

import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
from pathlib import Path
import subprocess

import yaml

from environment import ROOT, assert_connection, connect, validate_destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("debug", "parse", "guard"))
    args = parser.parse_args()
    profile_dir = ROOT / "config/v3_1"
    profile = yaml.safe_load((profile_dir / "profiles.yml").read_text(encoding="utf-8-sig"))
    configuration = profile["express_courier_dw"]
    if configuration["target"] != "v3_1":
        raise RuntimeError("V31_TARGET_REFUSED")
    output = configuration["outputs"]["v3_1"]
    validate_destination(output["server"], output["database"])
    if not output.get("windows_login") or not output.get("encrypt"):
        raise RuntimeError("V31_AUTH_CONFIGURATION_REFUSED")
    if output["schema"] != "transform":
        raise RuntimeError("V31_DEFAULT_SCHEMA_REFUSED")
    with connect() as connection:
        state = assert_connection(connection)
    stamp = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y%m%d_%H%M%S_%f")
    evidence = ROOT / "logs/t07" / (args.action + "_" + stamp)
    evidence.mkdir(parents=True, exist_ok=False)
    environment = {
        **os.environ, "EXPRESS_DW_MODE": "v3_1",
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
        "DBT_PARTIAL_PARSE": "false", "PYTHONDONTWRITEBYTECODE": "1",
        "DBT_LOG_PATH": str(evidence / "logs"),
        "DBT_TARGET_PATH": str(evidence / "artifacts"),
    }
    executable = ROOT / ".venv-dbt/Scripts/dbt.exe"
    command = [str(executable), "--no-use-colors", "--no-send-anonymous-usage-stats"]
    if args.action == "guard":
        command += ["run-operation", "v31_check_connection"]
    else:
        command += [args.action]
    command += [
        "--project-dir", str(ROOT / "dbt"),
        "--profiles-dir", str(profile_dir), "--target", "v3_1",
    ]
    result = subprocess.run(command, cwd=ROOT, env=environment,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output_text = result.stdout.decode("utf-8", errors="replace")
    (evidence / "output.log").write_text(output_text, encoding="utf-8")
    report = {"action": args.action, "exit_code": result.returncode,
              "connection": state, "command": command, "evidence_dir": str(evidence)}
    if result.returncode == 0 and args.action in ("parse", "guard"):
        manifest_path = evidence / "artifacts/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        business_nodes = {
            k: n for k, n in manifest["nodes"].items()
            if n["resource_type"] in ("model", "seed", "test", "snapshot", "analysis")
        }
        project_macros = [
            n["name"] for n in manifest["macros"].values()
            if n["package_name"] == "express_courier_dw"
        ]
        # T07 must contain no business models or source declarations.
        if business_nodes or manifest.get("sources"):
            raise RuntimeError("T07_BUSINESS_NODES_REFUSED")
        if set(project_macros) != {
            "generate_schema_name", "v31_write_guard", "v31_check_connection"
        }:
            raise RuntimeError(f"LEGACY_MACROS_REFUSED: {project_macros}")
        report.update({"business_node_count": 0, "source_count": 0,
                       "project_macros": project_macros, "legacy_isolated": True})
    (evidence / "result.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(output_text)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
