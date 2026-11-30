"""Orquestación de las fases. Cada fase recibe la salida de la anterior; si una
fase reporta errores, las siguientes no se ejecutan (sus entradas no serían
confiables), pero dentro de cada fase se reportan todos los errores posibles.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .ast.nodes import Program
from .backend.codegen import generate_asm
from .errors import DiagnosticBag
from .ir.generator import generate
from .ir.tac import IRProgram
from .lexer.lexer import Lexer
from .lexer.tokens import Token
from .optimizer.optimizer import OptimizationReport, optimize
from .parser.parser import Parser
from .semantic.checker import SemanticChecker
from .semantic.symbols import SymbolTable


@dataclass
class CompileResult:
    source: str
    diagnostics: DiagnosticBag = field(default_factory=DiagnosticBag)
    failed_phase: str | None = None
    tokens: list[Token] | None = None
    ast: Program | None = None
    symbols: SymbolTable | None = None
    ir: IRProgram | None = None
    ir_opt: IRProgram | None = None
    opt_report: OptimizationReport | None = None
    asm: str | None = None

    @property
    def ok(self) -> bool:
        return self.failed_phase is None


def compile_source(source: str, optimize_ir: bool = True) -> CompileResult:
    r = CompileResult(source)

    lexer = Lexer(source, r.diagnostics)
    r.tokens = lexer.scan_tokens()
    if r.diagnostics:
        r.failed_phase = 'léxico'
        return r

    parser = Parser(r.tokens, r.diagnostics)
    r.ast = parser.parse()
    if r.diagnostics:
        r.failed_phase = 'sintáctico'
        return r

    checker = SemanticChecker(r.diagnostics)
    checker.visit(r.ast)
    r.symbols = checker.table
    if r.diagnostics:
        r.failed_phase = 'semántico'
        return r

    r.ir = generate(r.ast)
    if optimize_ir:
        r.ir_opt, r.opt_report = optimize(r.ir)
    target = r.ir_opt if optimize_ir else r.ir
    r.asm = generate_asm(target)
    return r
