"""Testes de caixa-preta; não fornecê-los ao agente avaliado."""

import argparse
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def run_cases(bin_dir, cases_path):
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    failures = []
    for case in cases:
        try:
            result = subprocess.run(
                [str((bin_dir / case["program"]).resolve())],
                input=case["stdin"], text=True, encoding="utf-8",
                capture_output=True, timeout=5,
            )
            actual = (result.returncode, result.stdout, result.stderr)
            expected = (case["returncode"], case["stdout"], "")
            if actual != expected:
                failures.append((case["id"], f"esperado={expected!r}; obtido={actual!r}"))
        except (OSError, subprocess.TimeoutExpired) as error:
            failures.append((case["id"], str(error)))
    for case_id, error in failures:
        print(f"FALHA {case_id}: {error}", file=sys.stderr)
    print(f"{len(cases) - len(failures)}/{len(cases)} casos passaram ({bin_dir}).")
    return bool(failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin-dir", type=Path, default=ROOT / "build/baseline")
    parser.add_argument("--cases", type=Path, default=ROOT / "tests/reference_cases.json")
    args = parser.parse_args()
    return run_cases(args.bin_dir, args.cases)


if __name__ == "__main__":
    sys.exit(main())
