"""Política de acesso gratuito: rota fixa, catálogo verificado e cota finita."""

from decimal import Decimal, InvalidOperation
import threading
import time

from inference_records import BudgetExceeded


def provider_for(config, model):
    if model not in config["models"]:
        raise ValueError("Modelo fora do protocolo.")
    return config.get("model_routes", {}).get(model, {}).get("provider", config.get("provider", {}))


def provider_confirmed(config, model, returned):
    expected = config.get("model_routes", {}).get(model, {}).get("response_provider_names", ["DeepInfra"])
    return isinstance(returned, str) and returned.casefold() in {name.casefold() for name in expected}


def free_endpoint(config, model, catalogue):
    if not model.endswith(":free"):
        raise ValueError("Somente identificadores :free são permitidos.")
    route = provider_for(config, model)
    if route.get("allow_fallbacks") is not False or len(route.get("only", [])) != 1:
        raise ValueError("É necessária uma única rota, sem fallback.")
    for endpoint in catalogue.get("data", {}).get("endpoints", []):
        if endpoint.get("tag") not in route["only"]:
            continue
        try:
            pricing = endpoint["pricing"]
            zero = all(Decimal(str(pricing[k])) == 0 for k in ["prompt", "completion"])
            # Outros encargos eventualmente introduzidos também devem ser zero.
            zero = zero and all(Decimal(str(v)) == 0 for k, v in pricing.items() if k != "discount")
        except (KeyError, InvalidOperation, TypeError):
            zero = False
        parameters = set(endpoint.get("supported_parameters", []))
        if zero and {"tools", "tool_choice", "max_tokens", "temperature", "top_p", "reasoning"} <= parameters:
            if not endpoint.get("supports_tool_choice", {}).get("auto"):
                continue
            return endpoint
    raise ValueError("Endpoint gratuito compatível não encontrado; nenhuma inferência será feita.")


def free_quota(auth):
    data = auth.get("data", {})
    quota = data.get("free_model_daily_requests", {})
    remaining = quota.get("remaining")
    if not isinstance(remaining, int) or isinstance(remaining, bool) or remaining < 0:
        raise ValueError("Cota gratuita não verificável; coleta interrompida.")
    return {k: quota.get(k) for k in ["used", "limit", "remaining"]}


class FreeRequestBudget:
    price_caps = {"prompt": 0, "completion": 0}

    def __init__(self, available, reserve=2, interval=3.1):
        self.limit = max(0, available - reserve)
        self.used = 0
        self.known = 0
        self.unknown = 0
        self.blocked = False
        self.pending = set()
        self.lock = threading.Lock()
        self.interval = interval
        self.last_request = 0
        self.rate_lock = threading.Lock()

    def throttle(self):
        with self.rate_lock:
            time.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()

    def can_start(self, session_limit):
        with self.lock:
            return not self.blocked and self.limit - self.used >= session_limit

    def reserve(self, max_output_tokens=4096):
        with self.lock:
            if self.blocked or self.used >= self.limit:
                raise BudgetExceeded("Cota gratuita ou confirmação de preço indisponível.")
            self.used += 1
            self.pending.add(self.used)
            return self.used

    def settle(self, identifier, cost):
        with self.lock:
            if identifier not in self.pending:
                raise ValueError("Requisição sem reserva.")
            self.pending.remove(identifier)
            if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost == 0:
                self.known += 1
            else:
                self.unknown += 1
                self.blocked = True

    def snapshot(self):
        with self.lock:
            return {"mode": "free_only", "limit_usd": 0, "request_limit": self.limit,
                    "requests_used": self.used, "requests_remaining": self.limit - self.used,
                    "zero_cost_receipts": self.known, "unconfirmed_or_nonzero_cost": self.unknown,
                    "blocked": self.blocked, "price_caps_per_million": self.price_caps}
