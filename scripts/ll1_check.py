"""Calcula FIRST, FOLLOW y PREDICT de la gramática LL(1) de MiniLang y verifica
que la tabla predictiva no tenga conflictos (salvo el else colgante, que se
resuelve a favor del if más cercano). Genera docs/first-follow.md.

    python scripts/ll1_check.py
"""
from __future__ import annotations

from pathlib import Path

EPS = 'ε'
END = '$'

# Gramática en BNF (forma LL(1) que implementa el parser descendente recursivo).
GRAMMAR_TEXT = """
Program    -> Items
Items      -> Item Items | ε
Item       -> FuncDecl | Stmt
FuncDecl   -> func RetType id ( ParamsOpt ) Block
RetType    -> Type | void
Type       -> int | bool
ParamsOpt  -> Params | ε
Params     -> Param ParamsRest
ParamsRest -> , Param ParamsRest | ε
Param      -> Type id
Block      -> { Stmts }
Stmts      -> Stmt Stmts | ε
Stmt       -> VarDecl | IfStmt | WhileStmt | PrintStmt | ReturnStmt | Block | IdStmt
VarDecl    -> Type id InitOpt ;
InitOpt    -> = Expr | ε
IdStmt     -> id IdRest ;
IdRest     -> = Expr | ( ArgsOpt )
IfStmt     -> if ( Expr ) Stmt ElseOpt
ElseOpt    -> else Stmt | ε
WhileStmt  -> while ( Expr ) Stmt
PrintStmt  -> print ( Expr ) ;
ReturnStmt -> return RetValOpt ;
RetValOpt  -> Expr | ε
Expr       -> OrExpr
OrExpr     -> AndExpr OrRest
OrRest     -> || AndExpr OrRest | ε
AndExpr    -> EqExpr AndRest
AndRest    -> && EqExpr AndRest | ε
EqExpr     -> RelExpr EqRest
EqRest     -> == RelExpr EqRest | != RelExpr EqRest | ε
RelExpr    -> AddExpr RelRest
RelRest    -> < AddExpr | <= AddExpr | > AddExpr | >= AddExpr | ε
AddExpr    -> MulExpr AddRest
AddRest    -> + MulExpr AddRest | - MulExpr AddRest | ε
MulExpr    -> Unary MulRest
MulRest    -> * Unary MulRest | / Unary MulRest | % Unary MulRest | ε
Unary      -> - Unary | ! Unary | Primary
Primary    -> int_lit | bool_lit | id CallOpt | ( Expr )
CallOpt    -> ( ArgsOpt ) | ε
ArgsOpt    -> Args | ε
Args       -> Expr ArgsRest
ArgsRest   -> , Expr ArgsRest | ε
"""


def load_grammar(text: str):
    rules: dict[str, list[list[str]]] = {}
    order = []
    for line in text.strip().splitlines():
        head, body = line.split('->')
        head = head.strip()
        order.append(head)
        rules[head] = [alt.split() for alt in body.split(' | ')]
    return order, rules


def first_of_seq(seq, first, nonterms):
    out = set()
    for sym in seq:
        if sym == EPS:
            continue
        if sym not in nonterms:
            out.add(sym)
            return out
        out |= first[sym] - {EPS}
        if EPS not in first[sym]:
            return out
    out.add(EPS)
    return out


def compute(order, rules):
    nonterms = set(rules)
    first = {a: set() for a in rules}
    changed = True
    while changed:
        changed = False
        for a, alts in rules.items():
            for alt in alts:
                f = first_of_seq(alt, first, nonterms)
                if not f <= first[a]:
                    first[a] |= f
                    changed = True
    follow = {a: set() for a in rules}
    follow[order[0]].add(END)
    changed = True
    while changed:
        changed = False
        for a, alts in rules.items():
            for alt in alts:
                for i, b in enumerate(alt):
                    if b not in nonterms:
                        continue
                    rest = first_of_seq(alt[i + 1:], first, nonterms)
                    add = (rest - {EPS}) | (follow[a] if EPS in rest else set())
                    if not add <= follow[b]:
                        follow[b] |= add
                        changed = True
    predict = []
    for a in order:
        for alt in rules[a]:
            f = first_of_seq(alt, first, nonterms)
            p = (f - {EPS}) | (follow[a] if EPS in f else set())
            predict.append((a, alt, p))
    return first, follow, predict


def conflicts(predict):
    table: dict[tuple[str, str], list[list[str]]] = {}
    for a, alt, p in predict:
        for t in p:
            table.setdefault((a, t), []).append(alt)
    return {k: v for k, v in table.items() if len(v) > 1}


def esc(text: str) -> str:
    # En tablas Markdown el carácter | separa celdas; se escapa.
    return text.replace('|', '\\|')


def fmt_set(s):
    return esc('{ ' + ', '.join(sorted(s)) + ' }')


def main() -> None:
    order, rules = load_grammar(GRAMMAR_TEXT)
    first, follow, predict = compute(order, rules)
    confl = conflicts(predict)
    lines = ['# FIRST, FOLLOW y PREDICT de la gramática de MiniLang', '',
             'Generado por `python scripts/ll1_check.py`.', '',
             '| No terminal | FIRST | FOLLOW |', '| --- | --- | --- |']
    for a in order:
        lines.append(f'| {a} | `{fmt_set(first[a])}` | `{fmt_set(follow[a])}` |')
    lines += ['', '## Conjuntos PREDICT por producción', '', '| Producción | PREDICT |', '| --- | --- |']
    for a, alt, p in predict:
        lines.append(f"| {a} → {esc(' '.join(alt))} | `{fmt_set(p)}` |")
    lines += ['', '## Conflictos en la tabla LL(1)', '']
    if not confl:
        lines.append('Ninguno.')
    for (a, t), alts in confl.items():
        lines.append(f"- M[{a}, {t}]: " + ' / '.join(' '.join(x) for x in alts))
    expected = {('ElseOpt', 'else')}
    ok = set(confl) <= expected
    lines += ['', 'El único conflicto es el del **else colgante** (M[ElseOpt, else]); el parser lo '
              "resuelve eligiendo `ElseOpt → else Stmt`, es decir, el `else` se asocia al `if` más cercano. "
              'Con esa regla de desambiguación la gramática se analiza de forma predictiva sin retroceso.'
              if ok else '**Hay conflictos inesperados.**']
    out = Path(__file__).resolve().parents[1] / 'docs' / 'first-follow.md'
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Conflictos: {len(confl)} ({"sólo else colgante" if ok else "REVISAR"}). Escrito {out}')


if __name__ == '__main__':
    main()
