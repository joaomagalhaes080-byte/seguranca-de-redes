"""Valida autenticação, rota e tool calling antes do piloto; nunca grava a chave."""

import argparse
from datetime import datetime
import getpass
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from session_workspace import ROOT, write_json
from free_access import free_endpoint, free_quota, provider_confirmed, provider_for


def read_key(from_stdin=False):
    if from_stdin:
        key = getpass.getpass("Credencial OpenRouter (não será gravada): ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    else:
        key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        raise ValueError("Credencial ausente.")
    return key


def redact(value, key):
    if isinstance(value, str):
        return re.sub(r"sk-or-v1-[A-Za-z0-9]+", "[REDACTED]", value.replace(key, "[REDACTED]"))
    if isinstance(value, dict):
        return {k: redact(v, key) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, key) for v in value]
    return value


def api_json(path, key=None, payload=None):
    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    request = Request("https://openrouter.ai/api/v1/" + path, data=data, headers=headers)
    try:
        response = urlopen(request, timeout=120)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key-stdin", action="store_true")
    parser.add_argument("--skip-inference", action="store_true")
    parser.add_argument("--test-tools", action="store_true", help="faz uma chamada sintética gratuita por modelo")
    args = parser.parse_args()
    if args.skip_inference and args.test_tools:
        parser.error("Escolha somente consulta ou teste de ferramentas.")
    key = read_key(args.key_stdin)
    config = json.loads((ROOT / "experiment/pilot.json").read_text())
    if config.get("access_mode") != "free_only":
        raise SystemExit("Preflight atual exige modo gratuito.")
    record = {"stage": "authenticated_connectivity_preflight", "pilot_analyses": 0,
              "real_inference_requests": 0, "models": [], "credential_persisted": False}
    output = ROOT / "build/live-preflight" / datetime.now().strftime("%Y%m%dT%H%M%S")
    output.mkdir(parents=True, exist_ok=False)
    status, auth = api_json("key", key)
    record["authentication"] = {"http_status": status, "valid": status == 200}
    if status != 200:
        record["authentication"]["error"] = redact(auth.get("error", {}), key)
    else:
        data = auth.get("data", {})
        record["free_quota"] = free_quota(auth)
        record["authentication"]["credit_limit_configured"] = data.get("limit") is not None
        record["authentication"]["remaining_credit_positive"] = data.get("limit_remaining") is None or data.get("limit_remaining", 0) > 0
        for model in config["models"]:
            code, endpoints = api_json("models/" + model + "/endpoints")
            try:
                candidates = [free_endpoint(config, model, endpoints)] if code == 200 else []
            except ValueError:
                candidates = []
            model_record = {"model": model, "catalog_http_status": code,
                            "candidate_endpoints": [{k: e.get(k) for k in ["name", "provider_name", "tag", "quantization", "pricing", "supported_parameters"]} for e in candidates]}
            if args.test_tools and candidates and record["real_inference_requests"] + 2 < record["free_quota"]["remaining"]:
                payload = {"model": model, "provider": provider_for(config, model) | {"max_price": {"prompt": 0, "completion": 0}},
                           "messages": [{"role": "user", "content": "Chame confirmar_conectividade com ok=true."}],
                           "tools": [{"type": "function", "function": {"name": "confirmar_conectividade", "description": "Confirma conectividade.",
                                      "parameters": {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"], "additionalProperties": False}}}],
                           "tool_choice": "auto",
                           "temperature": 0.2, "top_p": 1, "max_tokens": 4096, "reasoning": {"effort": "medium"}, "stream": False}
                response_status, result = api_json("chat/completions", key, payload)
                record["real_inference_requests"] += 1
                safe_result = redact(result, key)
                write_json(output / (model.replace("/", "--") + ".request.json"), payload)
                write_json(output / (model.replace("/", "--") + ".response.json"), safe_result)
                calls = [c for choice in result.get("choices", []) for c in choice.get("message", {}).get("tool_calls", [])]
                model_record["inference"] = {"http_status": response_status, "provider": result.get("provider"),
                                             "returned_model": result.get("model"), "usage": result.get("usage"),
                                             "expected_tool_returned": any(c.get("function", {}).get("name") == "confirmar_conectividade" for c in calls),
                                             "error": safe_result.get("error")}
                if result.get("usage", {}).get("cost") != 0:
                    model_record["inference"]["zero_cost_confirmed"] = False
                    record["models"].append(model_record)
                    break
                model_record["inference"]["zero_cost_confirmed"] = True
            record["models"].append(model_record)
    record = redact(record, key)
    record["served_inferences"] = sum(m.get("inference", {}).get("http_status") == 200 for m in record["models"])
    record["ready_for_integration"] = record["authentication"]["valid"] and len(record["models"]) == len(config["models"]) and all(
        m.get("inference", {}).get("expected_tool_returned") and m.get("inference", {}).get("zero_cost_confirmed") and provider_confirmed(config, m["model"], m.get("inference", {}).get("provider")) for m in record["models"])
    write_json(output / "summary.json", record)
    write_json(ROOT / "build/latest-live-preflight.json", record)
    print(json.dumps({"authentication_valid": record["authentication"]["valid"],
                      "ready_for_integration": record["ready_for_integration"],
                      "inference_api_requests": record["real_inference_requests"], "served_inferences": record["served_inferences"],
                      "models": [{"model": m["model"], "inference": m.get("inference")} for m in record["models"]]}, ensure_ascii=False, indent=2), flush=True)
    key = None
    if not record["authentication"]["valid"]:
        return 2
    return 0 if not args.test_tools or record["ready_for_integration"] else 3


if __name__ == "__main__":
    sys.exit(main())
