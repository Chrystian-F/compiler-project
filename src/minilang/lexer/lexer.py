"""Analizador léxico de MiniLang, escrito a mano.

Parte de la solución de referencia de la Práctica Evaluable 2 (prof. Carmona):
punteros start/current, máxima coincidencia para operadores compuestos y mapa
de palabras reservadas aplicado después de reconocer un identificador.

Cambios para el proyecto final:
- errores como Diagnostic con código, línea y columna;
- nuevos tokens &&, ||, !, % y palabras reservadas func/return/void;
- límite de enteros a 32 bits con signo (LEX005).
"""
from __future__ import annotations

from ..errors import DiagnosticBag
from .tokens import Token, TokenType

KEYWORDS = {
    'int': TokenType.KW_INT,
    'bool': TokenType.KW_BOOL,
    'if': TokenType.KW_IF,
    'else': TokenType.KW_ELSE,
    'while': TokenType.KW_WHILE,
    'print': TokenType.KW_PRINT,
    'func': TokenType.KW_FUNC,
    'return': TokenType.KW_RETURN,
    'void': TokenType.KW_VOID,
    'true': TokenType.BOOL_LITERAL,
    'false': TokenType.BOOL_LITERAL,
}

SINGLE = {
    '+': TokenType.PLUS, '-': TokenType.MINUS, '*': TokenType.STAR, '/': TokenType.SLASH,
    '%': TokenType.PERCENT, '(': TokenType.LPAREN, ')': TokenType.RPAREN,
    '{': TokenType.LBRACE, '}': TokenType.RBRACE, ';': TokenType.SEMICOLON, ',': TokenType.COMMA,
}

INT_MAX = 2**31 - 1


class Lexer:
    def __init__(self, source: str, diagnostics: DiagnosticBag | None = None):
        self.source = source
        self.tokens: list[Token] = []
        self.diagnostics = diagnostics if diagnostics is not None else DiagnosticBag()
        self.start = 0
        self.current = 0
        self.line = 1
        self.column = 1
        self.token_line = 1
        self.token_column = 1

    # ------------------------------------------------------------ recorrido
    def scan_tokens(self) -> list[Token]:
        while not self.is_at_end():
            self.skip_ignored()
            self.start = self.current
            self.token_line = self.line
            self.token_column = self.column
            if self.is_at_end():
                break
            self.scan_token()
        self.tokens.append(Token(TokenType.EOF, '', None, self.line, self.column))
        return self.tokens

    def scan_token(self) -> None:
        c = self.advance()
        if c.isascii() and (c.isalpha() or c == '_'):
            self.identifier()
        elif c.isascii() and c.isdigit():
            self.number()
        elif c == '=':
            self.add_token(TokenType.EQ if self.match('=') else TokenType.ASSIGN)
        elif c == '!':
            self.add_token(TokenType.NE if self.match('=') else TokenType.NOT)
        elif c == '<':
            self.add_token(TokenType.LE if self.match('=') else TokenType.LT)
        elif c == '>':
            self.add_token(TokenType.GE if self.match('=') else TokenType.GT)
        elif c == '&':
            if self.match('&'):
                self.add_token(TokenType.AND)
            else:
                self.error('LEX003', "se esperaba '&&'; '&' solo no es un operador de MiniLang")
        elif c == '|':
            if self.match('|'):
                self.add_token(TokenType.OR)
            else:
                self.error('LEX003', "se esperaba '||'; '|' solo no es un operador de MiniLang")
        elif c in SINGLE:
            self.add_token(SINGLE[c])
        else:
            self.error('LEX001', f'carácter no reconocido {c!r}')

    def skip_ignored(self) -> None:
        while not self.is_at_end():
            c = self.peek()
            if c in ' \r\t\n':
                self.advance()
            elif c == '/' and self.peek_next() == '/':
                while self.peek() != '\n' and not self.is_at_end():
                    self.advance()
            elif c == '/' and self.peek_next() == '*':
                start_line, start_col = self.line, self.column
                self.advance()
                self.advance()
                closed = False
                while not self.is_at_end():
                    if self.peek() == '*' and self.peek_next() == '/':
                        self.advance()
                        self.advance()
                        closed = True
                        break
                    self.advance()
                if not closed:
                    self.diagnostics.report('léxico', 'LEX004', 'comentario de bloque sin cerrar',
                                            start_line, start_col)
                    return
            else:
                break

    # ------------------------------------------------------------ categorías
    def identifier(self) -> None:
        while self.peek().isascii() and (self.peek().isalnum() or self.peek() == '_'):
            self.advance()
        text = self.source[self.start:self.current]
        token_type = KEYWORDS.get(text, TokenType.ID)
        literal = True if text == 'true' else False if text == 'false' else None
        self.add_token(token_type, literal)

    def number(self) -> None:
        while self.peek().isascii() and self.peek().isdigit():
            self.advance()
        text = self.source[self.start:self.current]
        if len(text) > 1 and text.startswith('0'):
            self.error('LEX002', f'entero con cero inicial no permitido: {text!r}')
            return
        value = int(text)
        if value > INT_MAX:
            self.error('LEX005', f'entero fuera de rango (máximo {INT_MAX}): {text}')
            return
        self.add_token(TokenType.INT_LITERAL, value)

    # ------------------------------------------------------------ utilidades
    def add_token(self, token_type: TokenType, literal=None) -> None:
        text = self.source[self.start:self.current]
        self.tokens.append(Token(token_type, text, literal, self.token_line, self.token_column))

    def error(self, code: str, message: str) -> None:
        self.diagnostics.report('léxico', code, message, self.token_line, self.token_column)

    def advance(self) -> str:
        c = self.source[self.current]
        self.current += 1
        if c == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return c

    def match(self, expected: str) -> bool:
        if self.is_at_end() or self.source[self.current] != expected:
            return False
        self.advance()
        return True

    def peek(self) -> str:
        return '\0' if self.is_at_end() else self.source[self.current]

    def peek_next(self) -> str:
        return '\0' if self.current + 1 >= len(self.source) else self.source[self.current + 1]

    def is_at_end(self) -> bool:
        return self.current >= len(self.source)


def scan_tokens(source: str) -> tuple[list[Token], DiagnosticBag]:
    lexer = Lexer(source)
    return lexer.scan_tokens(), lexer.diagnostics
