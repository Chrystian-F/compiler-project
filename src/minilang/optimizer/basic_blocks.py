"""Partición de la IR en bloques básicos y grafo de flujo de control.

Líderes: la primera instrucción, toda etiqueta (destino de salto) y toda
instrucción que sigue a un salto o a un return.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..ir.tac import JUMPS, Quad


@dataclass
class BasicBlock:
    index: int
    code: list[Quad]
    succ: list[int] = field(default_factory=list)

    @property
    def label(self) -> str | None:
        return self.code[0].result if self.code and self.code[0].op == 'label' else None


def split_blocks(code: list[Quad]) -> list[BasicBlock]:
    blocks: list[list[Quad]] = []
    current: list[Quad] = []
    for q in code:
        if q.op == 'label' and current:
            blocks.append(current)
            current = []
        current.append(q)
        if q.op in JUMPS or q.op == 'return':
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    result = [BasicBlock(i, b) for i, b in enumerate(blocks)]
    by_label = {b.label: b.index for b in result if b.label}
    for b in result:
        last = b.code[-1]
        if last.op == 'goto':
            b.succ = [by_label[last.result]]
        elif last.op in ('iffalse', 'iftrue'):
            b.succ = [by_label[last.result]] + ([b.index + 1] if b.index + 1 < len(result) else [])
        elif last.op == 'return':
            b.succ = []
        elif b.index + 1 < len(result):
            b.succ = [b.index + 1]
    return result


def join_blocks(blocks: list[BasicBlock]) -> list[Quad]:
    return [q for b in blocks for q in b.code]


def format_blocks(blocks: list[BasicBlock]) -> str:
    out = []
    for b in blocks:
        out.append(f'B{b.index}  -> {", ".join(f"B{s}" for s in b.succ) or "fin"}')
        out += [f'   {q}' for q in b.code]
    return '\n'.join(out)
