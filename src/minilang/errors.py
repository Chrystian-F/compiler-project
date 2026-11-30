"""Diagnósticos compartidos por todas las fases.

Cada fase acumula errores en un DiagnosticBag en lugar de lanzar excepciones,
para poder reportar varios errores en una sola corrida (requisito de la guía).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Diagnostic:
    fase: str          # 'léxico', 'sintáctico', 'semántico', 'ejecución'
    codigo: str        # LEX001, SIN001, SEM001, ...
    mensaje: str
    linea: int
    columna: int

    def __str__(self) -> str:
        return (f"[{self.codigo}] Error {self.fase} en línea {self.linea}, "
                f"columna {self.columna}: {self.mensaje}")


@dataclass
class DiagnosticBag:
    items: list[Diagnostic] = field(default_factory=list)

    def report(self, fase: str, codigo: str, mensaje: str, linea: int, columna: int) -> None:
        self.items.append(Diagnostic(fase, codigo, mensaje, linea, columna))

    def __bool__(self) -> bool:
        return bool(self.items)

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self):
        return iter(self.items)

    def codes(self) -> list[str]:
        return [d.codigo for d in self.items]


class MiniLangRuntimeError(Exception):
    """Error durante la ejecución en la máquina virtual (p. ej. división entre cero)."""
