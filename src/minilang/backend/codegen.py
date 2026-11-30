"""Generación de código objetivo: de la IR de tres direcciones al ensamblador de
la máquina de pila MLVM (ver docs/isa.md).

Cada cuádruplo se traduce de forma directa: se apilan los operandos, se aplica
la operación y se guarda el resultado. Las variables globales usan LOADG/STOREG;
parámetros, locales y temporales viven en el marco de la función (LOAD/STORE).
"""
from __future__ import annotations

from ..ir.tac import BINARY_OPS, IRFunction, IRProgram, Operand, fmt, is_const

OPCODES = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'MOD', '==': 'EQ', '!=': 'NE',
           '<': 'LT', '<=': 'LE', '>': 'GT', '>=': 'GE', 'neg': 'NEG', 'not': 'NOT'}


class CodeGenerator:
    def __init__(self, program: IRProgram):
        self.program = program
        self.globals = set(program.globals)
        self.returns = {f.name: f.returns_value for f in program.functions}
        self.out: list[str] = []

    def emit(self, text: str) -> None:
        self.out.append(f'    {text}')

    def push(self, x: Operand) -> None:
        if is_const(x):
            self.emit(f'PUSH {fmt(x)}')
        elif x in self.globals:
            self.emit(f'LOADG {x}')
        else:
            self.emit(f'LOAD {x}')

    def store(self, x: str) -> None:
        self.emit(f'STOREG {x}' if x in self.globals else f'STORE {x}')

    def generate(self) -> str:
        self.out.append('; MiniLang -> MLVM (máquina de pila). Generado automáticamente.')
        if self.globals:
            self.out.append('.globals ' + ' '.join(self.program.globals))
        for fn in self.program.functions:
            self.function(fn)
        return '\n'.join(self.out) + '\n'

    def function(self, fn: IRFunction) -> None:
        self.out.append('')
        self.out.append(f'.func {fn.name} {len(fn.params)} {1 if fn.returns_value else 0}')
        if fn.params:
            self.out.append('.params ' + ' '.join(fn.params))
        for q in fn.code:
            if q.op != 'label':
                self.out.append(f'    ; {str(q).strip()}')
            op = q.op
            if op == '=':
                self.push(q.arg1)
                self.store(q.result)
            elif op in BINARY_OPS:
                self.push(q.arg1)
                self.push(q.arg2)
                self.emit(OPCODES[op])
                self.store(q.result)
            elif op in ('neg', 'not'):
                self.push(q.arg1)
                self.emit(OPCODES[op])
                self.store(q.result)
            elif op == 'label':
                self.out.append(f'{q.result}:')
            elif op == 'goto':
                self.emit(f'JMP {q.result}')
            elif op == 'iffalse':
                self.push(q.arg1)
                self.emit(f'JZ {q.result}')
            elif op == 'iftrue':
                self.push(q.arg1)
                self.emit(f'JNZ {q.result}')
            elif op == 'param':
                self.push(q.arg1)
            elif op == 'call':
                self.emit(f'CALL {q.arg1} {q.arg2}')
                if q.result is not None:
                    self.store(q.result)
                elif self.returns[q.arg1]:
                    self.emit('POP')          # valor de retorno no usado
            elif op == 'return':
                if q.arg1 is None:
                    self.emit('RET')
                else:
                    self.push(q.arg1)
                    self.emit('RETV')
            elif op == 'print':
                self.push(q.arg1)
                self.emit('PRINT')
            else:
                raise ValueError(f'cuádruplo desconocido: {q}')
        if fn.name == 'main':
            self.emit('HALT')
        self.out.append('.end')


def generate_asm(program: IRProgram) -> str:
    return CodeGenerator(program).generate()
