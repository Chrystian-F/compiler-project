# Compilador de MiniLang

Proyecto final de **Compiladores**, ESCOM-IPN, grupo 5CV4, semestre 2027-1.
Profesor: Enrique Alfonso Carmona García.

Integrantes:
- Flores Islas Chrystian Fernando
- Gutiérrez Luna Miguel Ángel
- López Ávila Jorge

Este compilador traduce programas de **MiniLang v2** (el lenguaje del curso, con funciones y operadores lógicos) a código para la **MLVM**, una máquina de pila propia, y los ejecuta. Implementa todas las fases que pide la guía: análisis léxico, análisis sintáctico, AST, tabla de símbolos, análisis semántico, código de tres direcciones, optimización y generación de código objetivo.

## Requisitos

- Python **3.10 o superior**. El compilador no tiene dependencias externas.
- `pytest` sólo para correr las pruebas.

## Instalación

```bash
git clone <url-del-repositorio> compiler-project
cd compiler-project
python -m pip install -r requirements-dev.txt     # sólo pytest
```

(En Linux/macOS puede ser `python3` en lugar de `python`.)

## Uso: comando único

```bash
python compilar.py <archivo.mini> [opciones]
```

Sin opciones, compila (con optimización) y ejecuta el programa:

```bash
$ python compilar.py examples/factorial.mini
120
720
true
2
-3
-1
```

| Opción | Muestra |
| --- | --- |
| `--tokens` | secuencia de tokens (tipo, lexema, valor, línea, columna) |
| `--ast` / `--ast-dot` | AST como árbol / en formato Graphviz DOT |
| `--symbols` | tabla de símbolos por ámbito |
| `--ir` / `--quads` | código de tres direcciones / tabla de cuádruplos |
| `--opt` | IR optimizada y reporte de optimización |
| `--asm` | código objetivo (ensamblador MLVM) |
| `--run` | ejecuta (implícito si no se pide ninguna otra vista) |
| `--all` | todo lo anterior y la ejecución |
| `--no-opt` | genera el código objetivo sin optimizar la IR |
| `-o DIR` | guarda todos los artefactos en `DIR` |

Ejemplos:

```bash
python compilar.py examples/maximo.mini --all
python compilar.py examples/fibonacci.mini --ir --opt
python compilar.py examples/primos.mini -o build/primos      # escribe tokens.txt, ast.txt, ... programa.asm
python compilar.py examples/errores_semanticos.mini           # 16 errores con código, línea y columna
```

Los errores se reportan así y el compilador termina con código de salida 1:

```
Compilación fallida en la fase semántico: 16 error(es).
[SEM011] Error semántico en línea 1, columna 1: la función 'f' de tipo int puede terminar sin 'return'
[SEM009] Error semántico en línea 2, columna 17: la función 'g' es void y no puede regresar un valor
...
```

Códigos de salida: 0 correcto, 1 errores de compilación, 2 error de ejecución, 3 archivo inexistente.

## Pruebas

```bash
python -m pytest                    # 150 pruebas
python -m pytest tests/semantic -v  # una fase
scripts/probar_todo.sh              # fase por fase (Windows: scripts\probar_todo.bat)
```

Hay pruebas por fase en `tests/lexical`, `tests/syntax`, `tests/semantic`, `tests/ir` y `tests/optimizer`, y pruebas de punta a punta en `tests/end_to_end`: 9 programas, cada uno compilado con y sin optimización, cuya salida se compara con un archivo `.esperado`. La matriz de casos está en [`docs/pruebas.md`](docs/pruebas.md).

## Ejemplos y artefactos

`examples/` tiene programas válidos (`factorial`, `fibonacci`, `primos`, `tabla_multiplicar`, `maximo`, `alcance`), programas con errores de cada fase (`errores_lexicos`, `errores_sintacticos`, `errores_semanticos`) uno con error de ejecución (`div_cero`) y `ast_ejemplo`, el programa pequeño que se usa en el documento técnico.

`examples/artefactos/<programa>/` contiene, para `factorial`, `fibonacci` y `maximo`, los tokens, el AST (texto y DOT), la tabla de símbolos, la IR, los cuádruplos, la IR optimizada, el código objetivo y la salida. Se regeneran con:

```bash
python scripts/generar_artefactos.py
```

## Documentación

| Documento | Contenido |
| --- | --- |
| [`docs/especificacion-lenguaje.md`](docs/especificacion-lenguaje.md) | tokens, tipos, operadores y precedencia, sentencias, funciones, alcance, ejemplos |
| [`docs/gramatica.md`](docs/gramatica.md) | gramática EBNF, transformaciones, método de parsing y recuperación de errores |
| [`docs/first-follow.md`](docs/first-follow.md) | FIRST, FOLLOW, PREDICT y verificación LL(1) (`python scripts/ll1_check.py`) |
| [`docs/arquitectura.md`](docs/arquitectura.md) | diagrama de fases, interfaces y decisiones de diseño |
| [`docs/catalogo-errores.md`](docs/catalogo-errores.md) | todos los códigos de error con ejemplos |
| [`docs/ir.md`](docs/ir.md) | instrucciones de la IR y esquemas de traducción |
| [`docs/optimizacion.md`](docs/optimizacion.md) | transformaciones, ejemplo antes/después y justificación |
| [`docs/isa.md`](docs/isa.md) | máquina objetivo MLVM y su conjunto de instrucciones |
| [`docs/pruebas.md`](docs/pruebas.md) | estrategia y matriz de pruebas |
| `docs/documento-tecnico.pdf` | documento técnico completo (sección 6.2 de la guía); se regenera con `python scripts/generar_pdf.py` (requiere pandoc y xelatex) |

## Estructura

```
compilar.py            punto de entrada
src/minilang/          lexer/ parser/ ast/ semantic/ ir/ optimizer/ backend/ + driver y CLI
tests/                 lexical/ syntax/ semantic/ ir/ optimizer/ end_to_end/
examples/              programas .mini y artefactos/
docs/                  documentación técnica
scripts/               verificación LL(1), artefactos, pruebas, PDF
```

## Decisiones de alcance

- MiniLang v2 conserva la especificación léxica v1 del equipo y agrega `&&`, `||`, `!`, `%`, comentarios y funciones (`func`, `return`, `void`), que la guía pide.
- Los nombres de token siguen la solución de referencia de la Práctica Evaluable 2 (`INT_LITERAL`, `PLUS`, …). La equivalencia con los nombres de la v1 (`INT_LIT`, `OP_ADD`, …) es uno a uno.
- No hay cadenas ni lectura de datos (la guía pide "entrada/salida simple **o** impresión"), ni arreglos.
- Los enteros de la VM no se desbordan (precisión arbitraria); los literales se limitan a 32 bits.

## Créditos, atribuciones y uso de IA

- El analizador léxico parte de la solución de referencia de la **Práctica Evaluable 2** publicada por el profesor (estructura `start`/`current`, máxima coincidencia y mapa de palabras reservadas), extendida para este proyecto.
- El diseño del parser descendente recursivo con acumulador para la asociatividad izquierda viene de la **Práctica 3** del equipo (versión en Java), portado a Python y extendido a la gramática completa.
- **Uso de asistentes de IA:** el equipo usó Claude (Anthropic) como asistente de programación para generar código, pruebas y documentación a partir de sus prácticas, de la especificación v1 y de la guía del proyecto. El equipo revisó el resultado y asume la responsabilidad por su corrección y por explicarlo.
- Bibliografía: Aho, Lam, Sethi y Ullman, *Compiladores: principios, técnicas y herramientas*, 2.ª ed.; Ruiz Catalán, *Compiladores: teoría e implementación*.
