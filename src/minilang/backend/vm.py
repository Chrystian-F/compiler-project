"""MLVM: máquina virtual de pila que carga y ejecuta el ensamblador generado.

Modelo de memoria:
- pila de operandos única;
- memoria global (nombre -> valor);
- pila de marcos de activación; cada marco guarda la función, el contador de
  programa y sus variables locales (parámetros, locales y temporales).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..errors import MiniLangRuntimeError
from ..semantics_ops import eval_binary, eval_unary, format_value

BINARY = {'ADD': '+', 'SUB': '-', 'MUL': '*', 'DIV': '/', 'MOD': '%', 'EQ': '==', 'NE': '!=',
          'LT': '<', 'LE': '<=', 'GT': '>', 'GE': '>='}
UNARY = {'NEG': 'neg', 'NOT': 'not'}
MAX_FRAMES = 2000


@dataclass
class Function:
    name: str
    nparams: int
    returns: bool
    params: list[str] = field(default_factory=list)
    code: list[tuple[str, list[str]]] = field(default_factory=list)
    labels: dict[str, int] = field(default_factory=dict)


@dataclass
class Frame:
    fn: Function
    pc: int = 0
    locals: dict[str, object] = field(default_factory=dict)


def parse_value(text: str):
    if text == 'true':
        return True
    if text == 'false':
        return False
    return int(text)


def load(asm: str) -> tuple[dict[str, Function], list[str]]:
    functions: dict[str, Function] = {}
    globals_: list[str] = []
    current: Function | None = None
    for raw in asm.splitlines():
        line = raw.split(';', 1)[0].strip()
        if not line:
            continue
        if line.startswith('.globals'):
            globals_ = line.split()[1:]
        elif line.startswith('.func'):
            _, name, nparams, ret = line.split()
            current = Function(name, int(nparams), ret == '1')
            functions[name] = current
        elif line.startswith('.params'):
            current.params = line.split()[1:]
        elif line == '.end':
            current = None
        elif line.endswith(':'):
            current.labels[line[:-1]] = len(current.code)
        else:
            parts = line.split()
            current.code.append((parts[0], parts[1:]))
    return functions, globals_


class VM:
    def __init__(self, asm: str, max_steps: int | None = None):
        self.functions, global_names = load(asm)
        self.globals: dict[str, object] = {g: None for g in global_names}
        self.stack: list[object] = []
        self.frames: list[Frame] = []
        self.output: list[str] = []
        self.max_steps = max_steps
        self.steps = 0

    def pop(self):
        if not self.stack:
            raise MiniLangRuntimeError('pila de operandos vacía')
        return self.stack.pop()

    def run(self, echo: bool = False) -> list[str]:
        self.frames.append(Frame(self.functions['main']))
        while self.frames:
            frame = self.frames[-1]
            fn = frame.fn
            if frame.pc >= len(fn.code):
                raise MiniLangRuntimeError(f"la función '{fn.name}' terminó sin instrucción RET")
            op, args = fn.code[frame.pc]
            frame.pc += 1
            self.steps += 1
            if self.max_steps is not None and self.steps > self.max_steps:
                raise MiniLangRuntimeError(f'se excedió el límite de {self.max_steps} instrucciones')
            if op == 'PUSH':
                self.stack.append(parse_value(args[0]))
            elif op == 'LOAD':
                if args[0] not in frame.locals:
                    raise MiniLangRuntimeError(f"variable '{args[0]}' sin valor")
                self.stack.append(frame.locals[args[0]])
            elif op == 'STORE':
                frame.locals[args[0]] = self.pop()
            elif op == 'LOADG':
                if self.globals.get(args[0]) is None:
                    raise MiniLangRuntimeError(f"variable global '{args[0]}' sin valor")
                self.stack.append(self.globals[args[0]])
            elif op == 'STOREG':
                self.globals[args[0]] = self.pop()
            elif op == 'POP':
                self.pop()
            elif op in BINARY:
                b, a = self.pop(), self.pop()
                if op in ('DIV', 'MOD') and b == 0:
                    raise MiniLangRuntimeError('división entre cero')
                self.stack.append(eval_binary(BINARY[op], a, b))
            elif op in UNARY:
                self.stack.append(eval_unary(UNARY[op], self.pop()))
            elif op == 'JMP':
                frame.pc = fn.labels[args[0]]
            elif op == 'JZ':
                if self.pop() is False:
                    frame.pc = fn.labels[args[0]]
            elif op == 'JNZ':
                if self.pop() is True:
                    frame.pc = fn.labels[args[0]]
            elif op == 'CALL':
                callee = self.functions[args[0]]
                n = int(args[1])
                values = [self.pop() for _ in range(n)][::-1]
                if len(self.frames) >= MAX_FRAMES:
                    raise MiniLangRuntimeError(f'desbordamiento de la pila de llamadas (más de {MAX_FRAMES} marcos)')
                self.frames.append(Frame(callee, 0, dict(zip(callee.params, values))))
            elif op == 'RET':
                self.frames.pop()
            elif op == 'RETV':
                value = self.pop()
                self.frames.pop()
                self.stack.append(value)
            elif op == 'PRINT':
                text = format_value(self.pop())
                self.output.append(text)
                if echo:
                    print(text, flush=True)
            elif op == 'HALT':
                break
            else:
                raise MiniLangRuntimeError(f'instrucción desconocida {op}')
        return self.output


def run_asm(asm: str, echo: bool = False, max_steps: int | None = None) -> list[str]:
    return VM(asm, max_steps).run(echo)
