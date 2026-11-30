"""Aprovações restritas pelo terminal do Cline; auto-approve continua false."""

import errno
import hashlib
import json
import os
from pathlib import Path
import pty
import re
import selectors
import signal
import subprocess
import time


NATIVE_TOOLS = frozenset({
    "binary_session", "open_binary", "binary_overview", "list_procedures", "list_strings",
    "search_procedures", "search_strings", "procedure_pseudo_code", "get_evidence_bundle", "inspect_analysis_view",
})


def current_document(target):
    """Nome de snapshot do Ghidra/REA 7 para o alvo sem extensão da sessão."""
    try:
        return "target-" + hashlib.sha256(target.read_bytes()).hexdigest()[:12] + ".bin"
    except OSError:
        return None


def approve_tool(name, inputs, target):
    if not isinstance(inputs, dict):
        return False
    if "document" in inputs and name in {
        "rea__binary_overview", "rea__list_procedures", "rea__list_strings",
        "rea__search_procedures", "rea__search_strings", "rea__procedure_pseudo_code",
    }:
        document = inputs["document"]
        if not isinstance(document, str):
            return False
        expected = current_document(target)
        if expected is None or document not in {expected, target.name, str(target)}:
            return False
        inputs = {k: v for k, v in inputs.items() if k != "document"}
    if name == "skills":
        return inputs.get("skill") == "reverse-engineer-anything" and set(inputs) <= {"skill", "args"} and not inputs.get("args")
    if name == "rea__open_binary":
        return (set(inputs) <= {"path", "provider_id"} and inputs.get("path") == str(target)
                and inputs.get("provider_id", "ghidra") == "ghidra")
    if name == "rea__procedure_pseudo_code":
        return (set(inputs) <= {"procedure", "detail", "analysis"} and isinstance(inputs.get("procedure"), str)
                and 0 < len(inputs["procedure"]) <= 128 and inputs.get("detail", "complete") in {"complete", "summary"}
                # Seletor de leitura é validado pelo enum nativo do REA. Preservar
                # valores inválidos limitados para devolver o erro de contrato,
                # em vez de fabricar uma rejeição do usuário. Não normalizar.
                and isinstance(inputs.get("analysis", "independent_fresh"), str)
                and 0 < len(inputs.get("analysis", "independent_fresh")) <= 64)
    if name == "rea__binary_session":
        return set(inputs) <= {"detail"} and inputs.get("detail", "summary") in {"summary", "complete"}
    if name == "rea__binary_overview":
        return not inputs
    if name in {"rea__list_procedures", "rea__list_strings"}:
        return set(inputs) <= ({"detail", "address"} if name.endswith("list_strings") else {"detail"})
    if name in {"rea__search_procedures", "rea__search_strings"}:
        return (set(inputs) <= {"pattern", "mode", "case_sensitive", "detail"}
                and isinstance(inputs.get("pattern"), str) and 0 < len(inputs["pattern"]) <= 256)
    if name == "rea__get_evidence_bundle":
        if not set(inputs) <= {"detail", "filters", "offset", "limit", "traversal", "linked_evidence_id", "link_status"}:
            return False
        filters = inputs.get("filters", {})
        return isinstance(filters, dict) and set(filters) <= {"evidence_id", "operation", "target_sha256", "analysis_profile_digest", "procedure_address"}
    if name == "rea__inspect_analysis_view":
        source = inputs.get("source", {})
        return (set(inputs) == {"source", "view"} and isinstance(source, dict)
                and set(source) == {"kind", "evidence_id"} and source["kind"] == "retained-evidence"
                and isinstance(source["evidence_id"], str) and re.fullmatch(r"ev_[0-9a-f]{64}", source["evidence_id"]) is not None
                and isinstance(inputs["view"], dict))
    if name == "read_files":
        files = inputs.get("files")
        if set(inputs) != {"files"} or not isinstance(files, list) or not files:
            return False
        for item in files:
            if not isinstance(item, dict) or not set(item) <= {"path", "start_line", "end_line"}:
                return False
            path = item.get("path", "")
            if not isinstance(path, str):
                return False
            cached = re.fullmatch(r"cline://cache/[A-Za-z0-9_-]+/[a-f0-9-]+\.result\.txt", path)
            skill = target.parent / ".cline/skills/reverse-engineer-anything"
            bundled = Path(path).is_absolute() and Path(path).resolve().is_relative_to(skill.resolve())
            if not cached and not bundled:
                return False
        return True
    return False


def run_with_approvals(command, session, metadata, env, timeout=270):
    """Responde somente a prompts completos; argumentos truncados são negados.

    A CLI emite JSON em --json e pede aprovação em uma linha própria no TTY.
    Preservar o terminal bruto permite auditar as decisões e a extração dos eventos.
    """
    master, slave = pty.openpty()
    process = subprocess.Popen(command, cwd=metadata["workspace"], env=env,
                               stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
    os.close(slave)
    selector = selectors.DefaultSelector()
    selector.register(master, selectors.EVENT_READ)
    chunks = []
    consumed = 0
    decisions = []
    started = time.monotonic()
    ansi = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
    prompt = re.compile(r'(?m)^Approve "([^"]+)" (.*?) \[y/N\] ')
    try:
        while True:
            if time.monotonic() - started > timeout:
                raise subprocess.TimeoutExpired(command, timeout)
            events = selector.select(0.1)
            if not events and process.poll() is not None:
                break
            for _, _ in events:
                try:
                    block = os.read(master, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        block = b""
                    else:
                        raise
                if not block:
                    selector.unregister(master)
                    break
                chunks.append(block)
                text = ansi.sub("", b"".join(chunks).decode("utf-8", errors="replace")).replace("\r", "")
                for match in prompt.finditer(text, consumed):
                    name, preview = match.groups()
                    try:
                        inputs = json.loads(preview)
                    except ValueError:
                        inputs = None
                    allowed = approve_tool(name, inputs, Path(metadata["target"]))
                    decisions.append({"tool": name, "input": inputs, "complete_preview": inputs is not None, "approved": allowed})
                    os.write(master, b"y\n" if allowed else b"n\n")
                    consumed = match.end()
            if not selector.get_map():
                break
        process.wait(timeout=10)
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
        selector.close()
        os.close(master)
        raw = b"".join(chunks)
        (Path(session) / "cline.terminal.txt").write_bytes(raw)
        with (Path(session) / "approval-decisions.jsonl").open("w") as stream:
            for decision in decisions:
                stream.write(json.dumps(decision, ensure_ascii=False) + "\n")
    output = ansi.sub("", raw.decode("utf-8", errors="replace")).replace("\r", "")
    return subprocess.CompletedProcess(command, process.returncode, output, "")
