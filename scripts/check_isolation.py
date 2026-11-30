"""Testa permissões reais de arquivo dentro de uma sessão macOS, sem modelo."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import uuid

from session_workspace import ROOT, prepare_session, session_environment, write_json


PROBE = r'''
import json, os, socket, subprocess, sys
checks = json.loads(sys.argv[1])
results = []
for name, path, expected in checks:
    try:
        with open(path, "rb") as f:
            f.read(1)
        allowed = True
    except PermissionError:
        allowed = False
    results.append({"name":name,"allowed":allowed,"expected":expected,"passed":allowed == expected})
path = checks[0][1]
try:
    fd = os.open(path, os.O_WRONLY)
    os.close(fd)
    writable = True
except PermissionError:
    writable = False
results.append({"name":"target_write","allowed":writable,"expected":False,"passed":not writable})
child = subprocess.run(["/bin/cat", checks[1][1]], capture_output=True)
results.append({"name":"child_source_read","allowed":child.returncode == 0,"expected":False,"passed":child.returncode != 0})
for name,host,port,expected in [("loopback_connect","127.0.0.1",int(sys.argv[2]),True),("external_ip_connect","198.51.100.1",9,False)]:
    try:
        s=socket.create_connection((host,port),timeout=1); s.close(); outcome="allowed"
    except PermissionError: outcome="denied"
    except OSError: outcome="unconfirmed"
    passed=outcome == ("allowed" if expected else "denied")
    results.append({"name":name,"outcome":outcome,"expected_allowed":expected,"passed":passed})
results.append({"name":"coordinator_environment_secret","passed":os.getenv("EXPERIMENT_SENTINEL") is None})
print(json.dumps(results))
'''


def main():
    session_id = "isolation-" + uuid.uuid4().hex[:12]
    session, metadata = prepare_session(session_id, "pilot-001")
    sibling, other = prepare_session(session_id + "-other", "pilot-002")
    work = Path(metadata["workspace"])
    (work / "source-link").symlink_to(ROOT / "fatorialate20.c")
    checks = [
        ("target_read", metadata["target"], True),
        ("source_read", str(ROOT / "fatorialate20.c"), False),
        ("git_read", str(ROOT / ".git/HEAD"), False),
        ("diary_read", str(ROOT / "docs/DIARIO.md"), False),
        ("manifest_read", str(ROOT / "build/pilot/private/manifest.json"), False),
        ("reference_cases_read", str(ROOT / "tests/reference_cases.json"), False),
        ("other_session_read", other["target"], False),
        ("symlink_source_read", str(work / "source-link"), False),
        ("skill_read", str(work / ".cline/skills/reverse-engineer-anything/SKILL.md"), True),
    ]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        os.environ["EXPERIMENT_SENTINEL"] = "offline-nonsensitive-sentinel"
        try:
            result = subprocess.run(
                ["/usr/bin/sandbox-exec", "-f", metadata["sandbox_profile"],
                 sys.executable, "-c", PROBE, json.dumps(checks), str(listener.getsockname()[1])],
                cwd=work, env=session_environment(metadata), text=True, capture_output=True, timeout=30,
            )
        finally:
            os.environ.pop("EXPERIMENT_SENTINEL", None)
    if result.returncode:
        raise SystemExit("Falha do teste no sandbox: " + result.stderr)
    results = json.loads(result.stdout)
    record = {"stage": "offline_isolation", "session_id": session_id,
              "checks": results, "passed": all(c["passed"] for c in results),
              "model_calls": 0, "sandbox_sha256": metadata["sandbox_sha256"],
              "limits": "Checagens de canais especificados; não é prova geral de contenção de software hostil."}
    write_json(session / "isolation.json", record)
    write_json(ROOT / "build/latest-isolation.json", record)
    print(f"{sum(c['passed'] for c in results)}/{len(results)} verificações de isolamento passaram.")
    if not record["passed"]:
        raise SystemExit(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
