"""Pruebas del analizador sintáctico y del AST."""
import pytest

from minilang.ast import nodes as n
from minilang.ast.printer import format_tree, to_dot
from minilang.lexer.lexer import scan_tokens
from minilang.parser.parser import parse


def parse_src(src):
    tokens, lex_errors = scan_tokens(src)
    assert not lex_errors
    return parse(tokens)


def expr_of(src):
    program, errors = parse_src(f'print({src});')
    assert not errors, [str(d) for d in errors]
    return program.body[0].value


def prefix(e):
    if isinstance(e, n.Binary):
        return f'({e.op} {prefix(e.left)} {prefix(e.right)})'
    if isinstance(e, n.Unary):
        return f'({e.op} {prefix(e.operand)})'
    if isinstance(e, n.IntLiteral):
        return str(e.value)
    if isinstance(e, n.BoolLiteral):
        return 'true' if e.value else 'false'
    if isinstance(e, n.VarRef):
        return e.name
    if isinstance(e, n.Call):
        return f"{e.name}({' '.join(prefix(a) for a in e.args)})"
    raise AssertionError(e)


# ------------------------------------------------ precedencia y asociatividad
@pytest.mark.parametrize('src, expected', [
    ('1 + 2 * 3', '(+ 1 (* 2 3))'),
    ('(1 + 2) * 3', '(* (+ 1 2) 3)'),
    ('8 - 3 - 2', '(- (- 8 3) 2)'),
    ('a / b * c % d', '(% (* (/ a b) c) d)'),
    ('a || b && c', '(|| a (&& b c))'),
    ('a && b || c && d', '(|| (&& a b) (&& c d))'),
    ('a == b && c != d', '(&& (== a b) (!= c d))'),
    ('a + 1 < b * 2', '(< (+ a 1) (* b 2))'),
    ('- - x', '(- (- x))'),
    ('!a && b', '(&& (! a) b)'),
    ('-a * b', '(* (- a) b)'),
    ('f(1, g(2) + 3)', 'f(1 (+ g(2) 3))'),
])
def test_precedence_and_associativity(src, expected):
    assert prefix(expr_of(src)) == expected


def test_dangling_else_binds_to_nearest_if():
    program, errors = parse_src('if (a) if (b) print(1); else print(2);')
    assert not errors
    outer = program.body[0]
    assert outer.else_branch is None
    assert isinstance(outer.then_branch, n.If) and outer.then_branch.else_branch is not None


def test_nested_blocks_and_statements():
    program, errors = parse_src('{ int x = 1; { while (x < 3) { x = x + 1; } } print(x); }')
    assert not errors
    outer = program.body[0]
    assert isinstance(outer, n.Block) and isinstance(outer.stmts[1], n.Block)


def test_function_declaration():
    program, errors = parse_src('func int suma(int a, int b) { return a + b; } print(suma(1, 2));')
    assert not errors
    f = program.functions[0]
    assert (f.return_type, f.name, [p.name for p in f.params]) == ('int', 'suma', ['a', 'b'])
    assert len(program.body) == 1 and program.items[0] is f


def test_void_function_and_call_statement():
    program, errors = parse_src('func void hola() { print(1); return; } hola();')
    assert not errors
    assert isinstance(program.body[0], n.ExprStmt)


def test_ast_printers_produce_tree_and_dot():
    program, _ = parse_src('int x = 1 + 2;')
    tree = format_tree(program)
    assert 'VarDecl int x' in tree and 'Binary +' in tree
    dot = to_dot(program)
    assert dot.startswith('digraph AST') and '->' in dot


# ------------------------------------------------ errores
@pytest.mark.parametrize('src, code', [
    ('int x = ;', 'SIN002'),
    ('int y = 5', 'SIN001'),
    ('if (x > 1 { print(x); }', 'SIN001'),
    ('x + 1;', 'SIN003'),
    ('else print(1);', 'SIN003'),
    ('print(3 + 4;', 'SIN001'),
    ('while x < 3 { }', 'SIN001'),
    ('if (a < b < c) print(1);', 'SIN004'),
    ('{ func int f() { return 1; } }', 'SIN005'),
    ('func f() { }', 'SIN001'),
    ('}', 'SIN003'),
])
def test_invalid_programs(src, code):
    _, errors = parse_src(src)
    assert code in errors.codes(), [str(d) for d in errors]


def test_error_has_line_and_column():
    _, errors = parse_src('int a = 1;\nint b = ;')
    d = errors.items[0]
    assert (d.linea, d.columna) == (2, 9)


def test_recovery_reports_errors_on_different_lines():
    src = 'int x = ;\nint y = 5\nprint(y);\nwhile (true) { x = x + ; }\nprint(x);'
    _, errors = parse_src(src)
    assert [d.linea for d in errors] == [1, 3, 4]


def test_missing_semicolon_does_not_cascade():
    _, errors = parse_src('int a = 1\nint b = 2\nprint(a);')
    assert len(errors) == 2
