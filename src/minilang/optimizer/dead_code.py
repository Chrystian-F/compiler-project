"""Eliminación de código muerto.

1. Bloques inalcanzables: se construye el grafo de flujo y se eliminan los
   bloques a los que no se llega desde la entrada (p. ej. el código tras un
   `goto` o la rama de un if con condición constante falsa).
2. Saltos redundantes: `goto L` o `ifFalse x goto L` seguidos inmediatamente
   de `L:` no cambian el flujo.
3. Temporales muertos: una instrucción que sólo calcula un temporal que nadie
   lee se elimina. Una llamada nunca se elimina (puede imprimir o modificar
   globales); sólo se descarta su resultado.
4. Etiquetas que ya ningún salto usa.

Por qué preserva el comportamiento: lo eliminado no se ejecuta (1), no altera
el flujo (2, 4) o no tiene efecto observable (3): calcular un temporal que nadie
lee no imprime ni modifica variables. Las divisiones/módulos con divisor no
constante se conservan aunque su resultado no se use, para no ocultar una
posible división entre cero.
"""
from __future__ import annotations

from ..ir.tac import BINARY_OPS, JUMPS, UNARY_OPS, Quad, is_const, is_temp
from .basic_blocks import join_blocks, split_blocks


def remove_unreachable(code: list[Quad]) -> tuple[list[Quad], int]:
    if not code:
        return code, 0
    blocks = split_blocks(code)
    seen, stack = set(), [0]
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.add(i)
        stack.extend(blocks[i].succ)
    kept = [b for b in blocks if b.index in seen]
    removed = sum(len(b.code) for b in blocks if b.index not in seen)
    return join_blocks(kept), removed


def remove_redundant_jumps(code: list[Quad]) -> tuple[list[Quad], int]:
    out, changes = [], 0
    for i, q in enumerate(code):
        nxt = code[i + 1] if i + 1 < len(code) else None
        if q.op in ('goto', 'iffalse', 'iftrue') and nxt is not None and nxt.op == 'label' and nxt.result == q.result:
            changes += 1
            continue
        out.append(q)
    return out, changes


def _removable(q: Quad) -> bool:
    if q.op in ('/', '%'):
        return is_const(q.arg2) and q.arg2 != 0
    return q.op in BINARY_OPS or q.op in UNARY_OPS or q.op == '='


def remove_dead_temps(code: list[Quad]) -> tuple[list[Quad], int]:
    used = {u for q in code for u in q.uses()}
    out, changes = [], 0
    for q in code:
        d = q.defines()
        if d is not None and is_temp(d) and d not in used:
            if q.op == 'call':
                out.append(Quad('call', q.arg1, q.arg2, None))
                changes += 1
                continue
            if _removable(q):
                changes += 1
                continue
        out.append(q)
    return out, changes


def remove_unused_labels(code: list[Quad]) -> tuple[list[Quad], int]:
    targets = {q.result for q in code if q.op in JUMPS}
    out = [q for q in code if not (q.op == 'label' and q.result not in targets)]
    return out, len(code) - len(out)
