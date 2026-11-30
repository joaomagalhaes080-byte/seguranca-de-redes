"""Registra resumos e hashes dos testes offline sem copiar prompts privados."""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path

from session_workspace import ROOT, write_json


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    labels = {"isolation": "isolamento", "cline-config": "cline-isolado",
              "transport": "transporte-local", "tool-flow": "fluxo-integrado"}
    for name, label in labels.items():
        record = json.loads((ROOT / f"build/latest-{name}.json").read_text())
        if not record["passed"]:
            raise SystemExit(f"Teste {name} não passou; não registrar como concluído.")
        session = ROOT / "build/sessions/offline" / record["session_id"]
        if name in {"transport", "tool-flow"}:
            record["request_receipts"] = []
            for path in sorted((session / "capture").glob("*.client.json")):
                request = json.loads(path.read_text())
                record["request_receipts"].append({
                    "file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
                    "message_roles": [m["role"] for m in request["messages"]],
                    "advertised_function_count": len(request.get("tools", [])),
                })
        if name == "tool-flow":
            record["mcp_wire_sha256"] = digest(session / "mcp-wire.jsonl")
            decisions = [json.loads(line) for line in (session / "approval-decisions.jsonl").read_text().splitlines()]
            record["tool_approvals"] = decisions
            record["script_sha256"] = {p.name: digest(p) for p in sorted((ROOT / "scripts").glob("*.py"))}
        # Estes são resumos próprios, não registros REA canônicos alterados.
        normalized = json.loads(json.dumps(record).replace(str(ROOT), "<PROJECT>"))
        write_json(ROOT / f"docs/evidencias/{args.date}-{label}.json", normalized)
    print("Resumos offline e recibos SHA256 registrados; nenhuma chamada de modelo executada.")


if __name__ == "__main__":
    main()
