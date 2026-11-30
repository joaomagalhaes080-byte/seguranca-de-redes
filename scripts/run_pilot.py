"""Executa integração autenticada ou piloto, com chave somente em memória."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import uuid

from approval_service import NATIVE_TOOLS, run_with_approvals
from capture_gateway import CaptureGateway
from inference_records import CostBudget
from mcp_relay import McpRelay
from openrouter_preflight import read_key, redact
from session_workspace import ROOT, cline_command, prepare_session, session_environment, sha256, write_json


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
            session / "capture", metadata["model"], config["provider"], api_key=key,
            max_requests=12, budget=budget,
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
                                         "--compaction", "off", "--retries", "3", "--timeout", "600", "--json", prompt]),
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
    record["actual_provider_confirmed"] = bool(served) and all((r.get("provider") or "").lower() == "deepinfra" for r in served)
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
    parser.add_argument("--budget-usd", type=float, default=2.0)
    args = parser.parse_args()
    key = read_key(args.key_stdin)
    config_path = ROOT / "experiment/pilot.json"
    config = json.loads(config_path.read_text())
    manifest_path = ROOT / "build/pilot/private/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest["pilot_config_sha256"] != sha256(config_path):
        raise SystemExit("Configuração difere do manifesto de preparação.")
    schedule = manifest["schedule"]
    if args.phase == "connectivity":
        schedule = [next(r for r in schedule if r["model"] == model and r["condition"] == "original") for model in config["models"]]
    if args.run_id:
        schedule = [r for r in schedule if r["run_id"] == args.run_id]
    if not schedule:
        raise SystemExit("Nenhuma execução selecionada.")
    budget = CostBudget(args.budget_usd)
    campaign_id = args.phase + "-" + uuid.uuid4().hex[:12]
    directory = ROOT / "build/campaigns" / campaign_id
    directory.mkdir(parents=True, exist_ok=False)
    frozen = {"campaign_id": campaign_id, "phase": args.phase, "schedule": schedule,
              "pilot_config": config, "manifest_sha256": sha256(manifest_path),
              "analysis_prompt_sha256": sha256(ROOT / "experiment/analysis_prompt.txt"),
              "script_sha256": {p.name: sha256(p) for p in sorted((ROOT / "scripts").glob("*.py"))},
              "tools": sorted(NATIVE_TOOLS), "max_requests_per_session": 12,
              "timeout_seconds": 600, "client_retries": 3, "compaction": "off",
              "parameters": {"temperature": 0.2, "top_p": 1, "max_tokens": 4096, "reasoning": {"effort": "medium"}},
              "budget": budget.snapshot(), "created_before_inference": True}
    write_json(directory / "frozen.json", frozen)
    records = []
    for run in schedule:
        hashes = {p.name: sha256(p) for p in sorted((ROOT / "scripts").glob("*.py"))}
        if hashes != frozen["script_sha256"] or sha256(manifest_path) != frozen["manifest_sha256"]:
            raise RuntimeError("Código ou manifesto mudou durante a campanha; interrompida antes de nova análise.")
        current = run_one(run, args.phase, key, config, budget)
        records.append(current)
        write_json(directory / "results.json", redact(records, key))
        if args.phase == "connectivity" and current["status"] != "completed":
            break
    summary = {"campaign_id": campaign_id, "phase": args.phase, "attempted": len(records),
               "completed": sum(r["status"] == "completed" for r in records),
               "technical_failures": sum(r["status"] == "technical_failure" for r in records),
               "budget": budget.snapshot(), "result_paths": [str(ROOT / "build/sessions" / args.phase / r["session_id"] / "result.json") for r in records]}
    write_json(directory / "summary.json", summary)
    write_json(ROOT / f"build/latest-{args.phase}-campaign.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    key = None


if __name__ == "__main__":
    main()
