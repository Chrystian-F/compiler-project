"""Semántica de los operadores de MiniLang, compartida por el optimizador
(plegado de constantes) y la máquina virtual. Al usar exactamente la misma
función en compilación y en ejecución, el plegado no puede cambiar el resultado.

División y módulo truncan hacia cero (como C y Java): -7 / 2 = -3, -7 % 2 = -1.
"""
from __future__ import annotations


def int_div(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def int_mod(a: int, b: int) -> int:
    return a - b * int_div(a, b)


def eval_binary(op: str, a, b):
    """Evalúa a op b. La división entre cero la decide quien llama."""
    if op == '+':
        return a + b
    if op == '-':
        return a - b
    if op == '*':
        return a * b
    if op == '/':
        return int_div(a, b)
    if op == '%':
        return int_mod(a, b)
    if op == '==':
        return a == b
    if op == '!=':
        return a != b
    if op == '<':
        return a < b
    if op == '<=':
        return a <= b
    if op == '>':
        return a > b
    if op == '>=':
        return a >= b
    raise ValueError(f'operador desconocido {op}')


def eval_unary(op: str, a):
    if op == 'neg':
        return -a
    if op == 'not':
        return not a
    raise ValueError(f'operador desconocido {op}')


def format_value(v) -> str:
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return str(v)
