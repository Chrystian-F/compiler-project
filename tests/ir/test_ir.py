"""Pruebas de la generación de código de tres direcciones (sin optimizar)."""
from minilang.driver import compile_source


def ir_main(src):
    r = compile_source(src, optimize_ir=False)
    assert r.ok, [str(d) for d in r.diagnostics]
    return [str(q).strip() for q in r.ir.get('main').code]


def test_expression_uses_one_temp_per_operation():
    assert ir_main('int a = 1; int b = a + 2 * a;') == [
        'a = 1', 't1 = 2 * a', 't2 = a + t1', 'b = t2']


def test_default_initialization():
    assert ir_main('int a; bool b;') == ['a = 0', 'b = false']


def test_if_else():
    assert ir_main('int a = 1; if (a > 0) print(1); else print(2);') == [
        'a = 1', 't1 = a > 0', 'ifFalse t1 goto L1', 'print 1', 'goto L2',
        'L1:', 'print 2', 'L2:']


def test_if_without_else():
    assert ir_main('int a = 1; if (a == 1) { print(a); }') == [
        'a = 1', 't1 = a == 1', 'ifFalse t1 goto L1', 'print a', 'L1:']


def test_while():
    assert ir_main('int i = 0; while (i < 3) { i = i + 1; }') == [
        'i = 0', 'L1:', 't1 = i < 3', 'ifFalse t1 goto L2', 't2 = i + 1', 'i = t2',
        'goto L1', 'L2:']


def test_nested_while_with_if():
    code = ir_main('int i = 0; while (i < 3) { if (i % 2 == 0) { print(i); } i = i + 1; }')
    assert code.count('goto L1') == 1 and 'ifFalse t3 goto L3' in code


def test_short_circuit_and_in_condition():
    assert ir_main('bool a = true; bool b = false; if (a && b) print(1);') == [
        'a = true', 'b = false', 'ifFalse a goto L1', 'ifFalse b goto L1', 'print 1', 'L1:']


def test_short_circuit_or_in_condition():
    assert ir_main('bool a = true; bool b = false; if (a || b) print(1);') == [
        'a = true', 'b = false', 'ifTrue a goto L2', 'ifFalse b goto L1', 'L2:', 'print 1', 'L1:']


def test_not_in_condition_inverts_jump():
    assert ir_main('bool a = true; while (!a) { a = true; }') == [
        'a = true', 'L1:', 'ifTrue a goto L2', 'a = true', 'goto L1', 'L2:']


def test_short_circuit_as_value():
    assert ir_main('bool a = true; bool b = false; bool c = a || b;') == [
        'a = true', 'b = false', 't1 = a', 'ifTrue t1 goto L1', 't1 = b', 'L1:', 'c = t1']


def test_unary():
    assert ir_main('int a = 1; int b = -a; bool c = !true;') == [
        'a = 1', 't1 = -a', 'b = t1', 't2 = !true', 'c = t2']


def test_function_call_and_return():
    r = compile_source('func int suma(int a, int b) { return a + b; } print(suma(1, suma(2, 3)));',
                       optimize_ir=False)
    main = [str(q).strip() for q in r.ir.get('main').code]
    assert main == ['param 2', 'param 3', 't1 = call suma, 2', 'param 1', 'param t1',
                    't2 = call suma, 2', 'print t2']
    suma = r.ir.get('suma')
    assert suma.params == ['a', 'b'] and [str(q).strip() for q in suma.code] == ['t1 = a + b', 'return t1']


def test_void_function_gets_implicit_return():
    r = compile_source('func void p() { print(1); } p();', optimize_ir=False)
    assert [str(q).strip() for q in r.ir.get('p').code] == ['print 1', 'return']
    assert [str(q).strip() for q in r.ir.get('main').code] == ['call p, 0']


def test_shadowed_variables_get_unique_ir_names():
    code = ir_main('int x = 1; { int x = 2; print(x); } print(x);')
    assert code == ['x = 1', 'x_1 = 2', 'print x_1', 'print x']


def test_quadruple_table_format():
    r = compile_source('int a = 1 + 2;', optimize_ir=False)
    table = r.ir.format_quads()
    assert 'op' in table and 'arg1' in table and 'resultado' in table
