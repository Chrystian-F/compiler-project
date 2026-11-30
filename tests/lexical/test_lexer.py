"""Pruebas del analizador léxico.

Las ocho primeras provienen del contrato de la Práctica Evaluable 2 (solución
de referencia del prof. Carmona), adaptadas a errores con código y posición.
"""
from minilang.lexer.lexer import scan_tokens
from minilang.lexer.tokens import TokenType as T


def types(src):
    tokens, errors = scan_tokens(src)
    return [t.type for t in tokens if t.type != T.EOF], errors


# ------------------------------------------------ contrato de la Práctica Evaluable 2
def test_keywords_vs_identifiers():
    ts, errors = types('if if2 while while1 true false')
    assert not errors
    assert ts == [T.KW_IF, T.ID, T.KW_WHILE, T.ID, T.BOOL_LITERAL, T.BOOL_LITERAL]


def test_compound_operators():
    ts, errors = types('a>=10 b==20 c!=0 d<=1')
    assert not errors
    assert ts == [T.ID, T.GE, T.INT_LITERAL, T.ID, T.EQ, T.INT_LITERAL,
                  T.ID, T.NE, T.INT_LITERAL, T.ID, T.LE, T.INT_LITERAL]


def test_line_comment_ignored():
    ts, errors = types('x=1; // comentario\ny=2;')
    assert not errors
    assert ts == [T.ID, T.ASSIGN, T.INT_LITERAL, T.SEMICOLON] * 2


def test_block_comment_ignored():
    ts, errors = types('x=1; /* comentario\n multilinea */ y=2;')
    assert not errors
    assert ts == [T.ID, T.ASSIGN, T.INT_LITERAL, T.SEMICOLON] * 2


def test_unclosed_block_comment_reports_error():
    _, errors = scan_tokens('/* comentario')
    assert errors.codes() == ['LEX004'] and 'sin cerrar' in str(errors.items[0])


def test_illegal_character_reports_position():
    _, errors = scan_tokens('x @ y')
    d = errors.items[0]
    assert d.codigo == 'LEX001' and '@' in d.mensaje and (d.linea, d.columna) == (1, 3)


def test_leading_zero_policy():
    _, errors = scan_tokens('x = 01;')
    assert errors.codes() == ['LEX002'] and 'cero inicial' in errors.items[0].mensaje


def test_eof_always_emitted():
    tokens, _ = scan_tokens('')
    assert len(tokens) == 1 and tokens[-1].type == T.EOF


# ------------------------------------------------ extensiones de MiniLang v2
def test_logical_operators_and_modulo():
    ts, errors = types('a && !b || c % 2')
    assert not errors
    assert ts == [T.ID, T.AND, T.NOT, T.ID, T.OR, T.ID, T.PERCENT, T.INT_LITERAL]


def test_function_keywords():
    ts, errors = types('func void f() { return; }')
    assert not errors
    assert ts[:2] == [T.KW_FUNC, T.KW_VOID] and T.KW_RETURN in ts


def test_bang_alone_is_not_and_bang_equal_is_ne():
    ts, _ = types('!a != b')
    assert ts == [T.NOT, T.ID, T.NE, T.ID]


def test_case_sensitive():
    ts, _ = types('TRUE If int Int')
    assert ts == [T.ID, T.ID, T.KW_INT, T.ID]


def test_literal_attributes():
    tokens, _ = scan_tokens('2048 true false 0')
    assert [t.literal for t in tokens[:-1]] == [2048, True, False, 0]


def test_positions_line_and_column():
    tokens, _ = scan_tokens('int x;\n  print(x);')
    pr = tokens[3]
    assert pr.type == T.KW_PRINT and (pr.line, pr.column) == (2, 3)


def test_minus_is_separate_from_number():
    ts, _ = types('-10 a-b')
    assert ts == [T.MINUS, T.INT_LITERAL, T.ID, T.MINUS, T.ID]


def test_single_ampersand_and_pipe_are_errors():
    _, errors = scan_tokens('a & b | c')
    assert errors.codes() == ['LEX003', 'LEX003']


def test_integer_out_of_range():
    _, errors = scan_tokens('x = 2147483648;')
    assert errors.codes() == ['LEX005']


def test_reports_several_errors_and_continues():
    tokens, errors = scan_tokens('int a = 01;\nint b = 3 # 4;\nbool c = $;')
    assert errors.codes() == ['LEX002', 'LEX001', 'LEX001']
    assert [d.linea for d in errors] == [1, 2, 3]
    assert tokens[-1].type == T.EOF


def test_digit_then_letters_is_two_tokens():
    ts, _ = types('2x 9dato')
    assert ts == [T.INT_LITERAL, T.ID, T.INT_LITERAL, T.ID]
