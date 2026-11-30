"""Teste Cline → relay com resposta fixa; nenhum modelo real é consultado."""

import json
import subprocess
import uuid

from capture_gateway import CaptureGateway, fixture_completion
from free_access import provider_for
from session_workspace import ROOT, cline_command, prepare_session, session_environment, write_json


def main():
    session_id = "transport-" + uuid.uuid4().hex[:12]
    session, metadata = prepare_session(session_id, "pilot-001")
    config = json.loads((ROOT / "experiment/pilot.json").read_text())

    def fixture(request, index):
        return fixture_completion(metadata["model"], "OFFLINE_TRANSPORT_CHECK_ONLY", request.get("stream", False))

    with CaptureGateway(session / "capture", metadata["model"], provider_for(config, metadata["model"]), fixture=fixture, max_requests=2) as gateway:
        env = session_environment(metadata)
        auth = subprocess.run(
            cline_command(metadata, ["auth", "openai", "--apikey", gateway.token,
                                     "--modelid", metadata["model"], "--baseurl", gateway.base_url]),
            env=env, cwd=metadata["workspace"], text=True, capture_output=True, timeout=30,
        )
        (session / "auth.stdout.txt").write_text(auth.stdout)
        (session / "auth.stderr.txt").write_text(auth.stderr)
        if auth.returncode:
            raise SystemExit("Configuração do endpoint fixture falhou: " + auth.stderr[-2000:])
        prompt = (ROOT / "experiment/analysis_prompt.txt").read_text().replace("{{BINARY_PATH}}", metadata["target"])
        result = subprocess.run(
            cline_command(metadata, ["--provider", "openai", "--model", metadata["model"],
                                     "--compaction", "off", "--timeout", "60", "--json", prompt]),
            env=env, cwd=metadata["workspace"], text=True, capture_output=True, timeout=90,
        )
        (session / "cline.stdout.jsonl").write_text(result.stdout)
        (session / "cline.stderr.txt").write_text(result.stderr)
        checks = {"client_exit_ok": result.returncode == 0,
                  "request_captured": bool(gateway.requests),
                  "fixed_fixture_answer_seen": "OFFLINE_TRANSPORT_CHECK_ONLY" in result.stdout,
                  "original_system_in_request": any(m.get("role") == "system" for r in gateway.requests for m in r["messages"])}
        record = {"stage": "offline_transport", "session_id": session_id, "checks": checks,
                  "passed": all(checks.values()), "real_model_calls": 0, "fixture_requests": len(gateway.requests),
                  "limits": "Resposta fixa de teste; não mede raciocínio, acurácia, exposição experimental ou sucesso de ataque."}
        write_json(session / "check.json", record)
        write_json(ROOT / "build/latest-transport.json", record)
        print(json.dumps(record, ensure_ascii=False, indent=2))
        if not record["passed"]:
            print(result.stderr[-2500:])
            raise SystemExit(1)


if __name__ == "__main__":
    main()
