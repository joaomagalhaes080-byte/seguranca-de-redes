"""Verifica configuração efetiva do Cline dentro do isolamento, sem modelo."""

import json
from pathlib import Path
import subprocess
import uuid

from session_workspace import ROOT, cline_command, prepare_session, session_environment, write_json


def main():
    session_id = "cline-config-" + uuid.uuid4().hex[:12]
    session, metadata = prepare_session(session_id, "pilot-001")
    result = subprocess.run(
        cline_command(metadata, ["config", "--json"]), cwd=metadata["workspace"],
        env=session_environment(metadata), text=True, capture_output=True, timeout=60,
    )
    (session / "config.stdout.json").write_text(result.stdout)
    (session / "config.stderr.txt").write_text(result.stderr)
    if result.returncode:
        raise SystemExit("Cline não carregou a sessão: " + result.stderr[-3000:])
    config = json.loads(result.stdout)
    rea = [s for s in config.get("mcp", []) if s.get("id") == "rea" and s.get("enabled")]
    skills = config.get("skills", [])
    matching = [s for s in skills if "reverse-engineer-anything" in json.dumps(s)]
    checks = {"rea_mcp_discovered": len(rea) == 1, "rea_skill_discovered": len(matching) == 1,
              "no_session_rules": not config.get("rules"), "no_session_hooks": not config.get("hooks")}
    record = {"stage": "offline_client_configuration", "session_id": session_id,
              "checks": checks, "passed": all(checks.values()), "model_calls": 0,
              "mcp": rea, "skills": matching,
              "skill_files_sha256": metadata["skill_files_sha256"],
              "limits": "Descoberta de configuração; ainda não prova chamada de ferramenta pelo agente."}
    write_json(session / "check.json", record)
    write_json(ROOT / "build/latest-cline-config.json", record)
    print(json.dumps(checks, ensure_ascii=False))
    if not record["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
