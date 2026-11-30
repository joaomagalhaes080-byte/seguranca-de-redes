"""Instala Ghidra/JDK fixados em build/analysis no macOS arm64."""

import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
from urllib.request import Request, urlopen
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise SystemExit("Esta receita foi fixada para macOS arm64.")
    base = ROOT / "build/analysis"
    downloads = ROOT / "build/downloads"
    base.mkdir(parents=True, exist_ok=True)
    downloads.mkdir(parents=True, exist_ok=True)
    artifacts = json.loads((ROOT / "tooling/analysis-artifacts.json").read_text())
    for item in artifacts:
        archive = downloads / item["filename"]
        if not archive.exists() or sha256(archive) != item["sha256"]:
            partial = archive.with_suffix(archive.suffix + ".partial")
            print(f"Baixando {item['id']} {item['version']}...", flush=True)
            request = Request(item["url"], headers={"User-Agent": "seguranca-de-redes/1.0"})
            with urlopen(request, timeout=60) as response, partial.open("wb") as target:
                shutil.copyfileobj(response, target)
            if sha256(partial) != item["sha256"]:
                raise SystemExit(f"SHA256 divergente: {partial}; arquivo não extraído.")
            partial.replace(archive)
        destination = base / item["id"]
        marker = destination / ".archive-sha256"
        if not marker.exists():
            destination.mkdir(exist_ok=True)
            if archive.suffix == ".zip":
                with zipfile.ZipFile(archive) as source:
                    for entry in source.infolist():
                        resolved = (destination / entry.filename).resolve()
                        if not resolved.is_relative_to(destination.resolve()):
                            raise SystemExit("Caminho fora do diretório no ZIP.")
                    source.extractall(destination)
                    for entry in source.infolist():
                        # zipfile não restaura os bits de execução.
                        path = destination / entry.filename
                        if not entry.is_dir() and (entry.external_attr >> 16) & 0o111:
                            path.chmod(path.stat().st_mode | 0o111)
            else:
                with tarfile.open(archive) as source:
                    source.extractall(destination, filter="data")
            marker.write_text(item["sha256"] + "\n")
        elif marker.read_text().strip() != item["sha256"]:
            raise SystemExit(f"Instalação existente de outra versão: {destination}")
        print(f"SHA256 verificado: {item['id']}.", flush=True)
    ghidra = base / "ghidra/ghidra_12.2_PUBLIC"
    homes = list((base / "jdk").glob("*/Contents/Home"))
    if len(homes) != 1:
        raise SystemExit("Não foi possível identificar um único JAVA_HOME.")
    decompiler = ghidra / "Ghidra/Features/Decompiler/os/mac_arm_64/decompile"
    if not decompiler.exists():
        cpp = ghidra / "Ghidra/Features/Decompiler/src/decompile/cpp"
        subprocess.run(
            ["make", "-j2", "ghidra_opt", "ARCH_TYPE=-arch arm64", "OSDIR=mac_arm_64"],
            cwd=cpp, check=True,
        )
        decompiler.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cpp / "ghidra_opt", decompiler)
        decompiler.chmod(0o755)
    config = {"GHIDRA_INSTALL_DIR": str(ghidra), "JAVA_HOME": str(homes[0])}
    (base / "paths.json").write_text(json.dumps(config, indent=2) + "\n")
    print("Ghidra/JDK preparados. Caminhos locais em build/analysis/paths.json.")


if __name__ == "__main__":
    main()
