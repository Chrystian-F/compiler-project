"""Pruebas del analizador semántico: una por código de error del catálogo
(docs/catalogo-errores.md) y casos válidos de alcance."""
import pytest

from minilang.driver import compile_source


def sem_codes(src):
    r = compile_source(src)
    assert r.failed_phase in (None, 'semántico'), [str(d) for d in r.diagnostics]
    return r.diagnostics.codes()


@pytest.mark.parametrize('src, code', [
    ('x = 1;', 'SEM001'),
    ('print(y);', 'SEM001'),
    ('int a; int a;', 'SEM002'),
    ('func int f() { return 1; } func int f() { return 2; }', 'SEM002'),
    ('func int f(int a, int a) { return a; }', 'SEM002'),
    ('int a = true;', 'SEM003'),
    ('bool b; b = 3;', 'SEM003'),
    ('int a = 1 + true;', 'SEM004'),
    ('bool b = 1 && true;', 'SEM004'),
    ('bool b = !5;', 'SEM004'),
    ('int a = -true;', 'SEM004'),
    ('bool b = 1 == true;', 'SEM004'),
    ('if (1) print(1);', 'SEM005'),
    ('while (0 + 1) print(1);', 'SEM005'),
    ('print(f(1));', 'SEM006'),
    ('func int f(int a) { return a; } print(f());', 'SEM007'),
    ('func int f(int a) { return a; } print(f(true));', 'SEM008'),
    ('func void f() { return 1; }', 'SEM009'),
    ('func int f() { return; }', 'SEM009'),
    ('func int f() { return false; }', 'SEM009'),
    ('return 1;', 'SEM010'),
    ('func int f(int a) { if (a > 0) { return 1; } }', 'SEM011'),
    ('func int f() { return 1; } int x = f;', 'SEM012'),
    ('int x; x(1);', 'SEM012'),
    ('func int f() { return 1; } f = 2;', 'SEM012'),
    ('func void f() { } print(f());', 'SEM013'),
])
def test_each_error_code(src, code):
    assert code in sem_codes(src)


def test_errors_have_position():
    r = compile_source('int a = 1;\nprint(b);')
    d = r.diagnostics.items[0]
    assert (d.codigo, d.linea, d.columna) == ('SEM001', 2, 7)


def test_reports_many_errors_in_one_run():
    codes = sem_codes('x = 1;\nint a = true;\nif (3) print(1);\nreturn 2;')
    assert codes == ['SEM001', 'SEM003', 'SEM005', 'SEM010']


def test_no_cascade_from_undeclared_operand():
    assert sem_codes('int a = w + 1 * 2;') == ['SEM001']


# ------------------------------------------------ programas válidos
@pytest.mark.parametrize('src', [
    'int x = 1; { int x = 2; print(x); } print(x);',                         # sombreado
    'int x = 1; if (true) { bool x = false; print(x); }',                    # otro tipo en bloque interno
    'func int f(int n) { if (n < 1) { return 0; } return f(n - 1); }',       # recursión
    'print(g()); func int g() { return 1; }',                                # llamada adelantada
    'func int f(int a) { if (a > 0) { return 1; } else { return 2; } }',     # return en ambas ramas
    'int g = 0; func void inc() { g = g + 1; } inc();',                       # global en función
    'func void p(int a, bool b) { print(a); print(b); } p(1, true);',
])
def test_valid_programs(src):
    assert sem_codes(src) == []


def test_symbol_table_records_scopes():
    r = compile_source('int x = 1; func int f(int a) { int y = a; return y; } { int z = 2; }')
    table = r.symbols.format()
    assert 'función f' in table and 'param' in table and 'bloque#' in table


def test_ast_is_annotated_with_types():
    r = compile_source('int a = 1; bool b = a < 2;')
    decl = r.ast.body[1]
    assert decl.init.ty == 'bool' and decl.init.left.ty == 'int'
