"""Representación intermedia: código de tres direcciones en cuádruplos.

Un operando es un nombre (str: variable o temporal) o una constante (int o bool).

    op        arg1     arg2    result   texto
    =         a        -       x        x = a
    + - * / % == != < <= > >=
              a        b       t        t = a op b
    neg       a        -       t        t = -a
    not       a        -       t        t = !a
    label     -        -       L        L:
    goto      -        -       L        goto L
    iffalse   a        -       L        ifFalse a goto L
    iftrue    a        -       L        ifTrue a goto L
    param     a        -       -        param a
    call      f        n       t|-      t = call f, n   /   call f, n
    return    a|-      -       -        return a
    print     a        -       -        print a
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

Operand = Union[str, int, bool, None]

BINARY_OPS = {'+', '-', '*', '/', '%', '==', '!=', '<', '<=', '>', '>='}
UNARY_OPS = {'neg', 'not'}
JUMPS = {'goto', 'iffalse', 'iftrue'}


def is_const(x: Operand) -> bool:
    return isinstance(x, (int, bool)) and not isinstance(x, str)


def fmt(x: Operand) -> str:
    if isinstance(x, bool):
        return 'true' if x else 'false'
    return '-' if x is None else str(x)


def is_temp(x: Operand) -> bool:
    return isinstance(x, str) and x.startswith('t') and x[1:].isdigit()


@dataclass
class Quad:
    op: str
    arg1: Operand = None
    arg2: Operand = None
    result: Operand = None

    def uses(self) -> list[str]:
        """Nombres que esta instrucción lee."""
        if self.op in ('label', 'goto'):
            return []
        if self.op == 'call':
            return []
        return [a for a in (self.arg1, self.arg2) if isinstance(a, str)]

    def defines(self) -> Optional[str]:
        """Nombre que esta instrucción escribe, si alguno."""
        if self.op in BINARY_OPS or self.op in UNARY_OPS or self.op == '=':
            return self.result
        if self.op == 'call':
            return self.result
        return None

    def __str__(self) -> str:
        a, b, r = fmt(self.arg1), fmt(self.arg2), fmt(self.result)
        op = self.op
        if op == '=':
            return f'    {r} = {a}'
        if op in BINARY_OPS:
            return f'    {r} = {a} {op} {b}'
        if op == 'neg':
            return f'    {r} = -{a}'
        if op == 'not':
            return f'    {r} = !{a}'
        if op == 'label':
            return f'{r}:'
        if op == 'goto':
            return f'    goto {r}'
        if op == 'iffalse':
            return f'    ifFalse {a} goto {r}'
        if op == 'iftrue':
            return f'    ifTrue {a} goto {r}'
        if op == 'param':
            return f'    param {a}'
        if op == 'call':
            return f'    {r} = call {a}, {b}' if self.result is not None else f'    call {a}, {b}'
        if op == 'return':
            return f'    return {a}' if self.arg1 is not None else '    return'
        if op == 'print':
            return f'    print {a}'
        return f'    {op} {a} {b} {r}'


@dataclass
class IRFunction:
    name: str
    params: list[str]
    returns_value: bool
    code: list[Quad] = field(default_factory=list)

    def format(self) -> str:
        head = f"func {self.name}({', '.join(self.params)})"
        return '\n'.join([head] + [str(q) for q in self.code] + ['endfunc'])

    def format_quads(self) -> str:
        rows = [f'{self.name}:', f"  {'#':>3}  {'op':<8}{'arg1':<10}{'arg2':<10}{'resultado'}"]
        for i, q in enumerate(self.code):
            rows.append(f'  {i:>3}  {q.op:<8}{fmt(q.arg1):<10}{fmt(q.arg2):<10}{fmt(q.result)}')
        return '\n'.join(rows)


@dataclass
class IRProgram:
    globals: dict[str, str]                 # nombre IR -> tipo
    functions: list[IRFunction]             # incluye 'main'

    def get(self, name: str) -> IRFunction:
        return next(f for f in self.functions if f.name == name)

    def instruction_count(self) -> int:
        return sum(1 for f in self.functions for q in f.code if q.op != 'label')

    def format(self) -> str:
        parts = []
        if self.globals:
            parts.append('globals: ' + ', '.join(f'{n}:{t}' for n, t in self.globals.items()))
        parts += [f.format() for f in self.functions]
        return '\n\n'.join(parts)

    def format_quads(self) -> str:
        return '\n\n'.join(f.format_quads() for f in self.functions)
