"""Patrón Visitor: despacha a visit_<NombreDelNodo>."""
from __future__ import annotations

from . import nodes as n


class Visitor:
    def visit(self, node: n.Node):
        method = getattr(self, f'visit_{type(node).__name__}', None)
        if method is None:
            return self.generic_visit(node)
        return method(node)

    def generic_visit(self, node: n.Node):
        raise NotImplementedError(f'{type(self).__name__} no implementa visit_{type(node).__name__}')
