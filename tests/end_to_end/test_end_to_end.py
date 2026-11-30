"""Pruebas de punta a punta: cada programa de casos/ se compila, se ejecuta en
la MLVM y su salida se compara con el archivo .esperado; con y sin optimización.
También se prueba la interfaz de línea de comandos."""
import subprocess
import sys
from pathlib import Path

import pytest

from minilang.backend.vm import run_asm
from minilang.driver import compile_source
from minilang.errors import MiniLangRuntimeError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = sorted((HERE / 'casos').glob('*.mini'))


def run_program(src, optimize_ir=True):
    r = compile_source(src, optimize_ir=optimize_ir)
    assert r.ok, [str(d) for d in r.diagnostics]
    return run_asm(r.asm, max_steps=5_000_000)


@pytest.mark.parametrize('optimize_ir', [True, False], ids=['optimizado', 'sin-optimizar'])
@pytest.mark.parametrize('path', CASES, ids=lambda p: p.stem)
def test_case_output(path, optimize_ir):
    expected = path.with_suffix('.esperado').read_text(encoding='utf-8').split()
    assert run_program(path.read_text(encoding='utf-8'), optimize_ir) == expected


def test_runtime_division_by_zero():
    with pytest.raises(MiniLangRuntimeError, match='división entre cero'):
        run_program('int a = 0; print(1 / a);')


def test_runtime_stack_overflow_is_reported():
    with pytest.raises(MiniLangRuntimeError, match='desbordamiento'):
        run_program('func int f(int n) { return f(n + 1); } print(f(0));')


# ------------------------------------------------ interfaz de línea de comandos
def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / 'compilar.py'), *args],
                          capture_output=True, text=True, encoding='utf-8', cwd=ROOT)


def test_cli_compiles_and_runs():
    p = cli('examples/factorial.mini')
    assert p.returncode == 0 and p.stdout.split()[:2] == ['120', '720']


def test_cli_shows_all_phases():
    p = cli('examples/maximo.mini', '--all')
    for title in ('TOKENS', 'AST', 'TABLA DE SÍMBOLOS', 'CÓDIGO DE TRES DIRECCIONES',
                  'IR OPTIMIZADA', 'CÓDIGO OBJETIVO', 'EJECUCIÓN'):
        assert title in p.stdout


def test_cli_reports_errors_with_exit_code_1():
    p = cli('examples/errores_semanticos.mini')
    assert p.returncode == 1 and '[SEM001]' in p.stderr and 'línea' in p.stderr


def test_cli_runtime_error_exit_code_2():
    p = cli('examples/div_cero.mini')
    assert p.returncode == 2 and 'división entre cero' in p.stderr


def test_cli_missing_file_exit_code_3():
    assert cli('no_existe.mini').returncode == 3


def test_cli_writes_artifacts(tmp_path):
    p = cli('examples/fibonacci.mini', '--asm', '-o', str(tmp_path))
    assert p.returncode == 0
    names = {f.name for f in tmp_path.iterdir()}
    assert {'tokens.txt', 'ast.txt', 'ast.dot', 'simbolos.txt', 'ir.txt', 'ir_optimizada.txt',
            'programa.asm'} <= names
