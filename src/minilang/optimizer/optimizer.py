"""Optimizador: aplica las pasadas locales hasta punto fijo, función por función."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..ir.tac import IRFunction, IRProgram, Quad
from .constant_folding import fold
from .dead_code import remove_dead_temps, remove_redundant_jumps, remove_unreachable, remove_unused_labels
from .propagation import propagate

PASSES = ('propagación', 'plegado', 'inalcanzable', 'saltos', 'temporales', 'etiquetas')


@dataclass
class OptimizationReport:
    before: int = 0
    after: int = 0
    iterations: int = 0
    changes: dict[str, int] = field(default_factory=lambda: {p: 0 for p in PASSES})

    def format(self) -> str:
        lines = [f'Instrucciones antes: {self.before}   después: {self.after}   '
                 f'eliminadas: {self.before - self.after}   iteraciones: {self.iterations}']
        lines += [f'  {p:<14}{c} cambio(s)' for p, c in self.changes.items()]
        return '\n'.join(lines)


ENABLED_DEFAULT = frozenset(PASSES)


def optimize_function(fn: IRFunction, global_names: set[str], report: OptimizationReport,
                      enabled: frozenset[str] = ENABLED_DEFAULT) -> IRFunction:
    code = [Quad(q.op, q.arg1, q.arg2, q.result) for q in fn.code]
    steps = [
        ('propagación', lambda c: propagate(c, global_names)),
        ('plegado', fold),
        ('inalcanzable', remove_unreachable),
        ('saltos', remove_redundant_jumps),
        ('temporales', remove_dead_temps),
        ('etiquetas', remove_unused_labels),
    ]
    for _ in range(50):          # el punto fijo se alcanza en pocas iteraciones
        report.iterations += 1
        total = 0
        for name, step in steps:
            if name not in enabled:
                continue
            code, ch = step(code)
            report.changes[name] += ch
            total += ch
        if total == 0:
            break
    return IRFunction(fn.name, fn.params, fn.returns_value, code)


def optimize(program: IRProgram, enabled: frozenset[str] = ENABLED_DEFAULT) -> tuple[IRProgram, OptimizationReport]:
    report = OptimizationReport(before=program.instruction_count())
    globals_ = set(program.globals)
    funcs = [optimize_function(f, globals_, report, enabled) for f in program.functions]
    result = IRProgram(dict(program.globals), funcs)
    report.after = result.instruction_count()
    return result, report
