"""Plegado de constantes y simplificaciones algebraicas.

- t = c1 op c2       ->  t = valor           (evaluado con semantics_ops, igual que la VM)
- t = -c / t = !c    ->  t = valor
- t = x + 0, 0 + x, x - 0, x * 1, 1 * x  ->  t = x
- t = x * 0, 0 * x   ->  t = 0
- ifFalse c goto L   ->  goto L  si c es false;  se elimina si c es true (y al revés para ifTrue)

No se pliega una división o módulo entre la constante 0: esa instrucción se
deja intacta para que el error ocurra en ejecución, como en el programa original.
"""
from __future__ import annotations

from ..ir.tac import BINARY_OPS, UNARY_OPS, Quad, is_const
from ..semantics_ops import eval_binary, eval_unary


def _is_int(x, value: int) -> bool:
    return is_const(x) and not isinstance(x, bool) and x == value


def fold(code: list[Quad]) -> tuple[list[Quad], int]:
    out: list[Quad] = []
    changes = 0
    for q in code:
        op, a, b, r = q.op, q.arg1, q.arg2, q.result
        if op in BINARY_OPS and is_const(a) and is_const(b):
            if op in ('/', '%') and b == 0:
                out.append(q)
                continue
            out.append(Quad('=', eval_binary(op, a, b), None, r))
            changes += 1
        elif op in UNARY_OPS and is_const(a):
            out.append(Quad('=', eval_unary(op, a), None, r))
            changes += 1
        elif op == '+' and _is_int(b, 0) or op == '-' and _is_int(b, 0) or op == '*' and _is_int(b, 1):
            out.append(Quad('=', a, None, r))
            changes += 1
        elif op == '+' and _is_int(a, 0) or op == '*' and _is_int(a, 1):
            out.append(Quad('=', b, None, r))
            changes += 1
        elif op == '*' and (_is_int(a, 0) or _is_int(b, 0)):
            out.append(Quad('=', 0, None, r))
            changes += 1
        elif op in ('iffalse', 'iftrue') and is_const(a):
            jumps = (a is False) if op == 'iffalse' else (a is True)
            if jumps:
                out.append(Quad('goto', None, None, r))
            changes += 1
        else:
            out.append(q)
    return out, changes
