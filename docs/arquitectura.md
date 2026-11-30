# Arquitectura del compilador

El compilador sigue la estructura clásica front-end / middle-end / back-end. Cada fase es un módulo propio con una interfaz explícita (qué recibe y qué entrega) y sus propias pruebas en `tests/`.

```mermaid
flowchart LR
    A[programa .mini] --> L[Lexer<br/>lexer/]
    L -->|lista de Token| P[Parser<br/>parser/]
    P -->|AST| S[Analizador semántico<br/>semantic/]
    S -->|AST anotado +<br/>tabla de símbolos| G[Generador de IR<br/>ir/]
    G -->|código de tres direcciones| O[Optimizador<br/>optimizer/]
    O -->|IR optimizada| C[Generador de código<br/>backend/codegen.py]
    C -->|ensamblador MLVM .asm| V[Máquina virtual<br/>backend/vm.py]
    V --> R[salida del programa]
    subgraph front-end
      L
      P
      S
    end
    subgraph middle-end
      G
      O
    end
    subgraph back-end
      C
      V
    end
```

## Interfaces entre fases

| Fase | Módulo | Entrada | Salida | Errores |
| ------- | ------------- | ------- | ------------------- | ------- |
| Léxico | `lexer/lexer.py` (`Lexer.scan_tokens`) | texto fuente | `list[Token]` (tipo, lexema, atributo, línea, columna), siempre termina en `EOF` | LEX001–LEX005 |
| Sintáctico | `parser/parser.py` (`Parser.parse`) | `list[Token]` | `ast.nodes.Program` | SIN001–SIN005 |
| AST | `ast/nodes.py`, `ast/visitor.py`, `ast/printer.py` | — | nodos tipados (`dataclass`) recorribles con `Visitor`; impresión en árbol y DOT | — |
| Semántico | `semantic/checker.py`, `semantic/symbols.py` | `Program` | AST anotado (`ty` en cada expresión, `symbol` en cada referencia) y `SymbolTable` | SEM001–SEM013 |
| IR | `ir/generator.py`, `ir/tac.py` | AST anotado | `IRProgram`: globales + una `IRFunction` por función (incluida `main`), cada una con una lista de `Quad` | — |
| Optimización | `optimizer/*.py` | `IRProgram` | `IRProgram` equivalente + `OptimizationReport` | — |
| Código objetivo | `backend/codegen.py` | `IRProgram` | texto ensamblador MLVM | — |
| Ejecución | `backend/vm.py` | texto ensamblador | salida impresa | errores de ejecución (división entre cero, desbordamiento de pila) |

`driver.py` encadena las fases. Todos los errores se acumulan en un `DiagnosticBag` compartido (`errors.py`). Si una fase termina con errores, las siguientes no se ejecutan, porque sus entradas no serían confiables. Dentro de cada fase, el análisis continúa para reportar todos los errores posibles.

## Decisiones de diseño

| Decisión | Alternativa descartada | Razón |
| --- | --- | --- |
| Python 3.10+ sin dependencias (pytest sólo para pruebas) | Java (Prácticas 3 y 5) | Se reutiliza el lexer de referencia de la Práctica Evaluable 2, que está en Python, y la instalación es inmediata en cualquier equipo. |
| Lexer escrito a mano | generador (JLex) | Continuidad con la Práctica Evaluable 2 y control total de los mensajes y posiciones de error. |
| Parser descendente recursivo | LL(1) por tabla, LR | Construye el AST en cada función y facilita mensajes y recuperación de errores; la gramática se verificó LL(1) con `scripts/ll1_check.py`. |
| AST con `dataclass` + Visitor | diccionarios | Nodos tipados y recorribles, como pide la guía. |
| IR de tres direcciones en cuádruplos | tripletas | Los resultados con nombre permiten reordenar y eliminar instrucciones sin renumerar referencias. |
| Máquina de pila propia (MLVM) + intérprete | ensamblador MIPS/x86 | El código objetivo es ejecutable sin instalar simuladores y la traducción desde la IR es directa y fácil de verificar. |
| Semántica de operadores en un solo módulo (`semantics_ops.py`) | duplicarla en optimizador y VM | El plegado de constantes usa exactamente la misma función que la VM, así que no puede producir un resultado distinto. |

## Estructura del repositorio

```
compilar.py              punto de entrada único
src/minilang/
  errors.py              Diagnostic, DiagnosticBag
  semantics_ops.py       semántica compartida de operadores
  driver.py              encadena las fases
  __main__.py            interfaz de línea de comandos
  lexer/                 tokens.py, lexer.py
  parser/                parser.py
  ast/                   nodes.py, visitor.py, printer.py
  semantic/              symbols.py, checker.py
  ir/                    tac.py, generator.py
  optimizer/             basic_blocks.py, propagation.py, constant_folding.py, dead_code.py, optimizer.py
  backend/               codegen.py, vm.py
tests/                   lexical/ syntax/ semantic/ ir/ optimizer/ end_to_end/
examples/                programas de ejemplo y artefactos/ generados
docs/                    especificación, gramática, arquitectura, IR, ISA, optimización, errores, pruebas
scripts/                 ll1_check.py, generar_artefactos.py, probar_todo.sh/.bat, generar_pdf.py
```
