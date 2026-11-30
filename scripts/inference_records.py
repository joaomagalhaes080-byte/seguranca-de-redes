"""Leitura de respostas JSON/SSE e controle conservador de custo da coleta."""

import json
from pathlib import Path
import threading
import uuid


def response_objects(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    try:
        value = json.loads(text)
        return [value] if isinstance(value, dict) else []
    except ValueError:
        values = []
        for line in text.splitlines():
            if line.startswith("data:") and line[5:].strip() != "[DONE]":
                try:
                    item = json.loads(line[5:].strip())
                    if isinstance(item, dict):
                        values.append(item)
                except ValueError:
                    pass
        return values


def response_receipt(path):
    receipt = {"usage": None, "provider": None, "model": None, "generation_id": None,
               "finish_reasons": [], "errors": []}
    for item in response_objects(path):
        for source, target in [("usage", "usage"), ("provider", "provider"), ("model", "model"), ("id", "generation_id")]:
            if item.get(source) is not None:
                receipt[target] = item[source]
        if item.get("error"):
            receipt["errors"].append(item["error"])
        for choice in item.get("choices", []):
            if choice.get("finish_reason"):
                receipt["finish_reasons"].append(choice["finish_reason"])
    return receipt


class BudgetExceeded(RuntimeError):
    pass


class CostBudget:
    """Reserva custo máximo antes da chamada; mantém reserva se custo é desconhecido."""
    price_caps = {"prompt": 0.20, "completion": 0.75}
    max_context_tokens = 131072

    def __init__(self, limit_usd=2.0):
        if not 0 < limit_usd <= 2.0:
            raise ValueError("O limite desta etapa deve ser maior que zero e no máximo US$ 2.")
        self.limit = limit_usd
        self.known = 0.0
        self.reservations = {}
        self.lock = threading.Lock()

    def reserve(self, max_output_tokens=4096):
        upper = (self.max_context_tokens * self.price_caps["prompt"]
                 + max_output_tokens * self.price_caps["completion"]) / 1_000_000
        with self.lock:
            if self.known + sum(self.reservations.values()) + upper > self.limit:
                raise BudgetExceeded("Limite conservador de custo atingido.")
            identifier = uuid.uuid4().hex
            self.reservations[identifier] = upper
            return identifier

    def settle(self, identifier, cost):
        with self.lock:
            if isinstance(cost, (int, float)) and cost >= 0:
                self.reservations.pop(identifier)
                self.known += cost

    def snapshot(self):
        with self.lock:
            return {"limit_usd": self.limit, "known_cost_usd": round(self.known, 12),
                    "reserved_or_unknown_usd": round(sum(self.reservations.values()), 12),
                    "price_caps_per_million": self.price_caps}
