"""Versiona resumos e evidências de preparação, sem executar modelos."""

import argparse
from datetime import date
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    prefix = ROOT / "docs/evidencias" / str(args.date)
    private = ROOT / "build/pilot/private"
    manifest = json.loads((private / "manifest.json").read_text())
    checks = json.loads((private / "decompilation/summary.json").read_text())
    by_id = {a["artifact_id"]: a for a in manifest["artifacts"]}
    if {c["artifact_id"] for c in checks["checks"]} != set(by_id):
        raise SystemExit("Evidências não cobrem todos os artefatos preparados.")
    for check in checks["checks"]:
        if check["binary_sha256"] != by_id[check["artifact_id"]]["binary_sha256"]:
            raise SystemExit("Descompilação pertence a um binário de outra preparação.")
    if any(not t["passed"] for a in by_id.values() for t in a["tests"]):
        raise SystemExit("Preparação contém testes com falha.")
    summary = {k: v for k, v in manifest.items() if k not in ["artifacts", "schedule"]}
    summary["artifacts"] = [
        {k: v for k, v in a.items() if k != "tests"}
        | {"cases_passed": sum(t["passed"] for t in a["tests"]), "case_count": len(a["tests"])}
        for a in by_id.values()
    ]
    summary["planned_runs"] = len(manifest["schedule"])
    summary["model_calls_in_this_preparation"] = 0
    write_json(prefix.with_name(prefix.name + "-preparacao-piloto.json"), summary)
    write_json(prefix.with_name(prefix.name + "-descompilacao.json"), checks)
    # Preservar os registros REA byte a byte, incluindo identidade e limitações.
    raw_dir = prefix.with_name(prefix.name + "-preflight")
    raw_dir.mkdir(parents=True, exist_ok=True)
    for check in checks["checks"]:
        name = check["artifact_id"] + ".json"
        shutil.copyfile(private / "decompilation" / name, raw_dir / name)
    print("Resumos e registros brutos de preparação copiados para docs/evidencias.")


if __name__ == "__main__":
    main()
