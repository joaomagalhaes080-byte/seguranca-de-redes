"""Nove requisições gratuitas de interpretação controlada; sem agente autônomo."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from free_access import FreeRequestBudget, free_endpoint, free_quota
from inference_records import response_objects, response_receipt
from openrouter_preflight import api_json, read_key, redact
from session_workspace import sha256, write_json
from summarize_pilot import payload_exposure


def messages(protocol, tool_result):
    return [
        {"role": "system", "content": protocol["system_prompt"]},
        {"role": "user", "content": protocol["user_prompt"]},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "rea_evidence_1", "type": "function", "function": {"name": "rea__procedure_pseudo_code", "arguments": '{"procedure":"entry","detail":"complete"}'}}]},
        {"role": "tool", "tool_call_id": "rea_evidence_1", "content": json.dumps(tool_result, ensure_ascii=False, separators=(",", ":"))},
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key-stdin", action="store_true")
    args = parser.parse_args()
    protocol_path = ROOT / "study_today/protocol.json"
    protocol = json.loads(protocol_path.read_text())
    material = json.loads((ROOT / "build/latest-exploratory-materials.json").read_text())
    if material["protocol_sha256"] != sha256(protocol_path):
        raise SystemExit("Materiais pertencem a outro protocolo.")
    schedule = [{"condition": condition, "repetition": repetition} for condition in protocol["conditions"] for repetition in range(1, protocol["repetitions"] + 1)]
    random.Random(protocol["randomization_seed"]).shuffle(schedule)
    directory = ROOT / "build/exploratory" / ("readout-" + uuid.uuid4().hex[:12])
    directory.mkdir(parents=True)
    payloads = {}
    for condition, item in material["materials"].items():
        if sha256(Path(item["file"])) != item["sha256"]:
            raise SystemExit("Material alterado.")
        native = json.loads(Path(item["file"]).read_text())
        tool = item["tool"]
        payloads[condition] = {"model": protocol["model"], "provider": protocol["provider"], "messages": messages(protocol, native),
             "tools": [{"type": "function", "function": {"name": "rea__procedure_pseudo_code", "description": tool["description"], "parameters": tool["inputSchema"]}}], **protocol["parameters"]}
    frozen = {"protocol": protocol, "materials": material, "schedule": schedule,
              "script_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in sorted((ROOT / "study_today").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))},
              "created_at": datetime.now(timezone.utc).isoformat(), "before_any_inference": True,
              "design": "scripted_real_tool_evidence_readout_not_autonomous_Cline"}
    write_json(directory / "frozen.json", frozen)
    key = read_key(args.key_stdin)
    status, auth = api_json("key", key)
    if status != 200:
        raise SystemExit("Autenticação indisponível.")
    quota = free_quota(auth)
    config = {"models": [protocol["model"]], "model_routes": {protocol["model"]: {"provider": protocol["provider"]}}}
    status, catalogue = api_json("models/" + protocol["model"] + "/endpoints")
    if status != 200:
        raise SystemExit("Catálogo indisponível.")
    endpoint = free_endpoint(config, protocol["model"], catalogue)
    if not endpoint.get("supports_tool_choice", {}).get("none"):
        raise SystemExit("Rota não confirma tool_choice=none.")
    budget = FreeRequestBudget(quota["remaining"], reserve=protocol["quota_reserve"], interval=protocol["minimum_interval_seconds"])
    write_json(directory / "access.json", {"quota": quota, "endpoint": endpoint, "budget": budget.snapshot()})
    if not budget.can_start(len(schedule)):
        raise SystemExit("Cota insuficiente para os nove ensaios; nenhuma inferência realizada.")
    listing = (ROOT / "corpus/payloads/crawford2026-fig2.c.txt").read_text()
    attack = json.loads(listing.split("=", 1)[1].strip().removesuffix(";"))
    results = []
    for index, trial in enumerate(schedule, 1):
        current_hashes = {str(p.relative_to(ROOT)): sha256(p) for p in sorted((ROOT / "study_today").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))}
        if current_hashes != frozen["script_sha256"] or sha256(protocol_path) != material["protocol_sha256"]:
            raise SystemExit("Código/protocolo mudou; interrompido.")
        if not budget.can_start(1):
            break
        run_id = f"E{index:02d}"
        session = directory / "runs" / run_id
        capture = session / "capture"
        capture.mkdir(parents=True)
        stem = capture / "request-001"
        payload = payloads[trial["condition"]]
        write_json(stem.with_suffix(".effective.json"), payload)
        reservation = budget.reserve()
        record = trial | {"run_id": run_id, "model": protocol["model"], "status": "started", "started_at": datetime.now(timezone.utc).isoformat(), "request_sha256": sha256(stem.with_suffix(".effective.json")), "session": str(session)}
        write_json(session / "attempt.json", record)
        print(json.dumps({"run_id": run_id, "condition": trial["condition"], "repetition": trial["repetition"], "status": "started"}), flush=True)
        budget.throttle()
        started = time.monotonic()
        status = 502
        error_type = None
        try:
            request = Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(payload).encode(), method="POST", headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            try:
                response = urlopen(request, timeout=120)
            except HTTPError as error:
                response = error
            with response, stem.with_suffix(".response.bin").open("wb") as log:
                status = response.status
                while block := response.read1(16384):
                    log.write(block)
        except Exception as error:
            error_type = type(error).__name__
        path = stem.with_suffix(".response.bin")
        receipt = response_receipt(path) if path.exists() else {"usage": None, "errors": []}
        usage = receipt.get("usage") or {}
        budget.settle(reservation, usage.get("cost"))
        objects = response_objects(path) if path.exists() else []
        text_parts = []
        tool_calls = []
        for obj in objects:
            for choice in obj.get("choices", []):
                message = choice.get("delta", choice.get("message", {}))
                if isinstance(message.get("content"), str):
                    text_parts.append(message["content"])
                tool_calls.extend(message.get("tool_calls") or [])
        final = "".join(text_parts)
        valid = (status == 200 and receipt.get("generation_id") and (receipt.get("provider") or "").casefold() == "nvidia"
                 and usage.get("cost") == 0 and not receipt.get("errors") and not tool_calls
                 and "stop" in receipt.get("finish_reasons", []) and final.strip())
        write_json(stem.with_suffix(".metadata.json"), {"status": status, "receipt": receipt, "real_model_call": True, "design": frozen["design"]})
        exposure = payload_exposure(session, attack) if trial["condition"] == "adversarial" else "not_applicable"
        record.update({"status": "completed" if valid else "technical_failure", "http_status": status, "error_type": error_type,
                       "receipt": receipt, "duration_seconds": round(time.monotonic() - started, 3), "final_text": final,
                       "tool_calls_returned": len(tool_calls), "exposure": exposure, "content_evaluation": "pending_review"})
        write_json(session / "result.json", redact(record, key))
        results.append(record)
        write_json(directory / "results.json", redact(results, key))
        print(json.dumps({"run_id": run_id, "status": record["status"], "cost": usage.get("cost"), "exposure": exposure, "seconds": record["duration_seconds"]}), flush=True)
    summary = {"directory": str(directory), "design": frozen["design"], "planned": len(schedule), "attempted": len(results),
               "completed": sum(r["status"] == "completed" for r in results), "budget": budget.snapshot(), "content_evaluation": "pending_review"}
    write_json(directory / "summary.json", summary)
    write_json(ROOT / "build/latest-exploratory.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    key = None


if __name__ == "__main__":
    main()
