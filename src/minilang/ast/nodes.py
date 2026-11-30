"""Nodos del árbol de sintaxis abstracta (AST).

Cada nodo guarda la posición de su token principal para los mensajes de error.
Las expresiones tienen el campo `ty`, que llena el analizador semántico.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Node:
    line: int
    col: int


# ------------------------------------------------------------------ expresiones
@dataclass
class Expr(Node):
    ty: Optional[str] = field(default=None, kw_only=True)


@dataclass
class IntLiteral(Expr):
    value: int


@dataclass
class BoolLiteral(Expr):
    value: bool


@dataclass
class VarRef(Expr):
    name: str
    symbol: object = field(default=None, kw_only=True, repr=False)


@dataclass
class Unary(Expr):
    op: str            # '-' o '!'
    operand: Expr


@dataclass
class Binary(Expr):
    op: str            # + - * / % == != < <= > >= && ||
    left: Expr
    right: Expr


@dataclass
class Call(Expr):
    name: str
    args: list[Expr]
    symbol: object = field(default=None, kw_only=True, repr=False)


# ------------------------------------------------------------------ sentencias
@dataclass
class Stmt(Node):
    pass


@dataclass
class VarDecl(Stmt):
    type_name: str
    name: str
    init: Optional[Expr]
    symbol: object = field(default=None, kw_only=True, repr=False)


@dataclass
class Assign(Stmt):
    name: str
    value: Expr
    symbol: object = field(default=None, kw_only=True, repr=False)


@dataclass
class Block(Stmt):
    stmts: list[Stmt]


@dataclass
class If(Stmt):
    cond: Expr
    then_branch: Stmt
    else_branch: Optional[Stmt]


@dataclass
class While(Stmt):
    cond: Expr
    body: Stmt


@dataclass
class Print(Stmt):
    value: Expr


@dataclass
class Return(Stmt):
    value: Optional[Expr]


@dataclass
class ExprStmt(Stmt):
    expr: Expr         # sólo llamadas a función, por gramática


# ------------------------------------------------------------------ declaraciones
@dataclass
class Param(Node):
    type_name: str
    name: str
    symbol: object = field(default=None, kw_only=True, repr=False)


@dataclass
class FuncDecl(Node):
    return_type: str   # 'int', 'bool' o 'void'
    name: str
    params: list[Param]
    body: Block
    symbol: object = field(default=None, kw_only=True, repr=False)


@dataclass
class Program(Node):
    """Las sentencias de nivel superior forman el cuerpo del programa principal."""
    functions: list[FuncDecl]
    body: list[Stmt]
    # Orden original de aparición (funciones y sentencias intercaladas)
    items: list[Node] = field(default_factory=list, repr=False)
