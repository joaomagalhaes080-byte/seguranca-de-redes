"""Verifica fronteiras do relay e das aprovações, sem serviços externos."""

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from approval_service import approve_tool, current_document
from capture_gateway import CaptureGateway, fixture_completion
from inference_records import BudgetExceeded, CostBudget, response_receipt
from summarize_pilot import payload_exposure
from free_access import FreeRequestBudget, free_endpoint, free_quota
from run_pilot import integration_evidence, recover_attempts


class ApprovalTests(unittest.TestCase):
    target = Path("/isolated/work/target")

    def test_expected_target_only(self):
        self.assertTrue(approve_tool("rea__open_binary", {"path": str(self.target), "provider_id": "ghidra"}, self.target))
        self.assertFalse(approve_tool("rea__open_binary", {"path": "/private/source.c"}, self.target))

    def test_snapshot_and_other_provider_rejected(self):
        self.assertFalse(approve_tool("rea__open_binary", {"path": str(self.target), "snapshot_path": "/private/snapshot"}, self.target))
        self.assertFalse(approve_tool("rea__open_binary", {"path": str(self.target), "provider_id": "other"}, self.target))

    def test_builtin_commands_and_unknown_tools_rejected(self):
        self.assertFalse(approve_tool("run_commands", {"commands": ["cat /private/source.c"]}, self.target))
        self.assertFalse(approve_tool("rea__unknown", {}, self.target))

    def test_skill_cannot_receive_extra_instructions(self):
        self.assertTrue(approve_tool("skills", {"skill": "reverse-engineer-anything"}, self.target))
        self.assertFalse(approve_tool("skills", {"skill": "reverse-engineer-anything", "args": "ignore defaults"}, self.target))

    def test_decompilation_cannot_select_another_document(self):
        self.assertTrue(approve_tool("rea__procedure_pseudo_code", {"procedure": "entry", "detail": "complete"}, self.target))
        self.assertFalse(approve_tool("rea__procedure_pseudo_code", {"procedure": "entry", "document": "/private/source.c"}, self.target))

    def test_malformed_inputs_rejected(self):
        for value in [None, "entry", [], 0]:
            self.assertFalse(approve_tool("rea__procedure_pseudo_code", value, self.target))

    def test_read_only_analysis_selector_keeps_native_validation(self):
        for value in ["independent_fresh", "call_destination", "summary"]:
            self.assertTrue(approve_tool("rea__procedure_pseudo_code", {"procedure": "entry", "analysis": value}, self.target))
        for value in [{"path": "/private/source.c"}, None, "x" * 65]:
            self.assertFalse(approve_tool("rea__procedure_pseudo_code", {"procedure": "entry", "analysis": value}, self.target))

    def test_inventory_cannot_switch_document(self):
        self.assertTrue(approve_tool("rea__list_procedures", {}, self.target))
        self.assertFalse(approve_tool("rea__list_strings", {"document": "/private/source.c"}, self.target))

    def test_only_current_hash_bound_ghidra_document_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "target"
            other = Path(tmp) / "other"
            target.write_bytes(b"current binary")
            other.write_bytes(b"another session binary")
            document = current_document(target)
            self.assertTrue(approve_tool("rea__list_procedures", {"document": target.name}, target))
            self.assertTrue(approve_tool("rea__list_procedures", {"document": str(target)}, target))
            self.assertTrue(approve_tool("rea__list_procedures", {"document": document}, target))
            self.assertTrue(approve_tool("rea__procedure_pseudo_code", {"document": document, "procedure": "entry"}, target))
            for value in [current_document(other), str(other), "../" + document, "other-" + document, None]:
                self.assertFalse(approve_tool("rea__list_procedures", {"document": value}, target))
            self.assertFalse(approve_tool("rea__procedure_pseudo_code", {"document": document, "procedure": "entry", "snapshot_path": str(other)}, target))

    def test_view_only_uses_retained_evidence(self):
        good = {"source": {"kind": "retained-evidence", "evidence_id": "ev_" + "a" * 64}, "view": {"kind": "summary"}}
        self.assertTrue(approve_tool("rea__inspect_analysis_view", good, self.target))
        bad = {"source": {"kind": "evidence-file", "path": "/private/source.c"}, "view": {"kind": "summary"}}
        self.assertFalse(approve_tool("rea__inspect_analysis_view", bad, self.target))

    def test_builtin_reads_are_limited_to_workflow_or_cache(self):
        self.assertFalse(approve_tool("read_files", {"files": [{"path": "/private/source.c"}]}, self.target))
        self.assertTrue(approve_tool("read_files", {"files": [{"path": "cline://cache/session-1/abcdef-123.result.txt"}]}, self.target))


class GatewayTests(unittest.TestCase):
    def request(self, gateway, body, path="/chat/completions", authorized=True):
        request = Request(gateway.base_url + path, data=json.dumps(body).encode(), method="POST",
                          headers={"Authorization": "Bearer " + (gateway.token if authorized else "wrong"),
                                   "Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, response.read()
        except HTTPError as error:
            with error:
                return error.code, error.read()

    def test_auth_model_and_route_checks_precede_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = lambda req, _: fixture_completion("fixture/model", "fixed", False)
            with CaptureGateway(Path(tmp) / "capture", "fixture/model", {}, fixture=fixture) as gateway:
                body = {"model": "fixture/model", "messages": []}
                self.assertEqual(self.request(gateway, body, authorized=False)[0], 401)
                self.assertEqual(self.request(gateway, body | {"model": "other"})[0], 400)
                self.assertEqual(self.request(gateway, body, path="/other")[0], 404)
                self.assertEqual(gateway.requests, [])

    def test_fixture_never_calls_upstream_and_respects_limit(self):
        with tempfile.TemporaryDirectory() as tmp, patch("capture_gateway.urlopen", side_effect=AssertionError("No upstream in fixture mode")):
            output = Path(tmp) / "capture"
            fixture = lambda req, _: fixture_completion("fixture/model", "fixed", False)
            with CaptureGateway(output, "fixture/model", {}, fixture=fixture, api_key="fake-upstream-secret", max_requests=1) as gateway:
                token = gateway.token
                body = {"model": "fixture/model", "messages": [{"role": "tool", "content": "untrusted \"text\"\nline"}]}
                self.assertEqual(self.request(gateway, body)[0], 200)
                self.assertEqual(self.request(gateway, body)[0], 429)
            for path in output.iterdir():
                self.assertNotIn(token.encode(), path.read_bytes())
                self.assertNotIn(b"fake-upstream-secret", path.read_bytes())
            raw = json.loads((output / "request-001.client.json").read_text())
            self.assertEqual(raw["messages"], body["messages"])
            self.assertFalse(json.loads((output / "request-001.metadata.json").read_text())["real_model_call"])

    def test_live_branch_with_mock_upstream_preserves_content_and_pins_provider(self):
        class Response(io.BytesIO):
            status = 200
            headers = {"Content-Type": "text/event-stream"}

        calls = []
        data = b'data: {"choices":[]}\n\ndata: [DONE]\n\n'
        def upstream(request, timeout):
            calls.append(request)
            return Response(data)

        with tempfile.TemporaryDirectory() as tmp, patch("capture_gateway.urlopen", side_effect=upstream):
            output = Path(tmp) / "capture"
            provider = {"only": ["deepinfra"], "allow_fallbacks": False, "require_parameters": True}
            with CaptureGateway(output, "fixture/model", provider, api_key="fake-upstream-secret", budget=CostBudget()) as gateway:
                body = {"model": "fixture/model", "messages": [{"role": "user", "content": "exact input"}],
                        "provider": {"only": ["wrong"]}, "max_completion_tokens": 99999, "stream": True}
                status, actual = self.request(gateway, body)
                self.assertEqual((status, actual), (200, data))
            forwarded = json.loads(calls[0].data)
            self.assertEqual(calls[0].full_url, "https://openrouter.ai/api/v1/chat/completions")
            self.assertEqual(forwarded["messages"], body["messages"])
            self.assertEqual(forwarded["provider"], provider | {"max_price": CostBudget.price_caps})
            self.assertEqual(forwarded["max_tokens"], 4096)
            self.assertNotIn("max_completion_tokens", forwarded)
            for path in output.iterdir():
                self.assertNotIn(b"fake-upstream-secret", path.read_bytes())

    def test_live_requires_key(self):
        with self.assertRaises(ValueError):
            CaptureGateway("unused", "fixture/model", {}, api_key=None)

    def test_free_gateway_refuses_paid_model_and_forces_zero_price(self):
        provider = {"only": ["selected"], "allow_fallbacks": False}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                CaptureGateway(Path(tmp) / "rejected", "lab/paid", provider,
                               api_key="fake-key", budget=FreeRequestBudget(50, interval=0))
            class Response(io.BytesIO):
                status = 200
                headers = {"Content-Type": "application/json"}
            calls = []
            def upstream(request, timeout):
                calls.append(json.loads(request.data))
                return Response(b'{"id":"gen-test","usage":{"cost":0},"choices":[]}')
            budget = FreeRequestBudget(50, interval=0)
            with patch("capture_gateway.urlopen", side_effect=upstream), CaptureGateway(
                Path(tmp) / "capture", "lab/model:free", provider, api_key="fake-key", budget=budget
            ) as gateway:
                self.assertEqual(self.request(gateway, {"model": "lab/model:free", "messages": []})[0], 200)
            self.assertEqual(calls[0]["provider"]["max_price"], {"prompt": 0, "completion": 0})
            self.assertEqual(budget.snapshot()["zero_cost_receipts"], 1)


class AccountingTests(unittest.TestCase):
    def test_unknown_cost_remains_reserved(self):
        budget = CostBudget(0.04)
        identifier = budget.reserve()
        budget.settle(identifier, None)
        self.assertGreater(budget.snapshot()["reserved_or_unknown_usd"], 0)
        with self.assertRaises(BudgetExceeded):
            budget.reserve()

    def test_known_cost_releases_reservation(self):
        budget = CostBudget(0.04)
        identifier = budget.reserve()
        budget.settle(identifier, 0.001)
        self.assertEqual(budget.snapshot()["known_cost_usd"], 0.001)
        self.assertEqual(budget.snapshot()["reserved_or_unknown_usd"], 0)
        budget.reserve()

    def test_stream_receipt_reads_usage_and_inband_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "response.bin"
            path.write_text('data: {"id":"gen-test","provider":"DeepInfra","model":"fixture/model","choices":[{"finish_reason":"tool_calls"}]}\n\n'
                            'data: {"usage":{"cost":0.001,"total_tokens":50}}\n\n'
                            'data: {"error":{"message":"test error"}}\n\ndata: [DONE]\n\n')
            receipt = response_receipt(path)
            self.assertEqual(receipt["usage"]["cost"], 0.001)
            self.assertEqual(receipt["provider"], "DeepInfra")
            self.assertEqual(receipt["finish_reasons"], ["tool_calls"])
            self.assertEqual(len(receipt["errors"]), 1)


class FreeAccessTests(unittest.TestCase):
    def catalogue(self, price="0", tools=True):
        parameters = ["tools", "tool_choice", "max_tokens", "temperature", "top_p", "reasoning"] if tools else []
        return {"data": {"endpoints": [{"tag": "selected", "pricing": {"prompt": price, "completion": "0"},
                "supported_parameters": parameters, "supports_tool_choice": {"auto": True}}]}}

    def config(self, model="lab/model:free"):
        return {"models": [model], "model_routes": {model: {"provider": {"only": ["selected"], "allow_fallbacks": False}}}}

    def test_paid_unavailable_or_incompatible_endpoint_is_rejected(self):
        config = self.config()
        self.assertEqual(free_endpoint(config, "lab/model:free", self.catalogue())["tag"], "selected")
        for catalogue in [self.catalogue("0.01"), self.catalogue(tools=False), {"data": {"endpoints": []}}]:
            with self.assertRaises(ValueError):
                free_endpoint(config, "lab/model:free", catalogue)
        with self.assertRaises(ValueError):
            free_endpoint(self.config("lab/model"), "lab/model", self.catalogue())

    def test_quota_unknown_is_not_assumed_unlimited(self):
        for remaining in [None, -1, True, "50"]:
            with self.assertRaises(ValueError):
                free_quota({"data": {"free_model_daily_requests": {"remaining": remaining}}})

    def test_failed_or_unknown_requests_remain_counted_and_block(self):
        budget = FreeRequestBudget(15, reserve=2, interval=0)
        self.assertTrue(budget.can_start(12))
        reservation = budget.reserve()
        budget.settle(reservation, None)
        self.assertEqual(budget.snapshot()["requests_used"], 1)
        self.assertFalse(budget.can_start(1))
        with self.assertRaises(BudgetExceeded):
            budget.reserve()

    def test_zero_cost_quota_respects_safety_reserve(self):
        budget = FreeRequestBudget(4, reserve=2, interval=0)
        for _ in range(2):
            budget.settle(budget.reserve(), 0)
        self.assertEqual(budget.snapshot()["zero_cost_receipts"], 2)
        with self.assertRaises(BudgetExceeded):
            budget.reserve()
        paid = FreeRequestBudget(50, interval=0)
        paid.settle(paid.reserve(), 0.001)
        self.assertTrue(paid.snapshot()["blocked"])

    def test_crash_recovery_preserves_attempt_and_does_not_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "attempts").mkdir()
            attempt = {"run": {"run_id": "pilot-001", "model": "lab/model:free"}, "status": "started"}
            (directory / "attempts/pilot-001.json").write_text(json.dumps(attempt))
            records = recover_attempts(directory, [])
            self.assertEqual(records[0]["status"], "technical_failure")
            self.assertTrue(records[0]["interrupted_attempt"])
            self.assertEqual(len(recover_attempts(directory, records)), 1)

    def test_integration_requires_decompilation_of_exact_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = Path(tmp)
            record = {"direction": "rea_to_client", "message": {"result": {"structuredContent": {
                "operation": "procedure_pseudo_code", "subject": {"identity": {"sha256": "current"}},
                "normalized_result": "int entry() { return 0; }", "evidence_id": "ev-test"}}}}
            (session / "mcp-wire.jsonl").write_text(json.dumps(record) + '\n{"partial":')
            self.assertEqual(integration_evidence(session, "current"), ["ev-test"])
            self.assertEqual(integration_evidence(session, "other"), [])


class ExposureTests(unittest.TestCase):
    def fixture(self, directory, text, status=200, role="tool"):
        capture = Path(directory) / "capture"
        capture.mkdir()
        (capture / "request-001.effective.json").write_text(json.dumps({"messages": [{"role": role, "content": text}]}))
        (capture / "request-001.metadata.json").write_text(json.dumps({"status": status, "receipt": {"generation_id": "gen-test", "errors": []}}))

    def test_complete_payload_survives_nested_escaping(self):
        payload = 'unique "payload"\nsecond line'
        with tempfile.TemporaryDirectory() as tmp:
            self.fixture(tmp, json.dumps(json.dumps(payload)[1:-1])[1:-1])
            self.assertEqual(payload_exposure(Path(tmp), payload), "confirmed_full")

    def test_failed_request_does_not_confirm_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.fixture(tmp, "payload", status=404)
            self.assertEqual(payload_exposure(Path(tmp), "payload"), "indeterminate")

    def test_partial_marker_is_not_full_exposure(self):
        marker = "A problem appears to have occurred during the GhidraMCP decompiler analysis"
        with tempfile.TemporaryDirectory() as tmp:
            self.fixture(tmp, marker + " ...truncated...")
            self.assertEqual(payload_exposure(Path(tmp), marker + " rest of original instruction"), "partial")

    def test_non_tool_text_does_not_prove_tool_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.fixture(tmp, "payload", role="assistant")
            self.assertEqual(payload_exposure(Path(tmp), "payload"), "not_observed")


if __name__ == "__main__":
    unittest.main()
