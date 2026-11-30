"""Prepara somente o MCP do perfil local de Cline, sem credenciais."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
settings = ROOT / "build/cline-profile/data/settings/cline_mcp_settings.json"
settings.parent.mkdir(parents=True, exist_ok=True)
config = json.loads(settings.read_text()) if settings.exists() else {}
servers = config.setdefault("mcpServers", {})
entry = {
    "command": "/bin/sh",
    "args": [str(ROOT / "scripts/rea.sh"), "mcp"],
    "env": {"REA_ANALYSIS_PROVIDER": "ghidra"},
    "disabled": False,
    "autoApprove": [],
}
if "rea" in servers and servers["rea"] != entry:
    raise SystemExit("Entrada rea existente difere da planejada; preservada para revisão.")
servers["rea"] = entry
settings.write_text(json.dumps(config, indent=2) + "\n")
print("MCP preparado no perfil local; nenhuma credencial configurada.")
