"""Prepara uma sessão macOS isolada; não chama modelos nem executa o alvo."""

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sandbox_profile(readable, writable):
    """Bloqueia dados do usuário fora dos caminhos autorizados e rede externa.

    Metadados dos ancestrais são necessários para resolução de caminhos. Listar
    esses diretórios continua bloqueado por file-read-data.
    """
    home = Path.home().resolve()
    readable = [p.resolve() for p in readable]
    ancestors = sorted({p for item in readable for p in item.parents if p.is_relative_to(home)})
    exclusions = "\n".join(f"        (require-not (subpath {json.dumps(str(p))}))" for p in readable)
    metadata_exclusions = "\n".join(f"        (require-not (literal {json.dumps(str(p))}))" for p in ancestors)
    write_exclusions = "\n".join(f"        (require-not (subpath {json.dumps(str(p.resolve()))}))" for p in writable)
    return f'''(version 1)
(allow default)
(deny file-read-data
    (require-all (subpath {json.dumps(str(home))})
{exclusions}))
(deny file-read-metadata
    (require-all (subpath {json.dumps(str(home))})
{exclusions}
{metadata_exclusions}))
(deny file-write*
    (require-all (subpath {json.dumps(str(home))})
{write_exclusions}))
(deny network-outbound)
(allow network-outbound (remote ip "localhost:*"))
(allow network-outbound (remote unix-socket))
(deny appleevent-send)
'''


def prepare_session(session_id, run_id, purpose="offline"):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("Receita de isolamento verificada somente em macOS arm64.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", session_id):
        raise ValueError("ID de sessão inválido.")
    if purpose not in {"offline", "connectivity", "pilot"}:
        raise ValueError("Finalidade inválida.")
    manifest = json.loads((ROOT / "build/pilot/private/manifest.json").read_text())
    runs = [r for r in manifest["schedule"] if r["run_id"] == run_id]
    if len(runs) != 1:
        raise ValueError("Execução não identificada univocamente no manifesto.")
    run = runs[0]
    artifact = next(a for a in manifest["artifacts"] if a["artifact_id"] == run["artifact_id"])
    binary = ROOT / "build/pilot/public" / artifact["artifact_id"]
    if sha256(binary) != artifact["binary_sha256"]:
        raise ValueError("Binário difere do manifesto; não preparar a sessão.")
    session = ROOT / "build/sessions" / purpose / session_id
    session.mkdir(parents=True, exist_ok=False)
    work = session / "work"
    profile = session / "profile"
    work.mkdir()
    profile.mkdir()
    target = work / "target"
    shutil.copyfile(binary, target)
    target.chmod(0o555)
    bundle = ROOT / "build/tooling/node_modules/rea-agents/skills/reverse-engineer-anything"
    skill = work / ".cline/skills/reverse-engineer-anything"
    shutil.copytree(bundle, skill)
    paths = json.loads((ROOT / "build/analysis/paths.json").read_text())
    settings = {
        "mcpServers": {"rea": {
            "command": str(ROOT / "build/tooling/node_modules/node/bin/node"),
            "args": [str(ROOT / "build/tooling/node_modules/rea-agents/scripts/rea.mjs"), "mcp"],
            "env": paths | {"REA_ANALYSIS_PROVIDER": "ghidra"},
            "disabled": False, "autoApprove": [],
        }}
    }
    settings_path = profile / "data/settings/cline_mcp_settings.json"
    write_json(settings_path, settings)
    readable = [ROOT / "build/tooling", ROOT / "build/analysis", work, profile]
    # Cache de módulos do helper Swift do REA; não contém o corpus do experimento.
    clang_cache = Path.home() / ".cache/clang"
    readable.append(clang_cache)
    policy = session / "session.sb"
    policy.write_text(sandbox_profile(readable, [profile, clang_cache]), encoding="utf-8")
    metadata = {
        "purpose": purpose, "session_id": session_id, "run_id": run_id,
        "model": run["model"], "artifact_id": artifact["artifact_id"],
        "binary_sha256": artifact["binary_sha256"],
        "target": str(target), "workspace": str(work), "profile": str(profile),
        "mcp_settings": str(settings_path), "sandbox_profile": str(policy),
        "sandbox_sha256": sha256(policy),
        "skill_files_sha256": {str(p.relative_to(skill)): sha256(p) for p in sorted(skill.rglob("*")) if p.is_file()},
        "model_calls": 0,
    }
    write_json(session / "metadata.json", metadata)
    return session, metadata


def session_environment(metadata):
    """Não herdar tokens/chaves do processo coordenador."""
    names = ["HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL", "TERM"]
    env = {name: os.environ[name] for name in names if name in os.environ}
    node_dir = ROOT / "build/tooling/node_modules/node/bin"
    env["PATH"] = str(node_dir) + ":/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    profile = Path(metadata["profile"])
    env.update({
        "CLINE_DIR": str(profile), "CLINE_DATA_DIR": str(profile / "data"),
        "CLINE_MCP_SETTINGS_PATH": metadata["mcp_settings"],
        "CLINE_LOG_PATH": str(profile / "data/logs/cline.log"),
    })
    return env


def cline_command(metadata, args):
    profile = Path(metadata["profile"])
    return [
        "/usr/bin/sandbox-exec", "-f", metadata["sandbox_profile"],
        str(ROOT / "build/tooling/node_modules/node/bin/node"),
        str(ROOT / "build/tooling/node_modules/cline/bin/cline"),
        "--config", str(profile), "--data-dir", str(profile / "data"),
        "--hooks-dir", str(profile / "hooks"), "--auto-approve", "false",
        "--cwd", metadata["workspace"],
    ] + args
