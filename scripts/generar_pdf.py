"""Arma docs/documento-tecnico.md a partir de docs/*.md y docs/documento/*.md
en el orden de la sección 6.2 de la guía, y lo convierte a PDF.

    python scripts/generar_pdf.py

Requiere pandoc y xelatex (sólo para el PDF; el .md se genera siempre).
La evidencia del Anexo D (compilación completa y resultado de pytest) se
obtiene ejecutando el compilador en ese momento, no se copia a mano.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
sys.path.insert(0, str(ROOT / 'scripts'))
from ll1_check import GRAMMAR_TEXT  # noqa: E402


def read(rel: str) -> str:
    return (DOCS / rel).read_text(encoding='utf-8').strip() + '\n'


def retitle(rel: str, title: str) -> str:
    """Reemplaza el título de nivel 1 del archivo por el de la guía."""
    lines = read(rel).splitlines()
    assert lines[0].startswith('# '), rel
    return '\n'.join([f'# {title}'] + lines[1:]) + '\n'


def demote(rel: str, title: str) -> str:
    """Incluye el archivo como subsección: su título pasa a nivel 2 y el resto baja un nivel."""
    lines = read(rel).splitlines()[1:]
    out = [f'## {title}']
    in_code = False
    for ln in lines:
        if ln.startswith('```'):
            in_code = not in_code
        out.append('#' + ln if (not in_code and ln.startswith('#')) else ln)
    return '\n'.join(out) + '\n'


def run(*args: str) -> str:
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    return (p.stdout + p.stderr).strip()


def build_markdown() -> str:
    arquitectura = retitle('arquitectura.md', 'Arquitectura general y diagrama de fases')
    arquitectura = re.sub(r'```mermaid.*?```',
                          '![Fases del compilador y datos que pasan entre ellas](../img/fases.png){width=48%}',
                          arquitectura, flags=re.S)
    first_follow = read('first-follow.md').splitlines()
    first_follow = '\n'.join('#' * 2 + ln.lstrip('#') if ln.startswith('## ') else ln
                             for ln in first_follow[1:] if not ln.startswith('Generado por'))
    evidencia = run('compilar.py', 'examples/ast_ejemplo.mini', '--all')
    pytest_out = run('-m', 'pytest', '-v', '--no-header', '-p', 'no:cacheprovider')
    pytest_summary = '\n'.join(ln for ln in pytest_out.splitlines() if 'PASSED' not in ln or 'end_to_end' in ln)
    errores_sin = run('compilar.py', 'examples/errores_sintacticos.mini')

    parts = [
        read('documento/00-portada.md'),
        read('documento/01-resumen.md'),
        retitle('especificacion-lenguaje.md', 'Especificación del lenguaje'),
        arquitectura,
        read('documento/04-lexico.md'),
        retitle('gramatica.md', 'Análisis sintáctico'),
        read('documento/06-ast.md'),
        read('documento/07-simbolos.md'),
        read('documento/08-semantico.md') + '\n' + demote('catalogo-errores.md', 'Catálogo de errores'),
        retitle('ir.md', 'Representación intermedia y traducción de construcciones'),
        retitle('optimizacion.md', 'Optimización implementada'),
        retitle('isa.md', 'Generación de código objetivo y máquina objetivo'),
        retitle('pruebas.md', 'Estrategia de pruebas, matriz de casos y resultados'),
        read('documento/13-cierre.md'),
        read('documento/14-referencias.md'),
        '# Anexos\n\n'
        '## A. Gramática completa en BNF (forma LL(1))\n\n'
        'Es la misma gramática de la sección de análisis sintáctico, con los no terminales auxiliares '
        'explícitos. Es la entrada de `scripts/ll1_check.py`.\n\n'
        '```\n' + GRAMMAR_TEXT.strip() + '\n```\n\n'
        '## B. Conjuntos FIRST, FOLLOW y PREDICT\n\n' + first_follow + '\n\n'
        '## C. Instrucciones de la IR y del código objetivo\n\n'
        'El conjunto completo de instrucciones de la IR (13 operaciones) está en la sección '
        '"Representación intermedia" y el de la MLVM (27 instrucciones), con su efecto sobre la pila, en la '
        'sección "Generación de código objetivo". Ambas se generan y se ejecutan con el mismo código que '
        'se describe ahí.\n\n'
        '## D. Evidencia: compilación completa de un programa\n\n'
        'Salida real de `python compilar.py examples/ast_ejemplo.mini --all`:\n\n'
        '```\n' + evidencia + '\n```\n\n'
        '## E. Evidencia: recuperación de errores sintácticos\n\n'
        'Salida real de `python compilar.py examples/errores_sintacticos.mini`:\n\n'
        '```\n' + errores_sin + '\n```\n\n'
        '## F. Evidencia: ejecución de las pruebas\n\n'
        'Salida de `python -m pytest -v` (se omiten las líneas de las pruebas unitarias que pasaron; '
        'se muestran las de punta a punta y el resumen):\n\n'
        '```\n' + pytest_summary + '\n```\n',
    ]
    md = '\n\n'.join(parts)
    # En el PDF, pandoc no procesa '\\|' dentro de código en tablas: esos fragmentos
    # se escriben como texto normal (el '|' escapado sí se respeta fuera de código).
    def unwrap(m: re.Match) -> str:
        body = m.group(0)[1:-1]
        return body.replace('*', '\\*') if '\\|' in body else m.group(0)
    md = re.sub(r'`[^`\n]+`', unwrap, md)
    return md


def main() -> int:
    md = build_markdown()
    md_path = DOCS / 'documento-tecnico.md'
    md_path.write_text(md, encoding='utf-8')
    print(f'Escrito {md_path.relative_to(ROOT)}')
    if not shutil.which('pandoc'):
        print('pandoc no está instalado: sólo se generó el .md')
        return 0
    pdf = DOCS / 'documento-tecnico.pdf'
    p = subprocess.run(['pandoc', str(md_path), '-o', str(pdf), '--pdf-engine=xelatex',
                        f'--resource-path={DOCS / "documento"}:{DOCS}'], cwd=ROOT,
                       capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr)
        return p.returncode
    print(f'Escrito {pdf.relative_to(ROOT)}')
    return build_docx(md)


DOCX_COVER = '''
::: {custom-style="Title"}
Compilador de MiniLang
:::

::: {custom-style="Subtitle"}
Documento técnico del Proyecto Final
:::

Instituto Politécnico Nacional — Escuela Superior de Cómputo

Unidad de aprendizaje: Compiladores

Integrantes: Flores Islas Chrystian Fernando; Gutiérrez Luna Miguel Ángel; López Ávila Jorge

Grupo: 5CV4 — Semestre 2027-1

Profesor: Enrique Alfonso Carmona García

Versión 1.0 — 30 de noviembre de 2026

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Contenido</w:t></w:r></w:p>
<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve">TOC \\o "1-2" \\h \\z \\u</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>En Word: clic derecho aquí y elige "Actualizar campo" para generar el índice.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```
'''


def build_docx(md: str) -> int:
    """Versión Word: la portada LaTeX se sustituye por una portada editable."""
    md = re.sub(r'```\{=latex\}.*?```', lambda m: DOCX_COVER, md, count=1, flags=re.S)
    # Sin título automático de pandoc: la portada editable lo reemplaza.
    md = re.sub(r'^(title|subtitle): .*\n', '', md, count=2, flags=re.M)
    tmp = DOCS / '_tmp_docx.md'
    tmp.write_text(md, encoding='utf-8')
    out = DOCS / 'documento-tecnico.docx'
    p = subprocess.run(['pandoc', str(tmp), '-o', str(out), '--number-sections',
                        f'--resource-path={DOCS / "documento"}:{DOCS}'], cwd=ROOT, capture_output=True, text=True)
    tmp.unlink()
    if p.returncode != 0:
        print(p.stderr)
        return p.returncode
    print(f'Escrito {out.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
