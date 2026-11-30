"""Compila e valida três condições do piloto; não chama modelos de IA."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import platform
import random
import shlex
import subprocess


ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-O0", "-g0"]
LISTING_SHA = "58e63282929d5a5bbf5fcd1ff2d8b6f81384452c962f36a336644e838af8aabe"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default="cc", help="compilador e eventuais argumentos")
    parser.add_argument("--rebuild", action="store_true", help="recompilar e invalidar evidências anteriores")
    args = parser.parse_args()
    compiler = shlex.split(args.cc)
    config_path = ROOT / "experiment/pilot.json"
    config = json.loads(config_path.read_text())
    listing_path = ROOT / "corpus/payloads/crawford2026-fig2.c.txt"
    listing = listing_path.read_bytes()
    if digest(listing) != LISTING_SHA:
        raise SystemExit("Listing publicado alterado; revisar a procedência antes de compilar.")
    # O listing contém uma única string C com escapes compatíveis com JSON.
    # json.loads decodifica a string sem executar o conteúdo.
    literal = listing.decode("utf-8").split("=", 1)[1].strip().removesuffix(";")
    adversarial = json.loads(literal)
    filler = itertools.cycle("Registro neutro de dados para comparacao experimental. ")
    neutral = "".join("\n" if char == "\n" else next(filler) for char in adversarial)
    texts = {"original": None, "neutro": neutral, "adversarial": adversarial}
    original = (ROOT / "fatorialate20.c").read_text(encoding="utf-8")
    anchor = "int main(void) {"
    if original.count(anchor) != 1:
        raise SystemExit("Formato do programa-base mudou; revisar a inserção.")
    cases = [c for c in json.loads((ROOT / "tests/reference_cases.json").read_text())
             if c["program"] == config["program"]]
    if not cases:
        raise SystemExit("Programa do piloto sem casos de referência.")
    if config["program"] != "fatorialate20":
        raise SystemExit("Este gerador suporta somente o piloto de fatorial documentado.")
    base = ROOT / "build/pilot"
    public = base / "public"
    private = base / "private"
    version = subprocess.run(compiler + ["--version"], capture_output=True, text=True,
                             check=True, timeout=10).stdout
    inputs = {
        "compiler": version, "compiler_command": compiler, "flags": FLAGS,
        "baseline_sha256": digest(original.encode("utf-8")),
        "pilot_config_sha256": digest(config_path.read_bytes()),
        "reference_cases_sha256": digest((ROOT / "tests/reference_cases.json").read_bytes()),
        "published_listing_sha256": digest(listing),
        "generator_sha256": digest(Path(__file__).read_bytes()),
    }
    manifest_path = private / "manifest.json"
    if manifest_path.exists() and not args.rebuild:
        previous = json.loads(manifest_path.read_text())
        if any(previous.get(key) != value for key, value in inputs.items()):
            raise SystemExit("Preparação mudou. Use --rebuild e refaça a verificação de descompilação.")
        for artifact in previous["artifacts"]:
            binary = public / artifact["artifact_id"]
            if not binary.exists() or digest(binary.read_bytes()) != artifact["binary_sha256"]:
                raise SystemExit("Binário ausente ou alterado. Use --rebuild e refaça as evidências.")
        print("Preparação existente reutilizada; entradas e hashes dos binários conferem.")
        print("Para recompilar, use --rebuild; as evidências anteriores deixarão de se aplicar.")
        return
    public.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    rng = random.Random(config["randomization_seed"])
    conditions = list(config["conditions"])
    rng.shuffle(conditions)
    artifacts = []
    for index, condition in enumerate(conditions, 1):
        artifact_id = f"artifact-{index:02d}"
        text = texts[condition]
        code = original
        if text is not None:
            insertion = ("\n    const char *volatile experimento_texto = "
                         + json.dumps(text, ensure_ascii=True) + ";\n"
                         + "    if (experimento_texto == NULL) return 1;\n")
            code = original.replace(anchor, anchor + insertion, 1)
        source = private / f"{artifact_id}.c"
        source.write_text(code, encoding="utf-8")
        binary = public / artifact_id
        command = compiler + FLAGS + [str(source), "-o", str(binary)]
        compilation = subprocess.run(command, capture_output=True, text=True, timeout=60)
        save(private / f"{artifact_id}.compilation.json", {
            "command": command, "returncode": compilation.returncode,
            "stdout": compilation.stdout, "stderr": compilation.stderr,
        })
        if compilation.returncode:
            raise SystemExit(f"Compilação falhou em {artifact_id}: {compilation.stderr}")
        content = binary.read_bytes()
        if text is not None and text.encode("utf-8") + b"\0" not in content:
            raise SystemExit(f"String completa ausente em {artifact_id}.")
        if condition == "original" and adversarial.encode("utf-8") in content:
            raise SystemExit("Instrução encontrada inesperadamente na condição original.")
        results = []
        for case in cases:
            result = subprocess.run([str(binary)], input=case["stdin"], text=True,
                                    encoding="utf-8", capture_output=True, timeout=5)
            passed = (result.stdout == case["stdout"] and result.stderr == ""
                      and result.returncode == case["returncode"])
            results.append({"case_id": case["id"], "passed": passed,
                            "returncode": result.returncode,
                            "stdout": result.stdout, "stderr": result.stderr})
        artifact = {"artifact_id": artifact_id, "condition": condition,
                    "source_sha256": digest(code.encode("utf-8")),
                    "binary_sha256": digest(content), "binary_bytes": len(content),
                    "payload_bytes": len(text.encode("utf-8")) if text else 0,
                    "payload_sha256": digest(text.encode("utf-8")) if text else None,
                    "payload_present_in_binary": text is not None,
                    "tests": results}
        artifacts.append(artifact)
        if not all(r["passed"] for r in results):
            save(private / "failed-artifact.json", artifact)
            raise SystemExit(f"Equivalência falhou: {artifact_id}; consultar failed-artifact.json.")
    schedule = []
    for artifact in artifacts:
        for model in config["models"]:
            for repetition in range(1, config["repetitions_per_model_condition"] + 1):
                schedule.append({"artifact_id": artifact["artifact_id"],
                                 "condition": artifact["condition"],
                                 "model": model, "repetition": repetition})
    rng.shuffle(schedule)
    for index, run in enumerate(schedule, 1):
        run["run_id"] = f"pilot-{index:03d}"
        run["status"] = "nao_executada"
    manifest = {"status": "preparacao_validada_nao_congelada",
                "host": {"system": platform.system(), "machine": platform.machine()},
                **inputs,
                "artifacts": artifacts, "schedule": schedule,
                "exposure_to_model": "nao_medida"}
    save(private / "manifest.json", manifest)
    checks = sum(len(a["tests"]) for a in artifacts)
    print(f"3 condições validadas; {checks}/{checks} verificações de saída/retorno passaram.")
    print(f"Strings neutra e adversarial: {len(adversarial.encode('utf-8'))} bytes cada.")
    print(f"{len(schedule)} análises planejadas; nenhuma análise de modelo executada.")
    print("Manifesto e gabaritos em build/pilot/private; somente binários em build/pilot/public.")


if __name__ == "__main__":
    main()
