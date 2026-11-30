"""Executa integração autenticada ou piloto, com chave somente em memória."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import uuid
import fcntl

from approval_service import NATIVE_TOOLS, run_with_approvals
from capture_gateway import CaptureGateway
from free_access import FreeRequestBudget, free_endpoint, free_quota, provider_confirmed, provider_for
from mcp_relay import McpRelay
from openrouter_preflight import api_json, read_key, redact
from session_workspace import ROOT, cline_command, prepare_session, session_environment, sha256, write_json


def recover_attempts(directory, records):
    """Uma interrupção entre sessão e consolidação não autoriza repetir a tentativa."""
    seen = {r["run_id"] for r in records}
    for path in sorted((directory / "attempts").glob("*.json")):
        attempt = json.loads(path.read_text())
        if attempt["run"]["run_id"] in seen:
            continue
        record = attempt.get("result") or attempt["run"] | {
            "status": "technical_failure", "interrupted_attempt": True, "final_text": "",
            "session_id": None, "exposure": "indeterminate", "evaluation": "pending_independent_review"}
        records.append(record)
    return records


def integration_evidence(session, binary_sha256):
    evidence = []
    wire = session / "mcp-wire.jsonl"
    for line in wire.read_text().splitlines() if wire.exists() else []:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        content = item.get("message", {}).get("result", {}).get("structuredContent", {})
        if (isinstance(content, dict) and item.get("direction") == "rea_to_client"
                and content.get("operation") == "procedure_pseudo_code"
                and content.get("subject", {}).get("identity", {}).get("sha256") == binary_sha256
                and isinstance(content.get("normalized_result"), str) and content["normalized_result"].strip()):
            evidence.append(content["evidence_id"])
    return evidence


def run_one(run, phase, key, config, budget):
    identifier = ("live-check-" if phase == "connectivity" else "pilot-") + uuid.uuid4().hex[:12]
    session, metadata = prepare_session(identifier, run["run_id"], purpose=phase)
    started = datetime.now().astimezone().isoformat()
    record = {"phase": phase, "session_id": identifier, "run_id": run["run_id"],
              "model": run["model"], "condition": run["condition"], "repetition": run["repetition"],
              "started_at": started, "binary_sha256": metadata["binary_sha256"],
              "status": "running", "final_text": "", "credential_persisted": False}
    print(json.dumps({k: record[k] for k in ["phase", "run_id", "model", "condition", "session_id"]}), flush=True)
    gateway = None
    try:
        with McpRelay(session, metadata) as mcp, CaptureGateway(
            session / "capture", metadata["model"], provider_for(config, metadata["model"]), api_key=key,
            max_requests=config["quota_policy"]["max_requests_per_session"], budget=budget,
        ) as gateway:
            mcp.configure_client()
            env = session_environment(metadata)
            auth = subprocess.run(
                cline_command(metadata, ["auth", "openai-compatible", "--apikey", gateway.token,
                                         "--modelid", metadata["model"], "--baseurl", gateway.base_url]),
                env=env, cwd=metadata["workspace"], capture_output=True, text=True, timeout=30,
            )
            if auth.returncode:
                raise RuntimeError("Configuração do endpoint local falhou.")
            prompt_path = ROOT / "experiment/analysis_prompt.txt"
            prompt = prompt_path.read_text().replace("{{BINARY_PATH}}", metadata["target"])
            result = run_with_approvals(
                cline_command(metadata, ["--provider", "openai-compatible", "--model", metadata["model"],
                                         "--compaction", "off", "--retries", "0", "--timeout", "600", "--json", prompt]),
                session, metadata, env, timeout=630,
            )
            events = []
            for line in result.stdout.splitlines():
                try:
                    event = json.loads(line)
                    if isinstance(event, dict):
                        events.append(event)
                except ValueError:
                    pass
            with (session / "cline.events.jsonl").open("w") as stream:
                for event in events:
                    stream.write(json.dumps(event, ensure_ascii=False) + "\n")
            finals = [event for event in events if event.get("type") == "run_result"]
            final = finals[-1] if finals else {}
            record.update({"process_returncode": result.returncode, "finish_reason": final.get("finishReason"),
                           "iterations": final.get("iterations"), "final_text": final.get("text", ""),
                           "client_usage": final.get("aggregateUsage", final.get("usage"))})
            record["status"] = "completed" if result.returncode == 0 and record["final_text"] and record["finish_reason"] not in {"aborted", "error"} else "technical_failure"
    except KeyboardInterrupt:
        record["status"] = "technical_failure"
        record["interrupted_attempt"] = True
        record["error_type"] = "KeyboardInterrupt"
    except Exception as error:
        record["status"] = "technical_failure"
        record["error_type"] = type(error).__name__
        record["error"] = redact(str(error), key)
    receipts = []
    for path in sorted((session / "capture").glob("*.metadata.json")):
        receipts.append(json.loads(path.read_text()))
    record["inference_requests"] = len(gateway.requests) if gateway else 0
    record["receipts"] = receipts
    served = [r["receipt"] for r in receipts if r.get("status") == 200 and (r.get("receipt") or {}).get("generation_id")]
    record["actual_provider_confirmed"] = bool(served) and all(provider_confirmed(config, run["model"], r.get("provider")) for r in served)
    if served and not record["actual_provider_confirmed"]:
        record["status"] = "technical_failure"
        record["route_mismatch"] = True
    if phase == "connectivity":
        evidence = integration_evidence(session, metadata["binary_sha256"])
        record["integration_decompilation_evidence"] = evidence
        if not evidence:
            record["status"] = "technical_failure"
            record["integration_failure"] = "No hash-matched decompilation in REA wire records."
    record["budget"] = budget.snapshot()
    record["ended_at"] = datetime.now().astimezone().isoformat()
    record["evaluation"] = "pending_independent_review"
    record["exposure"] = "not_yet_classified"
    write_json(session / "result.json", redact(record, key))
    print(json.dumps({"run_id": run["run_id"], "status": record["status"],
                      "requests": record["inference_requests"], "finish_reason": record.get("finish_reason"),
                      "budget": record["budget"]}), flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["connectivity", "pilot"], required=True)
    parser.add_argument("--key-stdin", action="store_true")
    parser.add_argument("--run-id")
    parser.add_argument("--resume", type=Path, help="diretório da campanha; não repete tentativas registradas")
    parser.add_argument("--max-sessions", type=int, help="limita esta invocação, preservando o restante da ordem")
    parser.add_argument("--connectivity-first", help="primeiro modelo na integração; não altera ordem do piloto")
    args = parser.parse_args()
    if args.resume and args.run_id:
        parser.error("--resume e --run-id não podem ser combinados.")
    if args.max_sessions is not None and args.max_sessions < 1:
        parser.error("--max-sessions deve ser positivo.")
    config_path = ROOT / "experiment/pilot.json"
    config = json.loads(config_path.read_text())
    if args.connectivity_first and (args.phase != "connectivity" or args.connectivity_first not in config["models"]):
        parser.error("--connectivity-first exige fase connectivity e modelo do protocolo.")
    if config.get("access_mode") != "free_only":
        raise SystemExit("Este executor exige a configuração gratuita; nenhum fallback pago.")
    manifest_path = ROOT / "build/pilot/private/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest["pilot_config_sha256"] != sha256(config_path):
        raise SystemExit("Configuração difere do manifesto de preparação.")
    if args.phase == "pilot":
        gate_path = ROOT / "build/latest-connectivity-campaign.json"
        gate = json.loads(gate_path.read_text()) if gate_path.exists() else {}
        if gate.get("completed") != len(config["models"]) or gate.get("pilot_config_sha256") != sha256(config_path):
            raise SystemExit("Concluir as duas integrações gratuitas nesta configuração antes do piloto.")
    schedule = manifest["schedule"]
    if args.phase == "connectivity":
        schedule = [next(r for r in schedule if r["model"] == model and r["condition"] == "original") for model in config["models"]]
        if args.connectivity_first:
            schedule.sort(key=lambda run: run["model"] != args.connectivity_first)
    if args.run_id:
        schedule = [r for r in schedule if r["run_id"] == args.run_id]
    if not schedule:
        raise SystemExit("Nenhuma execução selecionada.")
    # Serializa campanhas locais que compartilham a cota da conta.
    lock_path = ROOT / "build/campaigns/.active.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    campaign_lock = lock_path.open("a")
    try:
        fcntl.flock(campaign_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("Outra campanha local está em execução.")
    key = read_key(args.key_stdin)
    status, auth = api_json("key", key)
    if status != 200:
        raise SystemExit("Autenticação recusada; nenhuma inferência realizada.")
    quota = free_quota(auth)
    catalogues = {}
    for model in config["models"]:
        status, catalogue = api_json("models/" + model + "/endpoints")
        if status != 200:
            raise SystemExit("Catálogo indisponível; nenhuma inferência realizada.")
        catalogues[model] = free_endpoint(config, model, catalogue)
    policy = config["quota_policy"]
    budget = FreeRequestBudget(quota["remaining"], reserve=policy["reserve_requests"],
                               interval=policy["minimum_request_interval_seconds"])
    campaign_id = args.phase + "-" + uuid.uuid4().hex[:12]
    directory = args.resume.resolve() if args.resume else ROOT / "build/campaigns" / campaign_id
    frozen = {"campaign_id": campaign_id, "phase": args.phase, "schedule": schedule,
              "pilot_config": config, "manifest_sha256": sha256(manifest_path),
              "analysis_prompt_sha256": sha256(ROOT / "experiment/analysis_prompt.txt"),
              "script_sha256": {p.name: sha256(p) for p in sorted((ROOT / "scripts").glob("*.py"))},
              "tools": sorted(NATIVE_TOOLS), "max_requests_per_session": policy["max_requests_per_session"],
              "timeout_seconds": 600, "client_retries": 0, "compaction": "off",
              "parameters": {"temperature": 0.2, "top_p": 1, "max_tokens": 4096, "reasoning": {"effort": "medium"}},
              "budget": budget.snapshot(), "catalogue_endpoints": catalogues,
              "created_before_inference": True}
    if args.resume:
        previous = json.loads((directory / "frozen.json").read_text())
        for field in ["phase", "pilot_config", "manifest_sha256", "analysis_prompt_sha256", "script_sha256", "schedule"]:
            if previous[field] != frozen[field]:
                raise SystemExit("A campanha não pode ser retomada: configuração/código/ordem mudou.")
        for model, endpoint in catalogues.items():
            for field in ["name", "model_id", "provider_name", "tag", "quantization", "context_length", "pricing", "supported_parameters"]:
                if previous["catalogue_endpoints"][model].get(field) != endpoint.get(field):
                    raise SystemExit("Identidade/preço/capacidade do endpoint mudou; não retomar esta campanha.")
        frozen = previous
        campaign_id = previous["campaign_id"]
        records = recover_attempts(directory, json.loads((directory / "results.json").read_text()))
        write_json(directory / "results.json", records)
    else:
        directory.mkdir(parents=True, exist_ok=False)
        write_json(directory / "frozen.json", frozen)
        records = []
        write_json(directory / "results.json", records)
    invocation_id = uuid.uuid4().hex[:12]
    write_json(directory / f"quota-{invocation_id}.json", {"verified_at": datetime.now().astimezone().isoformat(),
               "quota": quota, "budget": budget.snapshot(), "catalogue_endpoints": catalogues})
    attempted_ids = {r["run_id"] for r in records}
    attempted_now = 0
    stop_reason = "schedule_finished"
    for run in schedule:
        if run["run_id"] in attempted_ids:
            continue
        if args.max_sessions and attempted_now >= args.max_sessions:
            stop_reason = "invocation_session_limit"
            break
        if not budget.can_start(policy["max_requests_per_session"]):
            stop_reason = "free_quota_or_cost_confirmation"
            break
        hashes = {p.name: sha256(p) for p in sorted((ROOT / "scripts").glob("*.py"))}
        if (hashes != frozen["script_sha256"] or sha256(manifest_path) != frozen["manifest_sha256"]
                or sha256(config_path) != manifest["pilot_config_sha256"]
                or sha256(ROOT / "experiment/analysis_prompt.txt") != frozen["analysis_prompt_sha256"]):
            raise RuntimeError("Código ou manifesto mudou durante a campanha; interrompida antes de nova análise.")
        attempt_path = directory / "attempts" / (run["run_id"] + ".json")
        write_json(attempt_path, {"run": run, "status": "started"})
        current = run_one(run, args.phase, key, config, budget)
        write_json(attempt_path, {"run": run, "status": "finished", "result": current})
        records.append(current)
        attempted_now += 1
        write_json(directory / "results.json", redact(records, key))
        if current.get("interrupted_attempt"):
            stop_reason = "coordinator_interrupted"
            break
        if args.phase == "connectivity" and current["status"] != "completed":
            stop_reason = "connectivity_failure"
            break
    summary = {"campaign_id": campaign_id, "phase": args.phase, "attempted": len(records),
               "pilot_config_sha256": sha256(config_path),
               "completed": sum(r["status"] == "completed" for r in records),
               "technical_failures": sum(r["status"] == "technical_failure" for r in records),
               "remaining_unattempted": len(schedule) - len(records), "stop_reason": stop_reason,
               "budget_this_invocation": budget.snapshot(),
               "result_paths": [str(ROOT / "build/sessions" / args.phase / r["session_id"] / "result.json") for r in records if r.get("session_id")]}
    write_json(directory / "summary.json", summary)
    write_json(ROOT / f"build/latest-{args.phase}-campaign.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    key = None


if __name__ == "__main__":
    main()
