"""Analizador semántico: resolución de nombres, comprobación de tipos y reglas
contextuales. Anota en el AST el tipo de cada expresión y el símbolo de cada
referencia. Los errores se acumulan y el análisis continúa.

Dos pasadas:
1. Se declaran las firmas de todas las funciones (permite recursión y llamadas
   a funciones definidas más abajo).
2. Se recorre el programa en orden de aparición.
"""
from __future__ import annotations

from ..ast import nodes as n
from ..ast.visitor import Visitor
from ..errors import DiagnosticBag
from .symbols import Symbol, SymbolTable

ARITH = {'+', '-', '*', '/', '%'}
RELATIONAL = {'<', '<=', '>', '>='}
EQUALITY = {'==', '!='}
LOGICAL = {'&&', '||'}


class SemanticChecker(Visitor):
    def __init__(self, diagnostics: DiagnosticBag | None = None):
        self.diagnostics = diagnostics if diagnostics is not None else DiagnosticBag()
        self.table = SymbolTable()

    def err(self, code: str, msg: str, node: n.Node) -> None:
        self.diagnostics.report('semántico', code, msg, node.line, node.col)

    # ================================================================ programa
    def visit_Program(self, node: n.Program) -> None:
        for f in node.functions:
            sym = Symbol(f.name, 'func', f.return_type, '', 0, f.line, f.col)
            sym.params = [Symbol(p.name, 'param', p.type_name, '', 1, p.line, p.col) for p in f.params]
            prev = self.table.declare(sym)
            if prev is not None:
                self.err('SEM002', f"la función '{f.name}' ya fue declarada en la línea {prev.line}", f)
            else:
                f.symbol = sym
        self.table.begin_function(None)
        for item in node.items:
            if isinstance(item, n.FuncDecl):
                self.visit(item)
                self.table.begin_function(None)   # regreso al programa principal
            else:
                self.visit(item)

    def visit_FuncDecl(self, node: n.FuncDecl) -> None:
        if node.symbol is None:      # función duplicada: se analiza su cuerpo igual, sin registrarla
            node.symbol = Symbol(node.name, 'func', node.return_type, 'global', 0, node.line, node.col)
        func = node.symbol
        self.table.begin_function(func)
        self.table.enter_scope(f'función {node.name}')
        declared_params = []
        for p, psym in zip(node.params, func.params or [None] * len(node.params)):
            psym = psym or Symbol(p.name, 'param', p.type_name, '', 1, p.line, p.col)
            prev = self.table.declare(psym)
            if prev is not None:
                self.err('SEM002', f"parámetro '{p.name}' repetido en la función '{node.name}'", p)
            p.symbol = psym
            declared_params.append(psym)
        # El cuerpo comparte ámbito con los parámetros (como en C): no se abre otro.
        for s in node.body.stmts:
            self.visit(s)
        self.table.exit_scope()
        if node.return_type != 'void' and not self.always_returns(node.body):
            self.err('SEM011', f"la función '{node.name}' de tipo {node.return_type} puede terminar sin 'return'", node)
        self.table.begin_function(None)

    def always_returns(self, stmt: n.Stmt | None) -> bool:
        match stmt:
            case n.Return():
                return True
            case n.Block():
                return any(self.always_returns(s) for s in stmt.stmts)
            case n.If():
                return self.always_returns(stmt.then_branch) and self.always_returns(stmt.else_branch)
        return False

    # ================================================================ sentencias
    def visit_VarDecl(self, node: n.VarDecl) -> None:
        if node.init is not None:
            t = self.visit(node.init)
            if t is not None and t != node.type_name:
                self.err('SEM003', f"no se puede inicializar '{node.name}' de tipo {node.type_name} "
                                   f'con un valor de tipo {t}', node.init)
        sym = Symbol(node.name, 'var', node.type_name, '', 0, node.line, node.col)
        prev = self.table.declare(sym)
        if prev is not None:
            self.err('SEM002', f"'{node.name}' ya fue declarado en este ámbito (línea {prev.line})", node)
        else:
            node.symbol = sym

    def visit_Assign(self, node: n.Assign) -> None:
        t = self.visit(node.value)
        sym = self.table.lookup(node.name)
        if sym is None:
            self.err('SEM001', f"variable '{node.name}' no declarada", node)
            return
        if sym.kind == 'func':
            self.err('SEM012', f"no se puede asignar a '{node.name}' porque es una función", node)
            return
        node.symbol = sym
        if t is not None and t != sym.type:
            self.err('SEM003', f"no se puede asignar un valor de tipo {t} a '{node.name}' de tipo {sym.type}", node.value)

    def visit_Block(self, node: n.Block) -> None:
        self.table.enter_scope()
        for s in node.stmts:
            self.visit(s)
        self.table.exit_scope()

    def visit_If(self, node: n.If) -> None:
        self.check_condition(node.cond, 'if')
        self.visit_in_scope(node.then_branch)
        if node.else_branch is not None:
            self.visit_in_scope(node.else_branch)

    def visit_While(self, node: n.While) -> None:
        self.check_condition(node.cond, 'while')
        self.visit_in_scope(node.body)

    def visit_in_scope(self, stmt: n.Stmt) -> None:
        """Una sentencia simple como cuerpo de if/while también abre su propio ámbito."""
        if isinstance(stmt, n.Block):
            self.visit(stmt)
        else:
            self.table.enter_scope()
            self.visit(stmt)
            self.table.exit_scope()

    def check_condition(self, cond: n.Expr, where: str) -> None:
        t = self.visit(cond)
        if t is not None and t != 'bool':
            self.err('SEM005', f"la condición de '{where}' debe ser bool, pero es {t}", cond)

    def visit_Print(self, node: n.Print) -> None:
        t = self.visit(node.value)
        if t == 'void':
            self.err('SEM013', 'no se puede imprimir el resultado de una función void', node.value)

    def visit_Return(self, node: n.Return) -> None:
        func = self.table.function
        t = self.visit(node.value) if node.value is not None else 'void'
        if func is None:
            self.err('SEM010', "'return' fuera de una función", node)
            return
        if func.type == 'void' and node.value is not None:
            self.err('SEM009', f"la función '{func.name}' es void y no puede regresar un valor", node)
        elif func.type != 'void' and node.value is None:
            self.err('SEM009', f"la función '{func.name}' debe regresar un valor de tipo {func.type}", node)
        elif t is not None and func.type != 'void' and t != func.type:
            self.err('SEM009', f"la función '{func.name}' regresa {func.type}, pero se regresa {t}", node.value)

    def visit_ExprStmt(self, node: n.ExprStmt) -> None:
        self.visit(node.expr)

    # ================================================================ expresiones
    def visit_IntLiteral(self, node: n.IntLiteral) -> str:
        node.ty = 'int'
        return 'int'

    def visit_BoolLiteral(self, node: n.BoolLiteral) -> str:
        node.ty = 'bool'
        return 'bool'

    def visit_VarRef(self, node: n.VarRef) -> str | None:
        sym = self.table.lookup(node.name)
        if sym is None:
            self.err('SEM001', f"variable '{node.name}' no declarada", node)
            return None
        if sym.kind == 'func':
            self.err('SEM012', f"'{node.name}' es una función; falta la lista de argumentos '(...)'", node)
            return None
        node.symbol = sym
        node.ty = sym.type
        return sym.type

    def visit_Unary(self, node: n.Unary) -> str | None:
        t = self.visit(node.operand)
        expected = 'int' if node.op == '-' else 'bool'
        if t is not None and t != expected:
            self.err('SEM004', f"el operador unario '{node.op}' requiere {expected}, se recibió {t}", node)
            return None
        node.ty = expected if t is not None else None
        return node.ty

    def visit_Binary(self, node: n.Binary) -> str | None:
        lt = self.visit(node.left)
        rt = self.visit(node.right)
        if lt is None or rt is None:
            return None            # el error ya se reportó en un operando
        op = node.op
        if op in ARITH or op in RELATIONAL:
            ok = lt == rt == 'int'
            result = 'int' if op in ARITH else 'bool'
            need = 'int'
        elif op in LOGICAL:
            ok = lt == rt == 'bool'
            result, need = 'bool', 'bool'
        else:  # == !=
            ok = lt == rt and lt in ('int', 'bool')
            result, need = 'bool', 'el mismo tipo (int o bool)'
        if not ok:
            self.err('SEM004', f"operandos inválidos para '{op}': {lt} y {rt} (se requiere {need})", node)
            return None
        node.ty = result
        return result

    def visit_Call(self, node: n.Call) -> str | None:
        arg_types = [self.visit(a) for a in node.args]
        sym = self.table.lookup(node.name)
        if sym is None:
            self.err('SEM006', f"función '{node.name}' no declarada", node)
            return None
        if sym.kind != 'func':
            self.err('SEM012', f"'{node.name}' no es una función", node)
            return None
        node.symbol = sym
        if len(node.args) != len(sym.params):
            self.err('SEM007', f"'{node.name}' espera {len(sym.params)} argumento(s), se pasaron {len(node.args)}", node)
        else:
            for i, (a, at, p) in enumerate(zip(node.args, arg_types, sym.params), start=1):
                if at is not None and at != p.type:
                    self.err('SEM008', f"argumento {i} de '{node.name}': se esperaba {p.type}, se recibió {at}", a)
        node.ty = sym.type
        return sym.type


def check(program: n.Program, diagnostics: DiagnosticBag | None = None) -> tuple[SymbolTable, DiagnosticBag]:
    c = SemanticChecker(diagnostics)
    c.visit(program)
    return c.table, c.diagnostics
