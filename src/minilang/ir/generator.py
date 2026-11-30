"""Traducción del AST (ya verificado) a código de tres direcciones.

- Expresiones: un temporal nuevo por cada operación; literales y variables se
  usan directamente como operandos.
- Condiciones de if/while: código de saltos con cortocircuito para && y ||
  (cond_false / cond_true), sin materializar el valor booleano.
- && y || usados como valor: también con cortocircuito, guardando el resultado
  en un temporal.
- Las sentencias de nivel superior forman la función 'main'.
"""
from __future__ import annotations

from ..ast import nodes as n
from ..ast.visitor import Visitor
from .tac import IRFunction, IRProgram, Operand, Quad

DEFAULT = {'int': 0, 'bool': False}


class IRGenerator(Visitor):
    def __init__(self) -> None:
        self.label_count = 0
        self.temp_count = 0
        self.fn: IRFunction | None = None
        self.globals: dict[str, str] = {}

    # ------------------------------------------------------------ utilidades
    def new_temp(self) -> str:
        self.temp_count += 1
        return f't{self.temp_count}'

    def new_label(self) -> str:
        self.label_count += 1
        return f'L{self.label_count}'

    def emit(self, op: str, a: Operand = None, b: Operand = None, r: Operand = None) -> None:
        self.fn.code.append(Quad(op, a, b, r))

    # ------------------------------------------------------------ programa
    def generate(self, program: n.Program) -> IRProgram:
        functions = []
        for f in program.functions:
            functions.append(self.function(f))
        main = IRFunction('main', [], False)
        self.fn, self.temp_count = main, 0
        for s in program.body:
            self.visit(s)
        functions.insert(0, main)
        return IRProgram(self.globals, functions)

    def function(self, f: n.FuncDecl) -> IRFunction:
        fn = IRFunction(f.name, [p.symbol.ir_name for p in f.params], f.return_type != 'void')
        self.fn, self.temp_count = fn, 0
        for s in f.body.stmts:
            self.visit(s)
        if f.return_type == 'void' and not (fn.code and fn.code[-1].op == 'return'):
            self.emit('return')
        return fn

    # ------------------------------------------------------------ sentencias
    def visit_VarDecl(self, node: n.VarDecl) -> None:
        sym = node.symbol
        if sym.is_global:
            self.globals[sym.ir_name] = sym.type
        value = self.visit(node.init) if node.init is not None else DEFAULT[node.type_name]
        self.emit('=', value, None, sym.ir_name)

    def visit_Assign(self, node: n.Assign) -> None:
        value = self.visit(node.value)
        self.emit('=', value, None, node.symbol.ir_name)

    def visit_Block(self, node: n.Block) -> None:
        for s in node.stmts:
            self.visit(s)

    def visit_If(self, node: n.If) -> None:
        l_else = self.new_label()
        self.cond_false(node.cond, l_else)
        self.visit(node.then_branch)
        if node.else_branch is None:
            self.emit('label', r=l_else)
            return
        l_end = self.new_label()
        self.emit('goto', r=l_end)
        self.emit('label', r=l_else)
        self.visit(node.else_branch)
        self.emit('label', r=l_end)

    def visit_While(self, node: n.While) -> None:
        l_start, l_end = self.new_label(), self.new_label()
        self.emit('label', r=l_start)
        self.cond_false(node.cond, l_end)
        self.visit(node.body)
        self.emit('goto', r=l_start)
        self.emit('label', r=l_end)

    def visit_Print(self, node: n.Print) -> None:
        self.emit('print', self.visit(node.value))

    def visit_Return(self, node: n.Return) -> None:
        self.emit('return', self.visit(node.value) if node.value is not None else None)

    def visit_ExprStmt(self, node: n.ExprStmt) -> None:
        self.call(node.expr, want_result=False)

    # ------------------------------------------------------------ condiciones
    def cond_false(self, e: n.Expr, label: str) -> None:
        """Salta a `label` si e es falsa; si es verdadera continúa."""
        if isinstance(e, n.Binary) and e.op == '&&':
            self.cond_false(e.left, label)
            self.cond_false(e.right, label)
        elif isinstance(e, n.Binary) and e.op == '||':
            l_true = self.new_label()
            self.cond_true(e.left, l_true)
            self.cond_false(e.right, label)
            self.emit('label', r=l_true)
        elif isinstance(e, n.Unary) and e.op == '!':
            self.cond_true(e.operand, label)
        else:
            self.emit('iffalse', self.visit(e), None, label)

    def cond_true(self, e: n.Expr, label: str) -> None:
        """Salta a `label` si e es verdadera; si es falsa continúa."""
        if isinstance(e, n.Binary) and e.op == '||':
            self.cond_true(e.left, label)
            self.cond_true(e.right, label)
        elif isinstance(e, n.Binary) and e.op == '&&':
            l_false = self.new_label()
            self.cond_false(e.left, l_false)
            self.cond_true(e.right, label)
            self.emit('label', r=l_false)
        elif isinstance(e, n.Unary) and e.op == '!':
            self.cond_false(e.operand, label)
        else:
            self.emit('iftrue', self.visit(e), None, label)

    # ------------------------------------------------------------ expresiones
    def visit_IntLiteral(self, node: n.IntLiteral) -> Operand:
        return node.value

    def visit_BoolLiteral(self, node: n.BoolLiteral) -> Operand:
        return node.value

    def visit_VarRef(self, node: n.VarRef) -> Operand:
        return node.symbol.ir_name

    def visit_Unary(self, node: n.Unary) -> Operand:
        a = self.visit(node.operand)
        t = self.new_temp()
        self.emit('neg' if node.op == '-' else 'not', a, None, t)
        return t

    def visit_Binary(self, node: n.Binary) -> Operand:
        if node.op in ('&&', '||'):
            # Valor booleano con cortocircuito: t = a; si decide, saltar; t = b.
            t = self.new_temp()
            l_end = self.new_label()
            self.emit('=', self.visit(node.left), None, t)
            self.emit('iffalse' if node.op == '&&' else 'iftrue', t, None, l_end)
            self.emit('=', self.visit(node.right), None, t)
            self.emit('label', r=l_end)
            return t
        a = self.visit(node.left)
        b = self.visit(node.right)
        t = self.new_temp()
        self.emit(node.op, a, b, t)
        return t

    def visit_Call(self, node: n.Call) -> Operand:
        return self.call(node, want_result=True)

    def call(self, node: n.Call, want_result: bool) -> Operand:
        # Primero se evalúan todos los argumentos; luego se emiten los param juntos,
        # para que una llamada anidada no se intercale con los param de la externa.
        values = [self.visit(a) for a in node.args]
        for v in values:
            self.emit('param', v)
        returns = node.symbol.type != 'void'
        t = self.new_temp() if (returns and want_result) else None
        self.emit('call', node.name, len(values), t)
        return t


def generate(program: n.Program) -> IRProgram:
    return IRGenerator().generate(program)
