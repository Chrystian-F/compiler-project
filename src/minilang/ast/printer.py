"""Impresión del AST: árbol con sangría y exportación a Graphviz DOT."""
from __future__ import annotations

from . import nodes as n
from .visitor import Visitor


def _ty(e: n.Expr) -> str:
    return f' : {e.ty}' if e.ty else ''


def label(node: n.Node) -> str:
    """Etiqueta de una línea para cada nodo (compartida por ambos formatos)."""
    match node:
        case n.Program():
            return 'Program'
        case n.FuncDecl():
            ps = ', '.join(f'{p.type_name} {p.name}' for p in node.params)
            return f'FuncDecl {node.return_type} {node.name}({ps})'
        case n.VarDecl():
            return f'VarDecl {node.type_name} {node.name}'
        case n.Assign():
            return f'Assign {node.name}'
        case n.Block():
            return 'Block'
        case n.If():
            return 'If'
        case n.While():
            return 'While'
        case n.Print():
            return 'Print'
        case n.Return():
            return 'Return'
        case n.ExprStmt():
            return 'ExprStmt'
        case n.IntLiteral():
            return f'Int {node.value}{_ty(node)}'
        case n.BoolLiteral():
            return f"Bool {'true' if node.value else 'false'}{_ty(node)}"
        case n.VarRef():
            return f'Var {node.name}{_ty(node)}'
        case n.Unary():
            return f'Unary {node.op}{_ty(node)}'
        case n.Binary():
            return f'Binary {node.op}{_ty(node)}'
        case n.Call():
            return f'Call {node.name}{_ty(node)}'
    return type(node).__name__


def children(node: n.Node) -> list[tuple[str, n.Node]]:
    """Hijos con un rol opcional (p. ej. 'cond', 'then')."""
    match node:
        case n.Program():
            return [('', it) for it in node.items]
        case n.FuncDecl():
            return [('', node.body)]
        case n.VarDecl():
            return [('init', node.init)] if node.init else []
        case n.Assign():
            return [('', node.value)]
        case n.Block():
            return [('', s) for s in node.stmts]
        case n.If():
            out = [('cond', node.cond), ('then', node.then_branch)]
            if node.else_branch:
                out.append(('else', node.else_branch))
            return out
        case n.While():
            return [('cond', node.cond), ('body', node.body)]
        case n.Print():
            return [('', node.value)]
        case n.Return():
            return [('', node.value)] if node.value else []
        case n.ExprStmt():
            return [('', node.expr)]
        case n.Unary():
            return [('', node.operand)]
        case n.Binary():
            return [('', node.left), ('', node.right)]
        case n.Call():
            return [(f'arg{i}', a) for i, a in enumerate(node.args)]
    return []


def format_tree(node: n.Node) -> str:
    lines: list[str] = []

    def walk(nd: n.Node, prefix: str, is_last: bool, role: str, root: bool) -> None:
        tag = f'{role}: ' if role else ''
        if root:
            lines.append(label(nd))
            child_prefix = ''
        else:
            lines.append(f"{prefix}{'└── ' if is_last else '├── '}{tag}{label(nd)}")
            child_prefix = prefix + ('    ' if is_last else '│   ')
        kids = children(nd)
        for i, (r, k) in enumerate(kids):
            walk(k, child_prefix, i == len(kids) - 1, r, False)

    walk(node, '', True, '', True)
    return '\n'.join(lines)


def to_dot(node: n.Node) -> str:
    out = ['digraph AST {', '  node [shape=box, fontname="Helvetica"];', '  edge [fontname="Helvetica", fontsize=10];']
    counter = [0]

    def walk(nd: n.Node) -> str:
        counter[0] += 1
        me = f'n{counter[0]}'
        text = label(nd).replace('"', '\\"')
        out.append(f'  {me} [label="{text}"];')
        for role, k in children(nd):
            kid = walk(k)
            edge = f' [label="{role}"]' if role else ''
            out.append(f'  {me} -> {kid}{edge};')
        return me

    walk(node)
    out.append('}')
    return '\n'.join(out)


class AstPrinter(Visitor):
    """Envoltura con la interfaz Visitor por si se quiere extender la impresión."""

    def visit_Program(self, node: n.Program) -> str:
        return format_tree(node)
