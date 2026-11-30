"""Relay local de inferência com captura privada; fixture não usa modelos reais.

A chave OpenRouter permanece no coordenador. O cliente isolado recebe somente
um token local e não tem rede IP externa. Headers de autenticação não são gravados.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from inference_records import BudgetExceeded, response_receipt
from free_access import FreeRequestBudget


def fixture_completion(model, text, stream):
    if stream:
        chunks = [
            {"choices": [{"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
        ]
        data = "".join("data: " + json.dumps(c) + "\n\n" for c in chunks) + "data: [DONE]\n\n"
        return 200, "text/event-stream", data.encode()
    data = {"id": "offline-fixture", "object": "chat.completion", "model": model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}
    return 200, "application/json", json.dumps(data).encode()


def fixture_tool_call(name, arguments, index, stream):
    call = {"id": f"offline-call-{index}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)}}
    if stream:
        chunks = [
            {"choices": [{"index": 0, "delta": {"role": "assistant", "tool_calls": [call | {"index": 0}]}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]},
        ]
        data = "".join("data: " + json.dumps(c) + "\n\n" for c in chunks) + "data: [DONE]\n\n"
        return 200, "text/event-stream", data.encode()
    data = {"id": "offline-fixture", "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": None, "tool_calls": [call]},
                         "finish_reason": "tool_calls"}]}
    return 200, "application/json", json.dumps(data).encode()


class CaptureGateway:
    def __init__(self, output, model, provider, fixture=None, api_key=None, max_requests=12, budget=None):
        if fixture is None and not api_key:
            raise ValueError("Chave OpenRouter ausente; nenhuma chamada real será feita.")
        if fixture is None and isinstance(budget, FreeRequestBudget):
            if not model.endswith(":free") or provider.get("allow_fallbacks") is not False or len(provider.get("only", [])) != 1:
                raise ValueError("Coleta gratuita exige modelo :free e rota única sem fallback.")
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=False)
        self.model = model
        self.provider = provider
        self.fixture = fixture
        self.api_key = api_key
        self.max_requests = max_requests
        self.budget = budget
        self.token = secrets.token_urlsafe(24)
        self.requests = []
        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server.server_port}/v1"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def handler(self):
        gateway = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def send_data(self, status, content_type, data):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def fail(self, status, message):
                self.send_data(status, "application/json", json.dumps({"error": {"message": message}}).encode())

            def authorized(self):
                return secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + gateway.token)

            def do_GET(self):
                if not self.authorized():
                    return self.fail(401, "Token local inválido.")
                if self.path != "/v1/models":
                    return self.fail(404, "Rota não permitida.")
                body = {"object": "list", "data": [{"id": gateway.model, "object": "model"}]}
                self.send_data(200, "application/json", json.dumps(body).encode())

            def do_POST(self):
                if not self.authorized():
                    return self.fail(401, "Token local inválido.")
                if self.path != "/v1/chat/completions":
                    return self.fail(404, "Rota não permitida.")
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 2 * 1024 * 1024:
                        return self.fail(413, "Corpo ausente ou acima de 2 MiB.")
                    raw = self.rfile.read(length)
                    request = json.loads(raw)
                    if not isinstance(request, dict) or request.get("model") != gateway.model:
                        return self.fail(400, "Modelo diferente do registrado para a sessão.")
                    if not isinstance(request.get("messages"), list):
                        return self.fail(400, "Lista messages ausente.")
                except (ValueError, UnicodeError):
                    return self.fail(400, "JSON inválido.")
                reservation = None
                with gateway.lock:
                    if len(gateway.requests) >= gateway.max_requests:
                        return self.fail(429, "Limite de requisições da sessão atingido.")
                    if gateway.budget is not None and gateway.fixture is None:
                        try:
                            reservation = gateway.budget.reserve()
                        except BudgetExceeded:
                            return self.fail(402, "Limite de custo/cota ou confirmação de preço atingido.")
                    index = len(gateway.requests) + 1
                    gateway.requests.append(request)
                stem = gateway.output / f"request-{index:03d}"
                stem.with_suffix(".client.json").write_bytes(raw)
                effective = request | {"provider": gateway.provider, "temperature": 0.2, "top_p": 1,
                                       "max_tokens": 4096, "reasoning": {"effort": "medium"}}
                effective.pop("max_completion_tokens", None)
                if reservation:
                    effective["provider"] = effective["provider"] | {"max_price": gateway.budget.price_caps}
                stem.with_suffix(".effective.json").write_text(json.dumps(effective, ensure_ascii=False, indent=2) + "\n")
                started = time.monotonic()
                mode = "offline_fixture" if gateway.fixture else "live_openrouter"
                try:
                    if gateway.fixture:
                        status, content_type, response = gateway.fixture(request, index)
                        stem.with_suffix(".response.bin").write_bytes(response)
                        self.send_data(status, content_type, response)
                    else:
                        if isinstance(gateway.budget, FreeRequestBudget):
                            gateway.budget.throttle()
                        upstream = Request(
                            "https://openrouter.ai/api/v1/chat/completions",
                            data=json.dumps(effective).encode(), method="POST",
                            headers={"Authorization": "Bearer " + gateway.api_key, "Content-Type": "application/json"},
                        )
                        try:
                            source = urlopen(upstream, timeout=120)
                        except HTTPError as error:
                            source = error
                        with source, stem.with_suffix(".response.bin").open("wb") as log:
                            status = source.status
                            self.send_response(status)
                            self.send_header("Content-Type", source.headers.get("Content-Type", "application/json"))
                            self.end_headers()
                            while block := source.read1(16384):
                                log.write(block)
                                self.wfile.write(block)
                                self.wfile.flush()
                except Exception as error:
                    # Não serializar objetos de Request ou headers com a chave real.
                    stem.with_suffix(".error.json").write_text(json.dumps({"type": type(error).__name__}))
                    status = 502
                finally:
                    response_path = stem.with_suffix(".response.bin")
                    receipt = response_receipt(response_path) if response_path.exists() else None
                    if reservation:
                        usage = receipt.get("usage") if receipt else None
                        gateway.budget.settle(reservation, usage.get("cost") if isinstance(usage, dict) else None)
                    record = {"mode": mode, "status": status, "duration_seconds": round(time.monotonic() - started, 3),
                              "model": gateway.model, "provider_constraint": gateway.provider,
                              "real_model_call": gateway.fixture is None, "receipt": receipt,
                              "budget": gateway.budget.snapshot() if gateway.budget else None}
                    stem.with_suffix(".metadata.json").write_text(json.dumps(record, indent=2) + "\n")

        return Handler
