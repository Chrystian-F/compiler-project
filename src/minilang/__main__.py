"""Interfaz de línea de comandos del compilador de MiniLang.

Uso:  python compilar.py <archivo.mini> [opciones]

Sin opciones compila (con optimización) y ejecuta el programa.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ast.printer import format_tree, to_dot
from .backend.vm import run_asm
from .driver import compile_source
from .errors import MiniLangRuntimeError


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog='compilar.py',
        description='Compilador de MiniLang: léxico, sintáctico, AST, semántico, IR, optimización y código para MLVM.')
    p.add_argument('archivo', help='programa fuente .mini')
    p.add_argument('--tokens', action='store_true', help='muestra la secuencia de tokens')
    p.add_argument('--ast', action='store_true', help='muestra el AST como árbol')
    p.add_argument('--ast-dot', action='store_true', help='muestra el AST en formato Graphviz DOT')
    p.add_argument('--symbols', action='store_true', help='muestra la tabla de símbolos')
    p.add_argument('--ir', action='store_true', help='muestra el código de tres direcciones (sin optimizar)')
    p.add_argument('--quads', action='store_true', help='muestra la IR como tabla de cuádruplos')
    p.add_argument('--opt', action='store_true', help='muestra la IR optimizada y el reporte de optimización')
    p.add_argument('--asm', action='store_true', help='muestra el código objetivo (ensamblador MLVM)')
    p.add_argument('--run', action='store_true', help='ejecuta el programa en la máquina virtual')
    p.add_argument('--all', action='store_true', help='muestra todas las fases y ejecuta')
    p.add_argument('--no-opt', action='store_true', help='genera el código objetivo sin optimizar la IR')
    p.add_argument('-o', '--out', metavar='DIR', help='guarda todos los artefactos en DIR')
    return p


def section(title: str, body: str) -> None:
    print(f'\n===== {title} =====')
    print(body)


def write_artifacts(result, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'tokens.txt').write_text('\n'.join(t.compact() for t in result.tokens) + '\n', encoding='utf-8')
    (out_dir / 'ast.txt').write_text(format_tree(result.ast) + '\n', encoding='utf-8')
    (out_dir / 'ast.dot').write_text(to_dot(result.ast) + '\n', encoding='utf-8')
    (out_dir / 'simbolos.txt').write_text(result.symbols.format() + '\n', encoding='utf-8')
    (out_dir / 'ir.txt').write_text(result.ir.format() + '\n', encoding='utf-8')
    (out_dir / 'cuadruplos.txt').write_text(result.ir.format_quads() + '\n', encoding='utf-8')
    if result.ir_opt is not None:
        (out_dir / 'ir_optimizada.txt').write_text(
            result.ir_opt.format() + '\n\n' + result.opt_report.format() + '\n', encoding='utf-8')
    (out_dir / 'programa.asm').write_text(result.asm, encoding='utf-8')


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    args = build_arg_parser().parse_args(argv)
    path = Path(args.archivo)
    if not path.is_file():
        print(f"error: no existe el archivo '{path}'", file=sys.stderr)
        return 3
    source = path.read_text(encoding='utf-8')
    result = compile_source(source, optimize_ir=not args.no_opt)

    show_any = any([args.tokens, args.ast, args.ast_dot, args.symbols, args.ir, args.quads,
                    args.opt, args.asm, args.all])
    a = args.all

    if (args.tokens or a) and result.tokens is not None:
        section('TOKENS', '\n'.join(t.compact() for t in result.tokens))
    if (args.ast or a) and result.ast is not None and result.ok:
        section('AST', format_tree(result.ast))
    if args.ast_dot and result.ast is not None and result.ok:
        section('AST (DOT)', to_dot(result.ast))
    if (args.symbols or a) and result.symbols is not None:
        section('TABLA DE SÍMBOLOS', result.symbols.format())
    if (args.ir or a) and result.ir is not None:
        section('CÓDIGO DE TRES DIRECCIONES', result.ir.format())
    if args.quads and result.ir is not None:
        section('CUÁDRUPLOS', result.ir.format_quads())
    if (args.opt or a) and result.ir_opt is not None:
        section('IR OPTIMIZADA', result.ir_opt.format())
        section('REPORTE DE OPTIMIZACIÓN', result.opt_report.format())
    if (args.asm or a) and result.asm is not None:
        section('CÓDIGO OBJETIVO (MLVM)', result.asm.rstrip())

    if not result.ok:
        print(f'\nCompilación fallida en la fase {result.failed_phase}: {len(result.diagnostics)} error(es).',
              file=sys.stderr)
        for d in result.diagnostics:
            print(d, file=sys.stderr)
        return 1

    if args.out:
        write_artifacts(result, Path(args.out))
        print(f'Artefactos guardados en {args.out}')

    if args.run or a or not show_any:
        if show_any:
            print('\n===== EJECUCIÓN =====')
        try:
            run_asm(result.asm, echo=True)
        except MiniLangRuntimeError as e:
            print(f'Error de ejecución: {e}', file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
