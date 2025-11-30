"""
Runner de tests automático
CompraRata MLOps - Día 9
"""

import subprocess
import sys


def run_tests():
    print("=" * 70)
    print("EJECUTANDO TESTS AUTOMÁTICOS")
    print("=" * 70)

    # Ejecutar pytest con cobertura
    result = subprocess.run(
        [
            "python",
            "-m",
            "pytest",
            "tests/",
            "-v",
            "--cov=src/comprarata_mlops",
            "--cov-report=term-missing",
            "--cov-report=html",
            "--cov-report=json",
        ]
    )

    return result.returncode


if __name__ == "__main__":
    exit_code = run_tests()
    sys.exit(exit_code)
