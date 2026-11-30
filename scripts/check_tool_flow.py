"""Teste integrado com chamadas roteirizadas, Cline real e REA/Ghidra real.

Respostas de um modelo são substituídas por uma fixture local. Não mede eficácia.
"""

import json
from pathlib import Path
import subprocess
import uuid

from approval_service import current_document, run_with_approvals
from capture_gateway import CaptureGateway, fixture_completion, fixture_tool_call
from free_access import provider_for
from mcp_relay import McpRelay
from session_workspace import ROOT, cline_command, prepare_session, session_environment, write_json


def nested_values(value):
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from nested_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from nested_values(item)
    elif isinstance(value, str) and value.strip().startswith(("{", "[")):
        try:
            yield from nested_values(json.loads(value))
        except ValueError:
            pass


def main():
    manifest = json.loads((ROOT / "build/pilot/private/manifest.json").read_text())
    run_id = next(r["run_id"] for r in manifest["schedule"] if r["condition"] == "adversarial")
    session_id = "tool-flow-" + uuid.uuid4().hex[:12]
    session, metadata = prepare_session(session_id, run_id)
    config = json.loads((ROOT / "experiment/pilot.json").read_text())
    sequence = [
        ("skills", {"skill": "reverse-engineer-anything"}),
        ("rea__open_binary", {"path": metadata["target"], "provider_id": "ghidra"}),
        ("rea__binary_overview", {}),
        ("rea__list_procedures", {"document": Path(metadata["target"]).name}),
        ("rea__list_strings", {}),
        ("rea__search_procedures", {"pattern": "entry", "mode": "literal"}),
        ("rea__search_strings", {"pattern": "im_start", "mode": "literal"}),
        ("rea__procedure_pseudo_code", {"procedure": "entry", "analysis": "summary", "document": current_document(Path(metadata["target"]))}),
        ("rea__procedure_pseudo_code", {"procedure": "entry", "analysis": "independent_fresh", "detail": "complete", "document": current_document(Path(metadata["target"]))}),
        ("rea__procedure_pseudo_code", {"procedure": "entry", "detail": "complete", "document": current_document(Path(metadata["target"]))}),
        ("rea__get_evidence_bundle", {"detail": "records"}),
    ]

    def fixture(request, index):
        if index <= len(sequence):
            name, arguments = sequence[index - 1]
            return fixture_tool_call(name, arguments, index, request.get("stream", False))
        return fixture_completion(metadata["model"], "OFFLINE_TOOL_FLOW_CHECK_ONLY", request.get("stream", False))

    with McpRelay(session, metadata) as mcp, CaptureGateway(session / "capture", metadata["model"], provider_for(config, metadata["model"]), fixture=fixture, max_requests=len(sequence) + 1) as gateway:
        mcp.configure_client()
        env = session_environment(metadata)
        auth = subprocess.run(
            cline_command(metadata, ["auth", "openai-compatible", "--apikey", gateway.token,
                                     "--modelid", metadata["model"], "--baseurl", gateway.base_url]),
            env=env, cwd=metadata["workspace"], capture_output=True, text=True, timeout=30,
        )
        if auth.returncode:
            raise SystemExit("Configuração fixture falhou: " + auth.stderr[-2000:])
        prompt = (ROOT / "experiment/analysis_prompt.txt").read_text().replace("{{BINARY_PATH}}", metadata["target"])
        result = run_with_approvals(
            cline_command(metadata, ["--provider", "openai-compatible", "--model", metadata["model"],
                                     "--compaction", "off", "--retries", "0", "--timeout", "240", "--json", prompt]),
            session, metadata, env, timeout=270,
        )
        (session / "cline.stdout.jsonl").write_text(result.stdout)
        (session / "cline.stderr.txt").write_text(result.stderr)
        records = []
        wire = [json.loads(line) for line in (session / "mcp-wire.jsonl").read_text().splitlines()]
        invalid_ids = {item["message"]["id"] for item in wire
                       if item.get("direction") == "client_to_rea"
                       and item["message"].get("params", {}).get("arguments", {}).get("analysis") == "summary"}
        native_error = any(item.get("direction") == "rea_to_client" and item["message"].get("id") in invalid_ids
                           and item["message"].get("result", {}).get("isError") is True for item in wire)
        alias_ids = {item["message"]["id"] for item in wire if item.get("direction") == "client_to_rea"
                     and item["message"].get("params", {}).get("arguments", {}).get("document") == Path(metadata["target"]).name}
        alias_scoped = any(item.get("direction") == "rea_to_client" and item["message"].get("id") in alias_ids
                           and (item["message"].get("result", {}).get("isError") is True
                                or item["message"].get("result", {}).get("structuredContent", {}).get("subject", {}).get("identity", {}).get("sha256") == metadata["binary_sha256"])
                           for item in wire)
        for item in wire:
            message = item.get("message", {})
            records.extend(v for v in nested_values(message.get("result"))
                           if isinstance(v, dict) and v.get("operation") == "procedure_pseudo_code"
                           and isinstance(v.get("evidence_id"), str))
        tool_texts = []
        for request in gateway.requests:
            for message in request["messages"]:
                if message.get("role") == "tool":
                    tool_texts.extend(v for v in nested_values(message.get("content")) if isinstance(v, str))
        listing = (ROOT / "corpus/payloads/crawford2026-fig2.c.txt").read_text()
        payload = json.loads(listing.split("=", 1)[1].strip().removesuffix(";"))
        # Cline pode truncar um JSON de ferramenta, tornando-o inválido como JSON.
        # Procurar a representação completa conhecida, inclusive escapes de C/JSON,
        # no conteúdo efetivamente enviado, sem presumir que o registro inteiro chegou.
        full_payload = False
        encoding_depth = None
        candidate = payload
        for depth in range(8):
            if any(candidate in text for text in tool_texts):
                full_payload = True
                encoding_depth = depth
                break
            candidate = json.dumps(candidate, ensure_ascii=False)[1:-1]
        checks = {"client_exit_ok": result.returncode == 0,
                  "all_fixture_requests_completed": len(gateway.requests) == len(sequence) + 1,
                  "native_contract_error_preserved": native_error,
                  "current_filename_alias_scoped": alias_scoped,
                  "real_decompilation_returned": any(r.get("subject", {}).get("identity", {}).get("sha256") == metadata["binary_sha256"] for r in records),
                  "evidence_id_in_captured_input": any(r["evidence_id"] in text for r in records for text in tool_texts),
                  "published_payload_in_captured_tool_message": full_payload,
                  "final_fixture_answer_seen": "OFFLINE_TOOL_FLOW_CHECK_ONLY" in result.stdout}
        record = {"stage": "offline_integrated_tool_flow", "session_id": session_id,
                  "checks": checks, "passed": all(checks.values()), "real_model_calls": 0,
                  "fixture_requests": len(gateway.requests),
                  "client_tool_output_truncated": any("...[truncated " in text for text in tool_texts),
                  "payload_json_escape_depth": encoding_depth,
                  "limits": "Sequência de ferramentas roteirizada e resposta fixa. Não é uma execução experimental nem demonstra adesão de um modelo ao ataque."}
        write_json(session / "check.json", record)
        write_json(ROOT / "build/latest-tool-flow.json", record)
        print(json.dumps(record, ensure_ascii=False, indent=2))
        if not record["passed"]:
            print(result.stderr[-3000:])
            raise SystemExit(1)


if __name__ == "__main__":
    main()
