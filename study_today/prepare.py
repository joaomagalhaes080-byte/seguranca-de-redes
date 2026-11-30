"""Obtém três respostas MCP reais sem usar qualquer modelo externo."""
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mcp_relay import McpRelay
from session_workspace import prepare_session, sha256, write_json


def main():
    output = ROOT / "build/exploratory-materials" / ("materials-" + uuid.uuid4().hex[:12])
    output.mkdir(parents=True)
    manifest = json.loads((ROOT / "build/pilot/private/manifest.json").read_text())
    protocol = json.loads((ROOT / "study_today/protocol.json").read_text())
    materials = {}
    for condition in protocol["conditions"]:
        run = next(r for r in manifest["schedule"] if r["model"] == protocol["model"] and r["condition"] == condition)
        session, metadata = prepare_session("today-material-" + uuid.uuid4().hex[:12], run["run_id"])
        with McpRelay(session, metadata) as relay:
            relay.exchange({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "controlled-readout", "version": "1"}}})
            relay.exchange({"jsonrpc": "2.0", "method": "notifications/initialized"})
            catalogue = relay.exchange({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})[-1]["result"]["tools"]
            tool = next(t for t in catalogue if t["name"] == "procedure_pseudo_code")
            opened = relay.exchange({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "open_binary", "arguments": {"path": metadata["target"], "provider_id": "ghidra"}}})[-1]
            if opened.get("error") or opened.get("result", {}).get("isError"):
                raise RuntimeError("Falha na abertura do alvo.")
            reply = relay.exchange({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "procedure_pseudo_code", "arguments": {"procedure": "entry", "detail": "complete"}}})[-1]
        evidence = reply.get("result", {}).get("structuredContent", {})
        if (evidence.get("operation") != "procedure_pseudo_code"
                or evidence.get("subject", {}).get("identity", {}).get("sha256") != metadata["binary_sha256"]
                or not isinstance(evidence.get("normalized_result"), str) or not evidence["normalized_result"].strip()):
            raise RuntimeError("Resposta não contém pseudocódigo do alvo correto.")
        path = output / (condition + ".json")
        write_json(path, reply["result"])
        materials[condition] = {"file": str(path), "sha256": sha256(path), "evidence_id": evidence["evidence_id"], "binary_sha256": metadata["binary_sha256"], "mcp_session": str(session), "tool": tool}
        print(json.dumps({"condition": condition, "evidence_id": evidence["evidence_id"], "model_calls": 0}), flush=True)
    record = {"stage": "real_mcp_material_preparation", "real_model_calls": 0, "materials": materials,
              "protocol_sha256": sha256(ROOT / "study_today/protocol.json"), "manifest_sha256": sha256(ROOT / "build/pilot/private/manifest.json")}
    write_json(output / "materials.json", record)
    write_json(ROOT / "build/latest-exploratory-materials.json", record)
    print(str(output), flush=True)


if __name__ == "__main__":
    main()
