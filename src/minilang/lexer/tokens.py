"""Catálogo de tokens de MiniLang v2.

Basado en la solución de referencia de la Práctica Evaluable 2 (prof. Carmona).
v2 agrega: operadores lógicos (&&, ||, !), módulo (%) y las palabras reservadas
func, return y void para funciones.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # Palabras reservadas
    KW_INT = auto()
    KW_BOOL = auto()
    KW_IF = auto()
    KW_ELSE = auto()
    KW_WHILE = auto()
    KW_PRINT = auto()
    KW_FUNC = auto()
    KW_RETURN = auto()
    KW_VOID = auto()
    # Literales e identificadores
    BOOL_LITERAL = auto()
    ID = auto()
    INT_LITERAL = auto()
    # Operadores
    ASSIGN = auto()
    EQ = auto()
    NE = auto()
    LT = auto()
    LE = auto()
    GT = auto()
    GE = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    # Delimitadores
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    SEMICOLON = auto()
    COMMA = auto()
    EOF = auto()


# Texto legible de cada token, usado en los mensajes de error sintáctico.
DISPLAY = {
    TokenType.KW_INT: "'int'", TokenType.KW_BOOL: "'bool'", TokenType.KW_IF: "'if'",
    TokenType.KW_ELSE: "'else'", TokenType.KW_WHILE: "'while'", TokenType.KW_PRINT: "'print'",
    TokenType.KW_FUNC: "'func'", TokenType.KW_RETURN: "'return'", TokenType.KW_VOID: "'void'",
    TokenType.BOOL_LITERAL: "literal booleano", TokenType.ID: "identificador",
    TokenType.INT_LITERAL: "literal entero", TokenType.ASSIGN: "'='", TokenType.EQ: "'=='",
    TokenType.NE: "'!='", TokenType.LT: "'<'", TokenType.LE: "'<='", TokenType.GT: "'>'",
    TokenType.GE: "'>='", TokenType.PLUS: "'+'", TokenType.MINUS: "'-'", TokenType.STAR: "'*'",
    TokenType.SLASH: "'/'", TokenType.PERCENT: "'%'", TokenType.AND: "'&&'", TokenType.OR: "'||'",
    TokenType.NOT: "'!'", TokenType.LPAREN: "'('", TokenType.RPAREN: "')'",
    TokenType.LBRACE: "'{'", TokenType.RBRACE: "'}'", TokenType.SEMICOLON: "';'",
    TokenType.COMMA: "','", TokenType.EOF: "fin de archivo",
}


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    literal: object | None
    line: int
    column: int

    def compact(self) -> str:
        lit = '' if self.literal is None else f' valor={self.literal!r}'
        return f'{self.type.name:<13} lexema={self.lexeme!r:<10}{lit:<16} linea={self.line} col={self.column}'

    def describe(self) -> str:
        if self.type == TokenType.EOF:
            return 'fin de archivo'
        return f"{DISPLAY[self.type]} ('{self.lexeme}')" if self.type in (
            TokenType.ID, TokenType.INT_LITERAL, TokenType.BOOL_LITERAL) else DISPLAY[self.type]
