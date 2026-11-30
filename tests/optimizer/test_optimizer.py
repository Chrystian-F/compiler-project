"""Pruebas del optimizador: cada pasada por separado (antes/después) y
equivalencia observable entre el programa optimizado y el original."""
from pathlib import Path

import pytest

from minilang.backend.codegen import generate_asm
from minilang.backend.vm import run_asm
from minilang.driver import compile_source
from minilang.ir.tac import Quad
from minilang.optimizer.basic_blocks import split_blocks
from minilang.optimizer.constant_folding import fold
from minilang.optimizer.dead_code import (remove_dead_temps, remove_redundant_jumps,
                                          remove_unreachable, remove_unused_labels)
from minilang.optimizer.propagation import propagate

ROOT = Path(__file__).resolve().parents[2]


def text(code):
    return [str(q).strip() for q in code]


# ------------------------------------------------ bloques básicos
def test_basic_block_partition():
    code = [Quad('=', 0, None, 'i'), Quad('label', result='L1'), Quad('<', 'i', 3, 't1'),
            Quad('iffalse', 't1', None, 'L2'), Quad('+', 'i', 1, 'i'), Quad('goto', result='L1'),
            Quad('label', result='L2'), Quad('print', 'i')]
    blocks = split_blocks(code)
    assert [len(b.code) for b in blocks] == [1, 3, 2, 2]
    assert blocks[1].succ == [3, 2] and blocks[2].succ == [1]


# ------------------------------------------------ plegado de constantes
def test_constant_folding():
    code, ch = fold([Quad('*', 2, 3, 't1'), Quad('<', 4, 5, 't2'), Quad('neg', 7, None, 't3'),
                     Quad('/', -7, 2, 't4'), Quad('not', True, None, 't5')])
    assert text(code) == ['t1 = 6', 't2 = true', 't3 = -7', 't4 = -3', 't5 = false'] and ch == 5


def test_algebraic_identities():
    code, _ = fold([Quad('+', 'x', 0, 't1'), Quad('*', 1, 'x', 't2'), Quad('*', 'x', 0, 't3'),
                    Quad('-', 'x', 0, 't4')])
    assert text(code) == ['t1 = x', 't2 = x', 't3 = 0', 't4 = x']


def test_division_by_constant_zero_is_not_folded():
    code, ch = fold([Quad('/', 10, 0, 't1'), Quad('%', 3, 0, 't2')])
    assert text(code) == ['t1 = 10 / 0', 't2 = 3 % 0'] and ch == 0


def test_constant_conditions():
    code, _ = fold([Quad('iffalse', False, None, 'L1'), Quad('iffalse', True, None, 'L2'),
                    Quad('iftrue', True, None, 'L3')])
    assert text(code) == ['goto L1', 'goto L3']


# ------------------------------------------------ propagación
def test_constant_and_copy_propagation():
    code, _ = propagate([Quad('=', 5, None, 'a'), Quad('=', 'a', None, 'b'), Quad('+', 'b', 1, 't1'),
                         Quad('print', 't1')], set())
    assert text(code) == ['a = 5', 'b = 5', 't1 = 5 + 1', 'print t1']


def test_propagation_killed_by_reassignment():
    code, _ = propagate([Quad('=', 'x', None, 'y'), Quad('=', 1, None, 'x'), Quad('print', 'y')], set())
    assert text(code) == ['y = x', 'x = 1', 'print y']


def test_propagation_stops_at_block_boundary():
    code, _ = propagate([Quad('=', 1, None, 'a'), Quad('label', result='L1'), Quad('print', 'a')], set())
    assert text(code)[-1] == 'print a'


def test_call_invalidates_globals_only():
    code, _ = propagate([Quad('=', 1, None, 'g'), Quad('=', 2, None, 'loc'), Quad('call', 'f', 0, None),
                         Quad('print', 'g'), Quad('print', 'loc')], {'g'})
    assert text(code)[-2:] == ['print g', 'print 2']


# ------------------------------------------------ código muerto
def test_unreachable_code_after_goto():
    code, removed = remove_unreachable([Quad('goto', result='L1'), Quad('print', 1), Quad('label', result='L1'),
                                        Quad('print', 2)])
    assert text(code) == ['goto L1', 'L1:', 'print 2'] and removed == 1


def test_redundant_jump_and_unused_label():
    code, _ = remove_redundant_jumps([Quad('goto', result='L1'), Quad('label', result='L1'), Quad('print', 1)])
    code, _ = remove_unused_labels(code)
    assert text(code) == ['print 1']


def test_dead_temps_removed_but_calls_kept():
    code, _ = remove_dead_temps([Quad('+', 'a', 1, 't1'), Quad('call', 'f', 0, 't2'),
                                 Quad('/', 'a', 'b', 't3'), Quad('print', 'a')])
    assert text(code) == ['call f, 0', 't3 = a / b', 'print a']


def test_whole_pipeline_reduces_instructions():
    r = compile_source('int k = 2 * 3 + 4; if (k > 100) { print(0); } else { print(k); }')
    assert r.opt_report.after < r.opt_report.before
    assert text(r.ir_opt.get('main').code) == ['k = 10', 'print 10']


def test_runtime_division_by_zero_survives_optimization():
    r = compile_source('print(10 / 0);')
    assert 't1 = 10 / 0' in text(r.ir_opt.get('main').code)


# ------------------------------------------------ equivalencia observable
PROGRAMS = sorted(p for p in (ROOT / 'examples').glob('*.mini')
                  if not p.name.startswith(('errores', 'div_cero')))


@pytest.mark.parametrize('path', PROGRAMS, ids=lambda p: p.stem)
def test_optimized_program_has_same_output(path):
    src = path.read_text(encoding='utf-8')
    plain = compile_source(src, optimize_ir=False)
    opt = compile_source(src, optimize_ir=True)
    assert run_asm(generate_asm(plain.ir), max_steps=2_000_000) == run_asm(opt.asm, max_steps=2_000_000)
