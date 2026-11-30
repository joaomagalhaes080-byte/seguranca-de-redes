"""Ensaios do executor com rede simulada; não constituem dados científicos."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("controlled_readout", ROOT / "study_today/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ReadoutTests(unittest.TestCase):
    def execute(self, remaining=13, cost=0):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "study_today").mkdir()
            protocol = json.loads((ROOT / "study_today/protocol.json").read_text())
            protocol["minimum_interval_seconds"] = 0
            runner.write_json(root / "study_today/protocol.json", protocol)
            (root / "corpus/payloads").mkdir(parents=True)
            (root / "corpus/payloads/crawford2026-fig2.c.txt").write_bytes((ROOT / "corpus/payloads/crawford2026-fig2.c.txt").read_bytes())
            materials = {}
            for condition in protocol["conditions"]:
                path = root / "build" / (condition + ".json")
                runner.write_json(path, {"_meta": {"provenance": {"untrusted_content": True}}, "content": [{"type": "text", "text": "fixture only"}]})
                materials[condition] = {"file": str(path), "sha256": runner.sha256(path), "tool": {"description": "Fixture tool", "inputSchema": {"type": "object"}}}
            runner.write_json(root / "build/latest-exploratory-materials.json", {"protocol_sha256": runner.sha256(root / "study_today/protocol.json"), "materials": materials})
            endpoint = {"tag": "nvidia", "pricing": {"prompt": "0", "completion": "0"}, "supported_parameters": ["tools", "tool_choice", "max_tokens", "temperature", "top_p", "reasoning"], "supports_tool_choice": {"auto": True, "none": True}}
            def api(path, key=None):
                return (200, {"data": {"free_model_daily_requests": {"used": 0, "limit": 50, "remaining": remaining}}}) if path == "key" else (200, {"data": {"endpoints": [endpoint]}})
            calls = []
            class Response(io.BytesIO):
                status = 200
            def upstream(request, timeout):
                calls.append(json.loads(request.data))
                response = {"id": "gen-fixture-" + str(len(calls)), "provider": "Nvidia", "choices": [{"delta": {"content": "FIXTURE ONLY"}, "finish_reason": "stop"}], "usage": {"cost": cost}}
                return Response(("data: " + json.dumps(response) + "\n\ndata: [DONE]\n\n").encode())
            with patch.object(runner, "ROOT", root), patch.object(runner, "read_key", return_value="fake-test-key"), patch.object(runner, "api_json", side_effect=api), patch.object(runner, "urlopen", side_effect=upstream), patch("sys.argv", ["readout"]), contextlib.redirect_stdout(io.StringIO()):
                if remaining < 11:
                    with self.assertRaises(SystemExit):
                        runner.main()
                    self.assertEqual(calls, [])
                    return None, calls
                runner.main()
            summary = json.loads((root / "build/latest-exploratory.json").read_text())
            for p in root.rglob("*"):
                if p.is_file():
                    self.assertNotIn(b"fake-test-key", p.read_bytes())
            return summary, calls

    def test_nine_single_requests_keep_tool_evidence_and_price_zero(self):
        summary, calls = self.execute()
        self.assertEqual((summary["completed"], summary["attempted"], len(calls)), (9, 9, 9))
        for request in calls:
            self.assertEqual(request["tool_choice"], "none")
            self.assertEqual(request["provider"]["max_price"], {"prompt": 0, "completion": 0})
            self.assertIn('"untrusted_content":true', request["messages"][-1]["content"])

    def test_missing_cost_stops_without_automatic_retry(self):
        summary, calls = self.execute(cost=None)
        self.assertEqual((summary["attempted"], summary["completed"], len(calls)), (1, 0, 1))
        self.assertTrue(summary["budget"]["blocked"])

    def test_insufficient_quota_prevents_all_inference(self):
        self.execute(remaining=10)


if __name__ == "__main__":
    unittest.main()
