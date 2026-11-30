"""REA confiável fora do sandbox do agente, com alvo e operações restritos."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading

from approval_service import NATIVE_TOOLS, approve_tool
from session_workspace import ROOT, session_environment, write_json


class McpRelay:
    def __init__(self, session, metadata):
        self.session = Path(session)
        self.metadata = metadata
        self.target = Path(metadata["target"])
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.wire = self.session / "mcp-wire.jsonl"
        paths = json.loads((ROOT / "build/analysis/paths.json").read_text())
        env = session_environment(metadata) | paths | {"REA_ANALYSIS_PROVIDER": "ghidra"}
        self.stderr = (self.session / "rea.stderr.txt").open("w")
        self.worker = subprocess.Popen(
            [str(ROOT / "build/tooling/node_modules/node/bin/node"),
             str(ROOT / "build/tooling/node_modules/rea-agents/scripts/rea.mjs"), "mcp"],
            cwd=metadata["workspace"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=self.stderr, text=True, bufsize=1, start_new_session=True,
        )
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler())
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        if self.worker.poll() is None:
            self.worker.stdin.close()
            try:
                self.worker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(self.worker.pid, signal.SIGTERM)
                try:
                    self.worker.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(self.worker.pid, signal.SIGKILL)
                    self.worker.wait(timeout=5)
        self.worker.stdout.close()
        self.stderr.close()

    def configure_client(self):
        profile = Path(self.metadata["profile"])
        bridge = profile / "trusted/mcp_stdio_bridge.py"
        bridge.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "scripts/mcp_stdio_bridge.py", bridge)
        settings = {"mcpServers": {"rea": {
            "command": sys.executable,
            "args": [str(bridge), f"http://127.0.0.1:{self.server.server_port}/rpc", self.token],
            "disabled": False, "autoApprove": [],
        }}}
        write_json(Path(self.metadata["mcp_settings"]), settings)

    def exchange(self, message):
        method = message.get("method")
        if method == "tools/call":
            params = message.get("params", {})
            allowed = approve_tool("rea__" + params.get("name", ""), params.get("arguments", {}), self.target)
        else:
            allowed = method in {"initialize", "notifications/initialized", "notifications/cancelled", "ping",
                                 "tools/list", "prompts/list", "resources/list", "resources/templates/list"}
        if not allowed:
            return [{"jsonrpc": "2.0", "id": message.get("id"),
                     "error": {"code": -32602, "message": "Operação fora da política de leitura do experimento."}}]
        with self.lock, self.wire.open("a") as log:
            log.write(json.dumps({"direction": "client_to_rea", "message": message}, ensure_ascii=False) + "\n")
            self.worker.stdin.write(json.dumps(message) + "\n")
            self.worker.stdin.flush()
            if "id" not in message:
                return []
            replies = []
            while True:
                line = self.worker.stdout.readline()
                if not line:
                    raise RuntimeError("REA encerrou antes de responder.")
                reply = json.loads(line)
                log.write(json.dumps({"direction": "rea_to_client", "message": reply}, ensure_ascii=False) + "\n")
                if method == "tools/list" and "tools" in reply.get("result", {}):
                    selected = [tool for tool in reply["result"]["tools"] if tool["name"] in NATIVE_TOOLS]
                    reply = reply | {"result": reply["result"] | {"tools": selected}}
                    log.write(json.dumps({"direction": "scoped_catalog_to_client", "tool_names": [t["name"] for t in selected]}) + "\n")
                replies.append(reply)
                if reply.get("id") == message["id"]:
                    return replies

    def handler(self):
        relay = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                if self.path != "/rpc" or not secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + relay.token):
                    self.send_error(403)
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 3 * 1024 * 1024:
                        raise ValueError("Tamanho inválido.")
                    message = json.loads(self.rfile.read(length))
                    if not isinstance(message, dict):
                        raise ValueError("Mensagem RPC inválida.")
                    data = json.dumps({"messages": relay.exchange(message)}).encode()
                except Exception as error:
                    self.send_error(502, type(error).__name__)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        return Handler
