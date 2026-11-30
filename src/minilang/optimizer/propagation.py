"""Propagación de constantes y de copias, local a cada bloque básico.

Recorre el bloque hacia adelante con un mapa  nombre -> valor  donde valor es
una constante o el nombre de otra variable. Después de `x = c` (o `x = y`),
cada lectura posterior de x dentro del bloque se reemplaza por c (o y),
mientras ni x ni y se vuelvan a escribir.

Por qué preserva el comportamiento: sólo se reemplaza una lectura de x por el
valor que x tiene con certeza en ese punto. Dentro de un bloque básico no hay
saltos de entrada, así que el único camino que llega a la lectura pasa por la
asignación. El mapa se invalida (kill) en cuanto x o su fuente se reasignan, y
una llamada invalida todo lo que involucre variables globales, porque la
función llamada podría modificarlas.
"""
from __future__ import annotations

from ..ir.tac import BINARY_OPS, UNARY_OPS, Quad
from .basic_blocks import split_blocks, join_blocks

READS_ARG1 = BINARY_OPS | UNARY_OPS | {'=', 'iffalse', 'iftrue', 'param', 'return', 'print'}


def propagate(code: list[Quad], global_names: set[str]) -> tuple[list[Quad], int]:
    blocks = split_blocks(code)
    changes = 0
    for b in blocks:
        env: dict[str, object] = {}

        def kill(name: str) -> None:
            env.pop(name, None)
            for k in [k for k, v in env.items() if isinstance(v, str) and v == name]:
                del env[k]

        new_code = []
        for q in b.code:
            q = Quad(q.op, q.arg1, q.arg2, q.result)
            if q.op in READS_ARG1 and isinstance(q.arg1, str) and q.arg1 in env:
                q.arg1 = env[q.arg1]
                changes += 1
            if q.op in BINARY_OPS and isinstance(q.arg2, str) and q.arg2 in env:
                q.arg2 = env[q.arg2]
                changes += 1
            d = q.defines()
            if d is not None:
                kill(d)
            if q.op == 'call':
                for g in [k for k, v in env.items() if k in global_names or v in global_names]:
                    env.pop(g, None)
            if q.op == '=' and q.arg1 != d:
                env[d] = q.arg1
            new_code.append(q)
        b.code = new_code
    return join_blocks(blocks), changes
