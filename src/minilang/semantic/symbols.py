"""Tabla de símbolos con ámbitos anidados (pila de diccionarios)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Symbol:
    name: str
    kind: str                    # 'var', 'param' o 'func'
    type: str                    # 'int', 'bool' o 'void' (retorno de función)
    scope: str                   # nombre legible del ámbito
    level: int                   # 0 = global
    line: int
    col: int
    ir_name: str = ''            # nombre único usado en la IR y el código objetivo
    is_global: bool = False
    params: list['Symbol'] = field(default_factory=list)

    def signature(self) -> str:
        if self.kind == 'func':
            ps = ', '.join(p.type for p in self.params)
            return f'({ps}) -> {self.type}'
        return self.type


@dataclass
class Scope:
    name: str
    level: int
    parent: Optional['Scope']
    symbols: dict[str, Symbol] = field(default_factory=dict)


class SymbolTable:
    def __init__(self) -> None:
        self.global_scope = Scope('global', 0, None)
        self.current = self.global_scope
        self.all_scopes: list[Scope] = [self.global_scope]
        self._block_counter = 0
        # Nombres de IR ya usados: globales (compartidos) y del procedimiento en curso.
        self._global_ir_names: set[str] = set()
        self._locals_by_proc: dict[str, set[str]] = {}
        self._local_ir_names: set[str] = self._locals_by_proc.setdefault('main', set())
        self.function: Optional[Symbol] = None   # función que se está analizando

    # ------------------------------------------------------------ ámbitos
    def enter_scope(self, name: str | None = None) -> Scope:
        if name is None:
            self._block_counter += 1
            name = f'bloque#{self._block_counter}'
        scope = Scope(name, self.current.level + 1, self.current)
        self.current = scope
        self.all_scopes.append(scope)
        return scope

    def exit_scope(self) -> None:
        assert self.current.parent is not None
        self.current = self.current.parent

    def begin_function(self, func: Symbol | None) -> None:
        self.function = func
        self._local_ir_names = self._locals_by_proc.setdefault(func.name if func else 'main', set())

    # ------------------------------------------------------------ símbolos
    def declare(self, sym: Symbol) -> Optional[Symbol]:
        """Declara en el ámbito actual. Si ya existía ahí, regresa el previo y no declara."""
        prev = self.current.symbols.get(sym.name)
        if prev is not None:
            return prev
        sym.scope = self.current.name
        sym.level = self.current.level
        sym.is_global = self.current is self.global_scope and sym.kind == 'var'
        if sym.kind != 'func':
            sym.ir_name = self._unique_ir_name(sym.name, sym.is_global)
        else:
            sym.ir_name = sym.name
        self.current.symbols[sym.name] = sym
        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        scope = self.current
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def _unique_ir_name(self, base: str, is_global: bool) -> str:
        # Los temporales de la IR se llaman t1, t2...; se evita chocar con ellos.
        if re.fullmatch(r't\d+', base):
            base = base + '_'
        if is_global:
            # Un global no puede compartir nombre de IR con ningún local de ningún procedimiento.
            used = self._global_ir_names.union(*self._locals_by_proc.values())
        else:
            used = self._global_ir_names | self._local_ir_names
        name, k = base, 0
        while name in used:
            k += 1
            name = f'{base}_{k}'
        (self._global_ir_names if is_global else self._local_ir_names).add(name)
        return name

    # ------------------------------------------------------------ impresión
    def format(self) -> str:
        """Tabla de texto con anchos de columna calculados según el contenido."""
        header = ('Ámbito', 'Nivel', 'Nombre', 'Categoría', 'Tipo', 'Nombre IR', 'Línea')
        data = [(scope.name, str(scope.level), s.name, s.kind, s.signature(), s.ir_name, str(s.line))
                for scope in self.all_scopes for s in scope.symbols.values()]
        widths = [max(len(r[i]) for r in [header] + data) + 2 for i in range(len(header))]

        def row(cells) -> str:
            return ''.join(c.ljust(w) for c, w in zip(cells, widths)).rstrip()

        lines = [row(header), '-' * (sum(widths) - 2)]
        lines += [row(r) for r in data]
        return '\n'.join(lines)
