"""Analizador sintáctico descendente recursivo (predictivo, LL(1), sin retroceso).

Una función por no terminal de docs/gramatica.md. Las reglas con repetición
(E' y T' de la gramática transformada) se implementan con while y un acumulador
`left`, igual que en la Práctica 3 del equipo, para obtener asociatividad
izquierda en el AST.

Recuperación de errores en modo pánico: al detectar un error se reporta y se
descartan tokens hasta un punto de sincronización (';', '}', o el inicio de una
sentencia), de modo que se pueden reportar varios errores en una sola corrida.
"""
from __future__ import annotations

from ..ast import nodes as n
from ..errors import DiagnosticBag
from ..lexer.tokens import DISPLAY, Token, TokenType as T


class ParseError(Exception):
    """Interna: sólo sirve para desenrollar la pila hasta el punto de recuperación."""


TYPE_TOKENS = {T.KW_INT: 'int', T.KW_BOOL: 'bool'}

# FIRST(stmt): tokens que pueden iniciar una sentencia (puntos de sincronización)
STMT_START = {T.KW_INT, T.KW_BOOL, T.KW_IF, T.KW_WHILE, T.KW_PRINT, T.KW_RETURN,
              T.LBRACE, T.ID, T.KW_FUNC}

EQUALITY_OPS = {T.EQ: '==', T.NE: '!='}
RELATIONAL_OPS = {T.LT: '<', T.LE: '<=', T.GT: '>', T.GE: '>='}
ADDITIVE_OPS = {T.PLUS: '+', T.MINUS: '-'}
MULTIPLICATIVE_OPS = {T.STAR: '*', T.SLASH: '/', T.PERCENT: '%'}


class Parser:
    def __init__(self, tokens: list[Token], diagnostics: DiagnosticBag | None = None):
        self.tokens = tokens
        self.pos = 0
        self.diagnostics = diagnostics if diagnostics is not None else DiagnosticBag()

    # ================================================================ utilidades
    @property
    def lookahead(self) -> Token:
        return self.tokens[self.pos]

    def check(self, *types: T) -> bool:
        return self.lookahead.type in types

    def advance(self) -> Token:
        tok = self.lookahead
        if tok.type != T.EOF:
            self.pos += 1
        return tok

    def match(self, expected: T, context: str = '') -> Token:
        if self.lookahead.type == expected:
            return self.advance()
        where = f' {context}' if context else ''
        self.error('SIN001', f'se esperaba {DISPLAY[expected]}{where}, se encontró {self.lookahead.describe()}')

    def error(self, code: str, message: str, tok: Token | None = None):
        tok = tok or self.lookahead
        self.diagnostics.report('sintáctico', code, message, tok.line, tok.column)
        raise ParseError()

    def synchronize(self, stmt_start: int) -> None:
        """Modo pánico: descarta tokens hasta ';' (lo consume), '}' o inicio de sentencia.

        Si el error se detectó en un token que ya inicia la siguiente sentencia
        (típico de un ';' faltante), no se descarta nada. Si no se avanzó desde el
        inicio de la sentencia fallida, se descarta al menos un token para no ciclar.
        """
        if self.pos == stmt_start:
            self.advance()
        while not self.check(T.EOF):
            if self.check(T.SEMICOLON):
                self.advance()
                return
            if self.check(T.RBRACE) or self.check(*STMT_START):
                return
            self.advance()

    # ================================================================ programa
    def parse(self) -> n.Program:
        """program → { decl } EOF ;  decl → funcDecl | stmt"""
        first = self.lookahead
        functions, body, items = [], [], []
        while not self.check(T.EOF):
            stmt_start = self.pos
            try:
                if self.check(T.KW_FUNC):
                    f = self.func_decl()
                    functions.append(f)
                    items.append(f)
                elif self.check(T.RBRACE):
                    self.error('SIN003', "'}' sin '{' correspondiente")
                else:
                    s = self.statement()
                    body.append(s)
                    items.append(s)
            except ParseError:
                self.synchronize(stmt_start)
        return n.Program(first.line, first.column, functions, body, items)

    def func_decl(self) -> n.FuncDecl:
        """funcDecl → 'func' retType ID '(' [ params ] ')' block"""
        kw = self.match(T.KW_FUNC)
        if self.check(T.KW_VOID):
            self.advance()
            ret = 'void'
        elif self.check(*TYPE_TOKENS):
            ret = TYPE_TOKENS[self.advance().type]
        else:
            self.error('SIN001', f"se esperaba tipo de retorno ('int', 'bool' o 'void'), se encontró {self.lookahead.describe()}")
        name = self.match(T.ID, 'como nombre de la función')
        self.match(T.LPAREN, 'después del nombre de la función')
        params: list[n.Param] = []
        if not self.check(T.RPAREN):
            params.append(self.param())
            while self.check(T.COMMA):
                self.advance()
                params.append(self.param())
        self.match(T.RPAREN, 'al cerrar la lista de parámetros')
        body = self.block()
        return n.FuncDecl(kw.line, kw.column, ret, name.lexeme, params, body)

    def param(self) -> n.Param:
        """param → type ID"""
        if not self.check(*TYPE_TOKENS):
            self.error('SIN001', f"se esperaba tipo de parámetro ('int' o 'bool'), se encontró {self.lookahead.describe()}")
        t = self.advance()
        name = self.match(T.ID, 'como nombre del parámetro')
        return n.Param(t.line, t.column, TYPE_TOKENS[t.type], name.lexeme)

    # ================================================================ sentencias
    def block(self) -> n.Block:
        """block → '{' { stmt } '}'   (recupera errores dentro del bloque)"""
        lb = self.match(T.LBRACE)
        stmts: list[n.Stmt] = []
        while not self.check(T.RBRACE, T.EOF):
            stmt_start = self.pos
            try:
                stmts.append(self.statement())
            except ParseError:
                self.synchronize(stmt_start)
        self.match(T.RBRACE, 'para cerrar el bloque')
        return n.Block(lb.line, lb.column, stmts)

    def statement(self) -> n.Stmt:
        """stmt → varDecl | ifStmt | whileStmt | printStmt | returnStmt | block | idStmt"""
        tok = self.lookahead
        if tok.type in TYPE_TOKENS:
            return self.var_decl()
        if tok.type == T.KW_IF:
            return self.if_stmt()
        if tok.type == T.KW_WHILE:
            return self.while_stmt()
        if tok.type == T.KW_PRINT:
            return self.print_stmt()
        if tok.type == T.KW_RETURN:
            return self.return_stmt()
        if tok.type == T.LBRACE:
            return self.block()
        if tok.type == T.ID:
            return self.id_stmt()
        if tok.type == T.KW_FUNC:
            self.error('SIN005', 'las funciones sólo pueden declararse en el nivel superior del programa')
        if tok.type == T.KW_ELSE:
            self.error('SIN003', "'else' sin 'if' correspondiente")
        self.error('SIN003', f'se esperaba una sentencia, se encontró {tok.describe()}')

    def var_decl(self) -> n.VarDecl:
        """varDecl → type ID [ '=' expr ] ';'"""
        t = self.advance()
        name = self.match(T.ID, 'en la declaración')
        init = None
        if self.check(T.ASSIGN):
            self.advance()
            init = self.expression()
        self.match(T.SEMICOLON, 'al final de la declaración')
        return n.VarDecl(t.line, t.column, TYPE_TOKENS[t.type], name.lexeme, init)

    def id_stmt(self) -> n.Stmt:
        """idStmt → ID ( '=' expr | '(' [ args ] ')' ) ';'   (factorizada por la izquierda)"""
        name = self.advance()
        if self.check(T.ASSIGN):
            self.advance()
            value = self.expression()
            self.match(T.SEMICOLON, 'al final de la asignación')
            return n.Assign(name.line, name.column, name.lexeme, value)
        if self.check(T.LPAREN):
            call = self.call_rest(name)
            self.match(T.SEMICOLON, 'después de la llamada')
            return n.ExprStmt(name.line, name.column, call)
        self.error('SIN003', f"después del identificador '{name.lexeme}' se esperaba '=' o '(', "
                             f'se encontró {self.lookahead.describe()}')

    def if_stmt(self) -> n.If:
        """ifStmt → 'if' '(' expr ')' stmt [ 'else' stmt ]  (el else se asocia al if más cercano)"""
        kw = self.advance()
        self.match(T.LPAREN, "después de 'if'")
        cond = self.expression()
        self.match(T.RPAREN, 'al cerrar la condición')
        then_b = self.statement()
        else_b = None
        if self.check(T.KW_ELSE):
            self.advance()
            else_b = self.statement()
        return n.If(kw.line, kw.column, cond, then_b, else_b)

    def while_stmt(self) -> n.While:
        """whileStmt → 'while' '(' expr ')' stmt"""
        kw = self.advance()
        self.match(T.LPAREN, "después de 'while'")
        cond = self.expression()
        self.match(T.RPAREN, 'al cerrar la condición')
        body = self.statement()
        return n.While(kw.line, kw.column, cond, body)

    def print_stmt(self) -> n.Print:
        """printStmt → 'print' '(' expr ')' ';'"""
        kw = self.advance()
        self.match(T.LPAREN, "después de 'print'")
        value = self.expression()
        self.match(T.RPAREN, "al cerrar 'print'")
        self.match(T.SEMICOLON, "al final de 'print'")
        return n.Print(kw.line, kw.column, value)

    def return_stmt(self) -> n.Return:
        """returnStmt → 'return' [ expr ] ';'"""
        kw = self.advance()
        value = None if self.check(T.SEMICOLON) else self.expression()
        self.match(T.SEMICOLON, "al final de 'return'")
        return n.Return(kw.line, kw.column, value)

    # ================================================================ expresiones
    # Un no terminal por nivel de precedencia, de menor a mayor.
    def expression(self) -> n.Expr:
        """expr → orExpr"""
        return self.or_expr()

    def or_expr(self) -> n.Expr:
        """orExpr → andExpr { '||' andExpr }"""
        left = self.and_expr()
        while self.check(T.OR):
            op = self.advance()
            left = n.Binary(op.line, op.column, '||', left, self.and_expr())
        return left

    def and_expr(self) -> n.Expr:
        """andExpr → eqExpr { '&&' eqExpr }"""
        left = self.equality()
        while self.check(T.AND):
            op = self.advance()
            left = n.Binary(op.line, op.column, '&&', left, self.equality())
        return left

    def equality(self) -> n.Expr:
        """eqExpr → relExpr { ('==' | '!=') relExpr }"""
        left = self.relational()
        while self.check(*EQUALITY_OPS):
            op = self.advance()
            left = n.Binary(op.line, op.column, EQUALITY_OPS[op.type], left, self.relational())
        return left

    def relational(self) -> n.Expr:
        """relExpr → addExpr [ ('<' | '<=' | '>' | '>=') addExpr ]   (no asociativo)"""
        left = self.additive()
        if self.check(*RELATIONAL_OPS):
            op = self.advance()
            left = n.Binary(op.line, op.column, RELATIONAL_OPS[op.type], left, self.additive())
            if self.check(*RELATIONAL_OPS):
                self.error('SIN004', 'los operadores relacionales no son asociativos; use && para encadenar comparaciones')
        return left

    def additive(self) -> n.Expr:
        """addExpr → mulExpr { ('+' | '-') mulExpr }"""
        left = self.multiplicative()
        while self.check(*ADDITIVE_OPS):
            op = self.advance()
            left = n.Binary(op.line, op.column, ADDITIVE_OPS[op.type], left, self.multiplicative())
        return left

    def multiplicative(self) -> n.Expr:
        """mulExpr → unary { ('*' | '/' | '%') unary }"""
        left = self.unary()
        while self.check(*MULTIPLICATIVE_OPS):
            op = self.advance()
            left = n.Binary(op.line, op.column, MULTIPLICATIVE_OPS[op.type], left, self.unary())
        return left

    def unary(self) -> n.Expr:
        """unary → ('-' | '!') unary | primary   (asociativo a la derecha)"""
        if self.check(T.MINUS, T.NOT):
            op = self.advance()
            return n.Unary(op.line, op.column, '-' if op.type == T.MINUS else '!', self.unary())
        return self.primary()

    def primary(self) -> n.Expr:
        """primary → INT_LITERAL | BOOL_LITERAL | ID [ '(' [ args ] ')' ] | '(' expr ')'"""
        tok = self.lookahead
        if tok.type == T.INT_LITERAL:
            self.advance()
            return n.IntLiteral(tok.line, tok.column, tok.literal)
        if tok.type == T.BOOL_LITERAL:
            self.advance()
            return n.BoolLiteral(tok.line, tok.column, tok.literal)
        if tok.type == T.ID:
            self.advance()
            if self.check(T.LPAREN):
                return self.call_rest(tok)
            return n.VarRef(tok.line, tok.column, tok.lexeme)
        if tok.type == T.LPAREN:
            self.advance()
            e = self.expression()
            self.match(T.RPAREN, 'para cerrar el paréntesis')
            return e
        self.error('SIN002', f'se esperaba una expresión, se encontró {tok.describe()}')

    def call_rest(self, name: Token) -> n.Call:
        """args → expr { ',' expr }"""
        self.match(T.LPAREN)
        args: list[n.Expr] = []
        if not self.check(T.RPAREN):
            args.append(self.expression())
            while self.check(T.COMMA):
                self.advance()
                args.append(self.expression())
        self.match(T.RPAREN, 'al cerrar los argumentos')
        return n.Call(name.line, name.column, name.lexeme, args)


def parse(tokens: list[Token], diagnostics: DiagnosticBag | None = None) -> tuple[n.Program, DiagnosticBag]:
    p = Parser(tokens, diagnostics)
    return p.parse(), p.diagnostics
