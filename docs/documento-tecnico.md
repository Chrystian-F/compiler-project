---
title: "Compilador de MiniLang"
subtitle: "Documento técnico del Proyecto Final"
lang: es-MX
documentclass: article
geometry: margin=2.3cm
fontsize: 11pt
mainfont: DejaVu Serif
sansfont: DejaVu Sans
monofont: DejaVu Sans Mono
monofontoptions: "Scale=0.82"
linkcolor: blue
urlcolor: blue
toc: false
numbersections: true
header-includes:
  - \usepackage{fvextra}
  - \DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,commandchars=\\\{\}}
  - \RecustomVerbatimEnvironment{verbatim}{Verbatim}{breaklines,breakanywhere}
  - \usepackage{titling}
  - \renewcommand{\maketitle}{}
---

```{=latex}
\begin{titlepage}
\centering
{\large INSTITUTO POLITÉCNICO NACIONAL\par}
{\large ESCUELA SUPERIOR DE CÓMPUTO\par}
\vspace{2.2cm}
{\Large Unidad de aprendizaje: Compiladores\par}
\vspace{1.2cm}
{\Huge\bfseries Compilador de MiniLang\par}
\vspace{0.4cm}
{\Large Documento técnico del Proyecto Final\par}
\vspace{2cm}
{\large\textbf{Integrantes}\par}
\vspace{0.3cm}
{\large Flores Islas Chrystian Fernando\par Gutiérrez Luna Miguel Ángel\par López Ávila Jorge\par}
\vspace{1.5cm}
{\large Grupo: 5CV4 \quad Semestre 2027-1\par}
\vspace{0.3cm}
{\large Profesor: Enrique Alfonso Carmona García\par}
\vfill
{\large Versión 1.0 \quad 30 de noviembre de 2026\par}
\end{titlepage}
\tableofcontents
\newpage
```


# Resumen y objetivos

## Resumen

Este documento describe el diseño y la implementación de un compilador para **MiniLang v2**, un lenguaje educativo con enteros y booleanos, operadores aritméticos, relacionales y lógicos, sentencias `if`/`else` y `while`, impresión y funciones con parámetros y retorno. El compilador está escrito en Python, sin dependencias externas, y recorre el camino completo desde el programa fuente hasta un código objetivo ejecutable: análisis léxico, análisis sintáctico descendente recursivo con construcción de AST, tabla de símbolos con ámbitos anidados, análisis semántico con comprobación de tipos, generación de código de tres direcciones, seis transformaciones de optimización y generación de código para **MLVM**, una máquina de pila propia que el mismo proyecto ejecuta.

El trabajo continúa las prácticas del semestre: la especificación léxica v1 (Práctica Evaluable 1), el lexer de la Práctica Evaluable 2, el parser descendente recursivo de la Práctica 3 y el cálculo de FIRST/FOLLOW y tablas LL(1) de la Práctica 6. La calidad se respalda con 150 pruebas automatizadas, organizadas por fase y de punta a punta. Entre ellas, una prueba verifica que cada programa produce la misma salida con y sin optimización.

## Objetivos

**General.** Construir un compilador funcional que demuestre el recorrido completo de un programa fuente a una representación objetivo ejecutable, con una interfaz explícita, pruebas propias y evidencia de integración en cada fase.

**Específicos.**

1. Especificar formalmente MiniLang v2: tokens, tipos, operadores con precedencia y asociatividad, sentencias y reglas de alcance.
2. Implementar un analizador léxico que reporte errores con tipo, línea y columna, y que continúe para informar más de un error.
3. Diseñar una gramática LL(1), verificarla con FIRST/FOLLOW y construir un parser descendente recursivo con recuperación de errores en modo pánico.
4. Representar el programa con un AST tipado y recorrible con el patrón Visitor.
5. Implementar la tabla de símbolos con ámbitos anidados y un analizador semántico con un catálogo de errores documentado.
6. Traducir el AST a código de tres direcciones, incluyendo cortocircuito en expresiones lógicas.
7. Implementar al menos una optimización local y justificar por qué preserva el comportamiento.
8. Generar código para una máquina objetivo documentada y ejecutarlo.
9. Validar cada fase con pruebas automatizadas reproducibles.


# Especificación del lenguaje

MiniLang v2 es la versión del lenguaje del curso que implementa este compilador. Conserva sin cambios la especificación léxica v1 entregada en la Práctica Evaluable 1 (palabras reservadas, identificadores, literales, operadores y delimitadores) y agrega lo que la guía del proyecto pide como alcance mínimo: operadores lógicos, comentarios y funciones con parámetros y retorno.

## Cambios respecto a la v1

| Elemento | v1 (Práctica Evaluable 1) | v2 (proyecto final) | Motivo |
| --- | --- | --- | --- |
| Operadores lógicos | no existían (`!` sólo dentro de `!=`) | `&&`, \|\|, `!` | La guía pide operadores lógicos con precedencia definida |
| Módulo | no existía | `%` | Necesario para programas de prueba (primos, paridad) |
| Comentarios | no existían (`//` eran dos `/`) | `// línea` y `/* bloque */` (no anidados) | La guía pide comentarios ignorables; la solución de referencia de la Práctica Evaluable 2 ya los ignora |
| Funciones | no existían | `func`, `return`, `void` | Fase avanzada de la guía |
| Nombres de token | `INT_LIT`, `OP_ADD`, `DELIM_LPAREN`… | `INT_LITERAL`, `PLUS`, `LPAREN`… | Se adoptan los nombres de la solución de referencia del lexer (Práctica Evaluable 2), de la que parte este código. La correspondencia es uno a uno. |

## Vocabulario léxico

- **Palabras reservadas** (minúsculas, sensibles a mayúsculas): `int`, `bool`, `if`, `else`, `while`, `print`, `func`, `return`, `void`. Los literales `true` y `false` se tratan como literales booleanos (`BOOL_LITERAL`), no como identificadores.
- **Identificadores**: `[A-Za-z_][A-Za-z0-9_]*`, sin límite de longitud. `If` y `TRUE` son identificadores, no palabras reservadas.
- **Enteros**: `0 | [1-9][0-9]*`, sin signo dentro del token (el `-` es un operador). Se prohíben los ceros iniciales (`01`) y los valores mayores que 2 147 483 647.
- **Espacios**: espacio, `\t`, `\r`, `\n`. Se ignoran, pero actualizan línea y columna.
- **Comentarios**: `//` hasta fin de línea; `/* ... */` en varias líneas, no anidados. Un comentario de bloque sin cerrar es un error léxico.
- No hay literales de cadena ni de punto flotante.

### Catálogo de tokens

| Token | Lexema / patrón | Atributo |
| --- | --- | --- |
| `KW_INT`, `KW_BOOL`, `KW_IF`, `KW_ELSE`, `KW_WHILE`, `KW_PRINT`, `KW_FUNC`, `KW_RETURN`, `KW_VOID` | la palabra reservada | — |
| `BOOL_LITERAL` | `true` \| `false` | valor booleano |
| `ID` | `[A-Za-z_][A-Za-z0-9_]*` | lexema |
| `INT_LITERAL` | `0` \| `[1-9][0-9]*` | valor entero |
| `ASSIGN` `EQ` `NE` `LT` `LE` `GT` `GE` | `=` `==` `!=` `<` `<=` `>` `>=` | — |
| `PLUS` `MINUS` `STAR` `SLASH` `PERCENT` | `+` `-` `*` `/` `%` | — |
| `AND` `OR` `NOT` | `&&` \|\| `!` | — |
| `LPAREN` `RPAREN` `LBRACE` `RBRACE` `SEMICOLON` `COMMA` | `(` `)` `{` `}` `;` `,` | — |
| `EOF` | fin de archivo (se emite siempre una vez) | — |

Política de reconocimiento: máxima coincidencia (`>=` es `GE`, no `GT` + `ASSIGN`) y palabras reservadas con prioridad sobre `ID` (se consulta el mapa de reservadas después de leer el identificador completo, así que `while1` es `ID`).

## Tipos

| Tipo | Valores | Valor por omisión |
| --- | --- | --- |
| `int` | enteros con signo | `0` |
| `bool` | `true`, `false` | `false` |
| `void` | sólo como tipo de retorno de función | — |

No hay conversiones implícitas: `int` y `bool` nunca se mezclan.

## Operadores, precedencia y asociatividad

De menor a mayor precedencia:

| Nivel | Operadores | Asociatividad | Operandos → resultado |
| --- | --- | --- | --- |
| 1 | \|\| | izquierda, con cortocircuito | bool, bool → bool |
| 2 | `&&` | izquierda, con cortocircuito | bool, bool → bool |
| 3 | `==` `!=` | izquierda | mismo tipo (int o bool) → bool |
| 4 | `<` `<=` `>` `>=` | no asociativo (`a < b < c` es error) | int, int → bool |
| 5 | `+` `-` | izquierda | int, int → int |
| 6 | `*` `/` `%` | izquierda | int, int → int |
| 7 | `-` `!` unarios | derecha | int → int / bool → bool |

Los paréntesis agrupan. La división y el módulo truncan hacia cero, como en C y Java: `-7 / 2 = -3` y `-7 % 2 = -1`. Dividir entre cero es un error de ejecución.

## Sentencias

| Sentencia | Forma | Notas |
| --- | --- | --- |
| Declaración | `int x;` / `bool b = expr;` | Sin inicializador toma el valor por omisión. |
| Asignación | `x = expr;` | El tipo debe coincidir con el de la variable. |
| Bloque | `{ sentencias }` | Abre un ámbito nuevo. |
| Condicional | `if (cond) sent [else sent]` | `cond` debe ser bool; el `else` se asocia al `if` más cercano. |
| Ciclo | `while (cond) sent` | `cond` debe ser bool. |
| Impresión | `print(expr);` | Imprime un entero o `true`/`false` y un salto de línea. |
| Llamada | `f(a, b);` | Llamada como sentencia; se descarta el valor si lo hay. |
| Retorno | `return [expr];` | Sólo dentro de funciones. |

Una expresión suelta como `x + 1;` no es una sentencia válida.

## Funciones y estructura del programa

```
func int suma(int a, int b) {
    return a + b;
}
func void saluda() {
    print(1);
}
```

- Las funciones se declaran sólo en el nivel superior, con `func`, tipo de retorno (`int`, `bool` o `void`), nombre y parámetros tipados. Los parámetros se pasan por valor.
- Una función puede llamarse antes de su declaración y puede ser recursiva (incluida la recursión mutua).
- Una función no `void` debe terminar con `return expr` en todos los caminos.
- Las sentencias del nivel superior forman el programa principal y se ejecutan en orden. Las variables declaradas en el nivel superior son globales: cualquier función declarada después de ellas puede leerlas y modificarlas.

## Reglas de alcance

- Alcance léxico por bloques: cada `{ }`, cada función y cada cuerpo de `if`/`while` abre un ámbito.
- Un nombre debe declararse antes de usarse y no puede redeclararse en el mismo ámbito; sí puede sombrear un nombre de un ámbito exterior.
- Los parámetros comparten ámbito con el cuerpo de la función (no se puede declarar una local con el nombre de un parámetro).
- Las funciones viven en el ámbito global.

## Ejemplos

```
// 1. Factorial iterativo
int n = 5;
int acc = 1;
while (n > 1) {
    acc = acc * n;
    n = n - 1;
}
print(acc);            // 120
```

```
// 2. Función booleana con operadores lógicos
func bool en_rango(int x, int lo, int hi) {
    return x >= lo && x <= hi;
}
print(en_rango(5, 1, 10));      // true
```

```
// 3. Recursión y sombreado
func int fib(int n) {
    if (n < 2) { return n; }
    return fib(n - 1) + fib(n - 2);
}
int x = 1;
{ int x = fib(10); print(x); }  // 55
print(x);                       // 1
```

Hay más programas en `examples/`.


# Arquitectura general y diagrama de fases

El compilador sigue la estructura clásica front-end / middle-end / back-end. Cada fase es un módulo propio con una interfaz explícita (qué recibe y qué entrega) y sus propias pruebas en `tests/`.

![Fases del compilador y datos que pasan entre ellas](../img/fases.png){width=48%}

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


# Análisis léxico

## Patrones (expresiones regulares)

```
LETRA     = [A-Za-z_]
DIGITO    = [0-9]
ID        = LETRA (LETRA | DIGITO)*
ENTERO    = 0 | [1-9] DIGITO*
ESPACIO   = (' ' | \t | \r | \n)+
COM_LINEA = // [^\n]*
COM_BLOQ  = /\* ( [^*] | \*+ [^*/] )* \*+ /
OPERADOR  = == | != | <= | >= | && | \|\| | = | < | > | ! | + | - | * | / | %
DELIM     = ( | ) | { | } | ; | ,
```

Las palabras reservadas (`int`, `bool`, `if`, `else`, `while`, `print`, `func`, `return`, `void`) y los literales `true`/`false` encajan en el patrón de `ID`. Se separan después: al terminar de leer un identificador, se busca el lexema en un mapa de reservadas.

## Estrategia

El lexer está escrito a mano y parte de la solución de referencia de la Práctica Evaluable 2 (`src/minilang/lexer/lexer.py`). Funciona como un autómata finito determinista codificado con un `if` por clase de carácter inicial:

1. `skip_ignored()` consume espacios y comentarios y actualiza línea y columna.
2. Guarda `start`, la línea y la columna del token.
3. `advance()` lee el primer carácter y despacha: letra o `_` → `identifier()`; dígito → `number()`; `=`, `!`, `<`, `>`, `&`, `|` → se mira el siguiente carácter con `match()` (máxima coincidencia); el resto, por tabla.
4. Al final se emite siempre un `EOF`.

Cada `Token` guarda tipo, lexema, atributo (valor entero o booleano), línea y columna. El atributo evita que el parser vuelva a convertir texto.

**Máxima coincidencia.** `>=` se reconoce como `GE` y no como `GT` + `ASSIGN`, porque al ver `>` se intenta primero consumir `=`.

**Reservadas contra identificadores.** `while1` se lee completo como identificador y después no coincide con ninguna reservada, así que es `ID`; `while` sí coincide y es `KW_WHILE`.

## Errores léxicos

Los errores se registran en el `DiagnosticBag` con código, línea y columna, y el análisis **continúa**: el carácter inválido se descarta y se sigue con el siguiente. Si hay errores léxicos, el compilador los reporta todos y no ejecuta las fases siguientes. Códigos: LEX001 carácter no reconocido, LEX002 cero inicial, LEX003 `&`/`|` sueltos, LEX004 comentario sin cerrar, LEX005 entero fuera de rango.

## Ejemplos

Entrada `if (total >= 1) { print(total); }`:

```
KW_IF         lexema='if'                       linea=1 col=1
LPAREN        lexema='('                        linea=1 col=4
ID            lexema='total'                    linea=1 col=5
GE            lexema='>='                       linea=1 col=11
INT_LITERAL   lexema='1'        valor=1         linea=1 col=14
RPAREN        lexema=')'                        linea=1 col=15
LBRACE        lexema='{'                        linea=1 col=17
KW_PRINT      lexema='print'                    linea=1 col=19
LPAREN        lexema='('                        linea=1 col=24
ID            lexema='total'                    linea=1 col=25
RPAREN        lexema=')'                        linea=1 col=30
SEMICOLON     lexema=';'                        linea=1 col=31
RBRACE        lexema='}'                        linea=1 col=33
EOF           lexema=''                         linea=1 col=34
```

Entrada con errores (`examples/errores_lexicos.mini`):

```
Compilación fallida en la fase léxico: 4 error(es).
[LEX002] Error léxico en línea 1, columna 9: entero con cero inicial no permitido: '01'
[LEX001] Error léxico en línea 2, columna 11: carácter no reconocido '@'
[LEX003] Error léxico en línea 3, columna 12: se esperaba '&&'; '&' solo no es un operador de MiniLang
[LEX004] Error léxico en línea 4, columna 1: comentario de bloque sin cerrar
```


# Análisis sintáctico

## Gramática en EBNF (la que implementa el parser)

Notación: `{ X }` es cero o más repeticiones, `[ X ]` es opcional, `|` separa alternativas y los terminales van entre comillas o en mayúsculas.

```
program     → { funcDecl | stmt } EOF
funcDecl    → 'func' retType ID '(' [ params ] ')' block
retType     → type | 'void'
type        → 'int' | 'bool'
params      → param { ',' param }
param       → type ID
block       → '{' { stmt } '}'
stmt        → varDecl | ifStmt | whileStmt | printStmt | returnStmt | block | idStmt
varDecl     → type ID [ '=' expr ] ';'
idStmt      → ID ( '=' expr | '(' [ args ] ')' ) ';'
ifStmt      → 'if' '(' expr ')' stmt [ 'else' stmt ]
whileStmt   → 'while' '(' expr ')' stmt
printStmt   → 'print' '(' expr ')' ';'
returnStmt  → 'return' [ expr ] ';'

expr        → orExpr
orExpr      → andExpr { '||' andExpr }
andExpr     → eqExpr { '&&' eqExpr }
eqExpr      → relExpr { ( '==' | '!=' ) relExpr }
relExpr     → addExpr [ ( '<' | '<=' | '>' | '>=' ) addExpr ]
addExpr     → mulExpr { ( '+' | '-' ) mulExpr }
mulExpr     → unary { ( '*' | '/' | '%' ) unary }
unary       → ( '-' | '!' ) unary | primary
primary     → INT_LITERAL | BOOL_LITERAL | ID [ '(' [ args ] ')' ] | '(' expr ')'
args        → expr { ',' expr }
```

Hay un no terminal por nivel de precedencia (de `orExpr`, el más bajo, a `unary`, el más alto). Así la precedencia queda fijada por la gramática y no por reglas externas.

## Transformaciones realizadas

### Eliminación de recursión izquierda

La gramática natural de expresiones es recursiva por la izquierda, por ejemplo:

```
addExpr → addExpr '+' mulExpr | addExpr '-' mulExpr | mulExpr
```

Un parser descendente recursivo que elige `addExpr → addExpr '+' mulExpr` se llama a sí mismo sin consumir ningún token y entra en un ciclo infinito; el equipo lo analizó en la Práctica 3. Se aplica el esquema `A → A α | β  ⇒  A → β A'`, `A' → α A' | ε`:

```
addExpr  → mulExpr addRest
addRest  → '+' mulExpr addRest | '-' mulExpr addRest | ε
```

Lo mismo se hizo para `orExpr`, `andExpr`, `eqExpr` y `mulExpr`. En EBNF, `A'` se escribe como `{ α }` y en el código es un `while`. **La asociatividad izquierda se conserva** porque el `while` acumula el árbol en una variable `left`: `8 - 3 - 2` produce `(- (- 8 3) 2)`. Es el mismo patrón de la Práctica 3 (`E()` y `T()` con acumulador).

### Factorización por la izquierda

Una sentencia que empieza con `ID` puede ser asignación (`x = e;`) o llamada (`f(a);`):

```
stmt → ID '=' expr ';' | ID '(' [args] ')' ';'          (dos alternativas con el mismo prefijo)
⇒ idStmt → ID idRest ';'      idRest → '=' expr | '(' [args] ')'
```

En `primary`, `ID` y `ID '(' args ')'` se factorizan como `ID [ '(' [args] ')' ]`. Con un token de lookahead basta para decidir.

### Operadores relacionales no asociativos

`relExpr → addExpr [ relop addExpr ]` permite una sola comparación por nivel. `a < b < c` no tiene sentido con tipos (`bool < int`), así que se rechaza en la sintaxis con un mensaje claro (SIN004).

### El else colgante

`ifStmt → 'if' '(' expr ')' stmt [ 'else' stmt ]` es ambigua: en `if (a) if (b) s1; else s2;` el `else` podría pertenecer a cualquiera de los dos `if`. En la tabla LL(1) aparece como el único conflicto, M[ElseOpt, else] (ver `first-follow.md`). Se resuelve como en C y Java: el parser consume el `else` en cuanto lo ve, así que se asocia al `if` más cercano. Hay una prueba que lo verifica (`test_dangling_else_binds_to_nearest_if`).

### Funciones con palabra clave `func`

Si las funciones se declararan como en C (`int f(int a) {...}`), para distinguir `int x;` de `int f(...)` harían falta tres tokens de lookahead (`int`, `ID`, `(`). Con la palabra reservada `func`, un solo token decide, y la gramática sigue siendo LL(1).

## Verificación LL(1)

`python scripts/ll1_check.py` toma la versión BNF de esta gramática (con los no terminales `X'` explícitos), calcula los conjuntos FIRST, FOLLOW y PREDICT y construye la tabla predictiva. El resultado está en [`first-follow.md`](first-follow.md): **el único conflicto es el del else colgante**, resuelto como se describe arriba. Se usa la misma técnica de la Práctica 6 (FIRST/FOLLOW/PREDICT y tabla LL(1)), aplicada ahora a la gramática completa.

## Método de análisis

El parser es **descendente recursivo predictivo** y está escrito a mano (`src/minilang/parser/parser.py`): una función por no terminal y la decisión por el token actual, sin retroceso. Se eligió en lugar de un parser LL(1) dirigido por tabla porque construye el AST directamente en cada función y facilita mensajes de error específicos ("se esperaba ')' al cerrar la condición").

## Recuperación de errores (modo pánico)

1. Al detectar un error, `match`/`error` lo registran con código, línea y columna, y lanzan una excepción interna `ParseError`.
2. La excepción sube hasta el ciclo que lee sentencias (en `program` o en `block`).
3. `synchronize` descarta tokens hasta un punto seguro: un `;` (que consume), un `}` o un token que inicia sentencia (`int`, `bool`, `if`, `while`, `print`, `return`, `{`, `ID`, `func`).
4. Si el error ocurrió justo en un token que inicia la siguiente sentencia (el caso típico de un `;` faltante), no se descarta nada, para no producir errores en cascada. Si no se avanzó desde el inicio de la sentencia fallida, se descarta al menos un token para garantizar el progreso.

Con esto se reportan varios errores en una sola corrida. Por ejemplo, `examples/errores_sintacticos.mini` reporta 7 errores en 7 líneas distintas.


# Árbol de sintaxis abstracta (AST)

## Diseño de nodos

Los nodos son `dataclass` de Python (`src/minilang/ast/nodes.py`). Todos heredan de `Node`, que guarda la línea y la columna del token principal. Las expresiones heredan de `Expr`, que agrega el campo `ty`, y las sentencias de `Stmt`. El AST sólo guarda lo que importa para el significado: no hay nodos para paréntesis, `;` ni para los no terminales auxiliares de la gramática (`addRest`, etc.).

| Nodo | Campos | Producido por |
| --- | --- | --- |
| `Program` | `functions`, `body` (sentencias del principal), `items` (orden original) | `program` |
| `FuncDecl` | `return_type`, `name`, `params: list[Param]`, `body: Block` | `funcDecl` |
| `Param` | `type_name`, `name` | `param` |
| `VarDecl` | `type_name`, `name`, `init: Expr` o nada | `varDecl` |
| `Assign` | `name`, `value: Expr` | `idStmt` con `=` |
| `Block` | `stmts: list[Stmt]` | `block` |
| `If` | `cond`, `then_branch`, `else_branch` (opcional) | `ifStmt` |
| `While` | `cond`, `body` | `whileStmt` |
| `Print` | `value` | `printStmt` |
| `Return` | `value` (opcional) | `returnStmt` |
| `ExprStmt` | `expr: Call` | `idStmt` con `(` |
| `IntLiteral`, `BoolLiteral` | `value` | `primary` |
| `VarRef` | `name` | `primary` |
| `Unary` | `op` (`-`, `!`), `operand` | `unary` |
| `Binary` | `op`, `left`, `right` | `orExpr` … `mulExpr` |
| `Call` | `name`, `args: list[Expr]` | `primary` / `idStmt` |

El análisis semántico llena dos campos que el parser deja vacíos: `ty` (tipo de cada expresión) y `symbol` (enlace de cada referencia con su entrada en la tabla de símbolos). Las fases posteriores ya no buscan nombres, sólo siguen esos enlaces.

## Recorrido: patrón Visitor

`ast/visitor.py` define `Visitor.visit(nodo)`, que despacha al método `visit_<Clase>` del visitante. El analizador semántico (`SemanticChecker`) y el generador de IR (`IRGenerator`) son visitantes. `ast/printer.py` imprime el árbol con sangría (`--ast`) y lo exporta a Graphviz (`--ast-dot`).

## Ejemplo

Fuente (`examples/ast_ejemplo.mini`):

```
int a = 3;
int b = a + 2 * a;
if (b > 5) {
    print(b);
}
```

Salida de `--ast` (con los tipos que anotó el análisis semántico):

```
Program
├── VarDecl int a
│   └── init: Int 3 : int
├── VarDecl int b
│   └── init: Binary + : int
│       ├── Var a : int
│       └── Binary * : int
│           ├── Int 2 : int
│           └── Var a : int
└── If
    ├── cond: Binary > : bool
    │   ├── Var b : int
    │   └── Int 5 : int
    └── then: Block
        └── Print
            └── Var b : int
```

![AST del ejemplo generado con `--ast-dot` y Graphviz](../img/ast_ejemplo.png){width=62%}

La multiplicación queda más abajo que la suma, así que se evalúa primero. La precedencia está en la forma del árbol, no en paréntesis.


# Tabla de símbolos y reglas de alcance

## Estructura

`semantic/symbols.py` implementa la tabla como una **pila de ámbitos**. Cada `Scope` tiene un diccionario nombre → `Symbol` y un apuntador a su ámbito padre.

| Campo de `Symbol` | Contenido |
| --- | --- |
| `name` | nombre en el fuente |
| `kind` | `var`, `param` o `func` |
| `type` | `int`, `bool`; para funciones, el tipo de retorno (también `void`) |
| `params` | para funciones: lista de símbolos de los parámetros (firma) |
| `scope`, `level` | ámbito donde se declaró y su profundidad (0 = global) |
| `line`, `col` | posición de la declaración |
| `is_global` | si es una variable global |
| `ir_name` | nombre único que usan la IR y el código objetivo |

Operaciones: `enter_scope()`, `exit_scope()`, `declare(símbolo)` (falla si el nombre ya existe en el ámbito **actual**) y `lookup(nombre)`, que busca del ámbito actual hacia el global, de modo que gana la declaración más interna.

## Reglas de alcance

1. Hay un ámbito global con todas las funciones y las variables del nivel superior.
2. Cada función abre un ámbito que comparte con sus parámetros. Cada bloque `{}` y cada cuerpo de `if`/`while` abre uno nuevo.
3. Un nombre se usa sólo después de declararse (las funciones son la excepción: se registran todas en una primera pasada, lo que permite la recursión mutua y las llamadas adelantadas).
4. Se permite sombrear un nombre de un ámbito exterior; redeclararlo en el mismo ámbito es el error SEM002.
5. Al sombrear, la variable interior recibe un `ir_name` distinto (`x_1`). Así la IR, que no tiene ámbitos, distingue ambas variables.

## Ejemplo

`examples/factorial.mini`, salida de `--symbols`:

```
Ámbito            Nivel  Nombre    Categoría  Tipo          Nombre IR  Línea
----------------------------------------------------------------------------
global            0      fact_rec  func       (int) -> int  fact_rec   2
global            0      n         var        int           n_1        9
global            0      acc       var        int           acc        10
global            0      i         var        int           i          11
global            0      ok        var        bool          ok         18
global            0      k         var        int           k          20
función fact_rec  1      n         param      int           n          2
```

El parámetro `n` de `fact_rec` y la global `n` comparten nombre en el fuente, pero en la IR son `n` y `n_1`.


# Análisis semántico

El analizador (`semantic/checker.py`) es un Visitor que recorre el AST en dos pasadas: primero registra las firmas de todas las funciones y después visita el programa en orden. Resuelve cada nombre con la tabla de símbolos, calcula y anota el tipo de cada expresión y verifica las reglas contextuales.

## Reglas de tipos

| Construcción | Regla |
| --- | --- |
| literal entero / booleano | `int` / `bool` |
| variable | el tipo con que se declaró; debe estar declarada (SEM001) |
| `a + b`, `a - b`, `a * b`, `a / b`, `a % b` | `int × int → int` |
| `a < b`, `<=`, `>`, `>=` | `int × int → bool` |
| `a == b`, `a != b` | `T × T → bool` con T `int` o `bool` |
| `a && b`, a \|\| b | `bool × bool → bool` |
| `-a` / `!a` | `int → int` / `bool → bool` |
| `f(a1..an)` | f declarada como función, n igual al número de parámetros, cada ai del tipo de su parámetro → tipo de retorno de f |
| `T x = e;` / `x = e;` | tipo(e) = T (sin conversiones implícitas) |
| `if (c)` / `while (c)` | tipo(c) = `bool` |
| `return e;` | sólo en funciones; tipo(e) = tipo de retorno; en `void` no hay `e` |
| función no `void` | todo camino termina en `return` (un `if` cuenta si **ambas** ramas regresan) |
| `print(e)` | `e` no puede ser `void` |

Cuando un operando ya tuvo un error, su tipo queda indefinido y la expresión que lo contiene no reporta otro error. Así no hay errores en cascada.

## Ejemplo de reporte

`examples/errores_semanticos.mini` produce 16 errores en una sola corrida:

```
[SEM011] Error semántico en línea 1, columna 1: la función 'f' de tipo int puede terminar sin 'return'
[SEM009] Error semántico en línea 2, columna 17: la función 'g' es void y no puede regresar un valor
[SEM003] Error semántico en línea 3, columna 9: no se puede inicializar 'x' de tipo int con un valor de tipo bool
[SEM003] Error semántico en línea 4, columna 12: no se puede inicializar 'y' de tipo bool con un valor de tipo int
[SEM001] Error semántico en línea 5, columna 5: variable 'w' no declarada
[SEM002] Error semántico en línea 6, columna 1: 'x' ya fue declarado en este ámbito (línea 3)
[SEM005] Error semántico en línea 7, columna 5: la condición de 'if' debe ser bool, pero es int
[SEM007] Error semántico en línea 8, columna 7: 'f' espera 2 argumento(s), se pasaron 1
[SEM008] Error semántico en línea 9, columna 9: argumento 1 de 'f': se esperaba int, se recibió bool
[SEM008] Error semántico en línea 9, columna 15: argumento 2 de 'f': se esperaba bool, se recibió int
[SEM013] Error semántico en línea 10, columna 7: no se puede imprimir el resultado de una función void
[SEM006] Error semántico en línea 11, columna 1: función 'h' no declarada
[SEM010] Error semántico en línea 12, columna 1: 'return' fuera de una función
[SEM012] Error semántico en línea 13, columna 5: 'f' es una función; falta la lista de argumentos '(...)'
[SEM004] Error semántico en línea 14, columna 5: el operador unario '!' requiere bool, se recibió int
[SEM004] Error semántico en línea 15, columna 9: operandos inválidos para '<': int y bool (se requiere int)
```

## Catálogo de errores

Formato de todos los mensajes:

```
[CÓDIGO] Error <fase> en línea L, columna C: <mensaje>
```

Cada código tiene al menos una prueba automatizada que lo dispara (en `tests/lexical`, `tests/syntax`, `tests/semantic` y `tests/end_to_end`).

### Léxicos

| Código | Significado | Ejemplo que lo dispara |
| --- | --- | --- |
| LEX001 | Carácter fuera del alfabeto | `int a = 3 @ 4;` |
| LEX002 | Entero con cero inicial | `int a = 01;` |
| LEX003 | `&` o \| sueltos (se esperaba `&&` o \|\|) | `bool c = a & b;` |
| LEX004 | Comentario de bloque sin cerrar | `/* sin cerrar` |
| LEX005 | Entero fuera de rango (mayor que 2 147 483 647) | `int a = 2147483648;` |

Después de un error léxico el analizador sigue leyendo, así que reporta todos los errores léxicos del archivo.

### Sintácticos

| Código | Significado | Ejemplo que lo dispara |
| --- | --- | --- |
| SIN001 | Se esperaba un token concreto | `int y = 5` (falta `;`), `if (x > 1 { }` |
| SIN002 | Se esperaba una expresión | `int x = ;` |
| SIN003 | Sentencia inválida, `else` sin `if` o `}` sin `{` | `x + 1;`, `else print(1);` |
| SIN004 | Comparaciones encadenadas (los relacionales no son asociativos) | `if (a < b < c) ...` |
| SIN005 | Función declarada dentro de un bloque | `{ func int f() { return 1; } }` |

El parser se recupera en modo pánico (ver `gramatica.md`) y reporta varios errores por corrida.

### Semánticos

| Código | Significado | Ejemplo que lo dispara |
| --- | --- | --- |
| SEM001 | Variable no declarada | `x = 1;` sin `int x` previo |
| SEM002 | Redeclaración en el mismo ámbito (variable, parámetro o función) | `int a; int a;` |
| SEM003 | Tipo incompatible en declaración o asignación | `int a = true;` |
| SEM004 | Operandos de tipo inválido para un operador | `1 + true`, `!5`, `1 == true` |
| SEM005 | Condición de `if`/`while` no booleana | `if (1) ...` |
| SEM006 | Función no declarada | `print(f(1));` sin `func ... f` |
| SEM007 | Número de argumentos incorrecto | `f()` cuando `f` espera 1 |
| SEM008 | Tipo de argumento incorrecto | `f(true)` cuando `f(int a)` |
| SEM009 | `return` incompatible con el tipo de la función | `return 1;` en `void`, `return;` en `int` |
| SEM010 | `return` fuera de una función | `return 1;` en el programa principal |
| SEM011 | Función no `void` que puede terminar sin `return` | `func int f(int a) { if (a > 0) { return 1; } }` |
| SEM012 | Uso de una función como variable o de una variable como función | `int x = f;`, `x(1);` |
| SEM013 | Uso del resultado de una función `void` | `print(g());` con `func void g()` |

Para evitar errores en cascada, una expresión con un error en uno de sus operandos ya no produce un segundo error de tipos (`int a = w + 1;` reporta sólo SEM001).

### De ejecución (máquina virtual)

| Mensaje | Causa | Código de salida |
| --- | --- | --- |
| `división entre cero` | `/` o `%` con divisor 0 | 2 |
| `desbordamiento de la pila de llamadas (más de 2000 marcos)` | recursión infinita o demasiado profunda | 2 |

### Códigos de salida de `compilar.py`

| Código | Significado |
| --- | --- |
| 0 | compilación y ejecución correctas |
| 1 | errores léxicos, sintácticos o semánticos |
| 2 | error de ejecución |
| 3 | el archivo de entrada no existe |


# Representación intermedia y traducción de construcciones

La IR es código de tres direcciones en **cuádruplos** `(op, arg1, arg2, resultado)`. Un operando es el nombre de una variable o de un temporal (`t1`, `t2`, …) o una constante (`5`, `true`). Las etiquetas son `L1`, `L2`, … El programa se organiza en funciones: `main` contiene las sentencias del nivel superior y hay una `IRFunction` por cada función del usuario.

## Instrucciones

| op | arg1 | arg2 | resultado | Texto | Significado |
| --- | --- | --- | --- | --- | --- |
| `=` | a | – | x | `x = a` | copia |
| `+ - * / %` | a | b | t | `t = a + b` | aritmética entera |
| `== != < <= > >=` | a | b | t | `t = a < b` | comparación (resultado bool) |
| `neg` | a | – | t | `t = -a` | negación aritmética |
| `not` | a | – | t | `t = !a` | negación lógica |
| `label` | – | – | L | `L:` | etiqueta |
| `goto` | – | – | L | `goto L` | salto incondicional |
| `iffalse` | a | – | L | `ifFalse a goto L` | salta si a es false |
| `iftrue` | a | – | L | `ifTrue a goto L` | salta si a es true |
| `param` | a | – | – | `param a` | apila un argumento |
| `call` | f | n | t o – | `t = call f, n` | llama a f con los n últimos param |
| `return` | a o – | – | – | `return a` | regresa de la función |
| `print` | a | – | – | `print a` | imprime |

`python compilar.py prog.mini --ir` la muestra como texto y `--quads` como tabla de cuádruplos.

## Nombres

Cada variable usa en la IR el **nombre único** que le asigna la tabla de símbolos (columna "Nombre IR" de `--symbols`). Si una variable sombrea a otra, o choca con una global, recibe un sufijo: en `int x = 1; { int x = 2; }` la interior es `x_1`. Así la IR no necesita ámbitos.

## Esquemas de traducción

Notación: `gen(e)` emite el código de e y regresa el operando con su valor; `cond_false(e, L)` emite código que salta a L si e es falsa.

### Expresiones

```
gen(n) = n                         (literales y variables no generan código)
gen(e1 op e2):   a = gen(e1); b = gen(e2); t = nuevo_temp();  emitir  t = a op b
gen(-e):         a = gen(e);   emitir  t = -a
```

Ejemplo: `int b = a + 2 * a;`

```
t1 = 2 * a
t2 = a + t1
b = t2
```

### Declaración y asignación

`int x;` emite `x = 0` y `bool b;` emite `b = false`. `x = e;` emite `x = gen(e)`.

### if / if-else

```
if (c) S1 else S2:                if (c) S1:
    cond_false(c, Lelse)              cond_false(c, Lfin)
    S1                                S1
    goto Lfin                     Lfin:
Lelse:
    S2
Lfin:
```

### while

```
Linicio:
    cond_false(c, Lfin)
    S
    goto Linicio
Lfin:
```

Ejemplo: `int i = 0; while (i < 3) { i = i + 1; }`

```
    i = 0
L1:
    t1 = i < 3
    ifFalse t1 goto L2
    t2 = i + 1
    i = t2
    goto L1
L2:
```

### Condiciones con cortocircuito (código de saltos)

En las condiciones de `if` y `while`, `&&`, `||` y `!` no calculan un valor: se traducen a saltos.

```
cond_false(a && b, L):  cond_false(a, L); cond_false(b, L)
cond_false(a || b, L):  cond_true(a, Lv); cond_false(b, L); Lv:
cond_false(!a, L):      cond_true(a, L)
cond_false(e, L):       x = gen(e); ifFalse x goto L        (caso base)
```

`cond_true` es simétrica. Ejemplo: `if (a || b) print(1);`

```
    ifTrue a goto L2
    ifFalse b goto L1
L2:
    print 1
L1:
```

Si `a` es verdadera, `b` nunca se evalúa. `tests/end_to_end/casos/cortocircuito.mini` lo verifica con una función que imprime cuando se llama.

### && y || como valor

```
gen(a && b):  t = gen(a); ifFalse t goto Lfin; t = gen(b); Lfin:     → t
gen(a || b):  t = gen(a); ifTrue  t goto Lfin; t = gen(b); Lfin:     → t
```

### Funciones

Primero se evalúan todos los argumentos y después se emiten los `param` juntos, para que una llamada anidada como `f(1, g(2))` no intercale sus `param` con los de la externa:

```
print(suma(1, suma(2, 3)));
    param 2
    param 3
    t1 = call suma, 2
    param 1
    param t1
    t2 = call suma, 2
    print t2
```

Una función `void` recibe un `return` implícito al final. Una llamada usada como sentencia no guarda su resultado (`call f, n`).


# Optimización implementada

El optimizador (`src/minilang/optimizer/`) trabaja sobre la IR de cada función. Primero la divide en **bloques básicos** (`basic_blocks.py`). Los líderes son la primera instrucción, toda etiqueta y toda instrucción que sigue a un salto o a un `return`. Después aplica seis transformaciones en orden y repite la secuencia hasta que ninguna cambie nada (punto fijo). Cada transformación está en su propio archivo y tiene pruebas antes/después en `tests/optimizer/`.

| # | Transformación | Alcance | Archivo |
| --- | --- | --- | --- |
| 1 | Propagación de constantes y de copias | local (bloque básico) | `propagation.py` |
| 2 | Plegado de constantes y simplificación algebraica | local (instrucción) | `constant_folding.py` |
| 3 | Eliminación de bloques inalcanzables | función (grafo de flujo) | `dead_code.py` |
| 4 | Eliminación de saltos redundantes | local | `dead_code.py` |
| 5 | Eliminación de temporales muertos | función | `dead_code.py` |
| 6 | Eliminación de etiquetas sin uso | función | `dead_code.py` |

`python compilar.py prog.mini --opt` muestra la IR optimizada y cuántos cambios hizo cada transformación. `--no-opt` genera el código objetivo sin optimizar.

## Ejemplo antes / después

Fuente:

```
int k = 2 * 3 + 4;
int y = k;
if (k > 100) {
    print(0);
} else {
    print(y % 4);
}
```

| IR original (10 instrucciones) | IR optimizada (3 instrucciones) |
| --- | --- |
| `t1 = 2 * 3` | `k = 10` |
| `t2 = t1 + 4` | `y = 10` |
| `k = t2` | `print 2` |
| `y = k` | |
| `t3 = k > 100` | |
| `ifFalse t3 goto L1` | |
| `print 0` | |
| `goto L2` | |
| `L1:` `t4 = y % 4` | |
| `print t4` `L2:` | |

Cómo se llega ahí:

1. Plegado: `t1 = 2 * 3` se convierte en `t1 = 6`. La propagación pone `6` en `t2 = t1 + 4`, que se pliega a `t2 = 10`; luego `k = 10` y `y = 10`.
2. La propagación reemplaza `k` en `t3 = k > 100`, y el plegado da `t3 = false`, así que `ifFalse t3` se vuelve `ifFalse false goto L1`, que es un `goto L1`.
3. `print 0` y `goto L2` quedan después del `goto` incondicional y se eliminan como inalcanzables. Queda `goto L1` seguido de `L1:`, un salto redundante que se elimina, y con él las etiquetas `L1` y `L2`, que ya nadie usa.
4. Sin etiquetas de por medio, todo queda en un solo bloque básico. En la siguiente iteración la propagación lleva `y = 10` hasta `t4 = y % 4`, que se pliega a `2`. Por último se eliminan los temporales que ya nadie lee.

La salida es la misma en los dos casos: `2`.

## Por qué cada transformación preserva el comportamiento

**Propagación.** Dentro de un bloque básico la ejecución es lineal: no hay saltos hacia el interior del bloque. Si en un punto se ejecutó `x = c` y desde entonces no se reasignó `x`, en ese punto `x` vale `c` con certeza, así que leer `c` en lugar de `x` da el mismo valor. El mapa de valores se invalida en cuanto se reasigna la variable o la variable fuente de una copia. Una llamada invalida todo lo que involucre variables globales, porque la función llamada podría modificarlas. Las variables locales no pueden cambiar en una llamada, porque MiniLang pasa los parámetros por valor y no tiene referencias. El mapa se reinicia en cada bloque, porque a un bloque se puede llegar por varios caminos.

**Plegado.** `t = c1 op c2` produce siempre el mismo valor en cualquier ejecución, así que calcularlo al compilar no cambia nada observable. Para que el valor sea exactamente el mismo, el plegado y la máquina virtual llaman a la misma función, `semantics_ops.eval_binary`, que incluye la división truncada hacia cero. **Excepción:** no se pliega una división ni un módulo entre la constante 0, porque eso eliminaría el error de ejecución del programa original (`print(10 / 0)` debe fallar en ejecución, y una prueba lo verifica). Las identidades algebraicas (`x + 0 = x`, `x * 1 = x`, `x * 0 = 0`) son válidas para enteros, y en MiniLang las expresiones no tienen efectos laterales (las llamadas no son operandos de la IR, siempre se guardan antes en un temporal).

**Condiciones constantes.** `ifFalse false goto L` siempre salta, así que equivale a `goto L`. `ifFalse true goto L` nunca salta, así que se puede eliminar.

**Bloques inalcanzables.** Se recorre el grafo de flujo desde el bloque de entrada. Un bloque al que no llega ningún camino nunca se ejecuta, así que eliminarlo no cambia la ejecución.

**Saltos redundantes.** `goto L` seguido inmediatamente de `L:` lleva a la misma instrucción que seguir de largo.

**Temporales muertos.** Una instrucción que sólo escribe un temporal que ninguna otra instrucción lee no imprime ni modifica variables del usuario, así que no tiene efecto observable. Las llamadas nunca se eliminan, porque pueden imprimir o modificar globales: sólo se descarta su resultado. Las divisiones y módulos con divisor no constante se conservan aunque su resultado no se use, para no ocultar una posible división entre cero.

**Etiquetas sin uso.** Una etiqueta a la que ningún salto apunta no afecta el flujo.

## Verificación

- `tests/optimizer/test_optimizer.py` tiene un caso antes/después por transformación y casos de límite: propagación cortada por reasignación, por frontera de bloque y por llamada (sólo globales), y división entre cero no plegada.
- `test_optimized_program_has_same_output` compila cada programa de `examples/` con y sin optimización, ejecuta los dos en la VM y verifica que la salida sea idéntica.
- `tests/end_to_end` ejecuta todos los casos en las dos modalidades contra la misma salida esperada.


# Generación de código objetivo y máquina objetivo

El código objetivo es un ensamblador para una **máquina de pila** propia, que ejecuta el intérprete `src/minilang/backend/vm.py`. Por eso el resultado del compilador es ejecutable sin instalar simuladores externos.

## Modelo de máquina

- **Pila de operandos** única: las instrucciones toman sus operandos del tope y dejan ahí el resultado.
- **Memoria global**: variables globales por nombre.
- **Pila de marcos de activación**: cada llamada crea un marco con la función, su contador de programa (PC) y sus variables locales (parámetros, locales y temporales). Como máximo 2000 marcos.
- **Valores**: enteros y booleanos. Los booleanos se imprimen como `true`/`false`.

## Formato del archivo .asm

```
; comentario hasta fin de línea
.globals k y                 ; variables globales
.func nombre nparams r       ; r = 1 si regresa valor, 0 si es void
.params a b                  ; nombres de los parámetros, en orden
    INSTRUCCION operandos
Etiqueta:
.end
```

La ejecución empieza en `.func main`. El generador añade como comentario la instrucción de la IR que origina cada grupo de instrucciones.

## Conjunto de instrucciones (27)

| Instrucción | Pila antes → después | Efecto |
| --- | --- | --- |
| `PUSH c` | … → …, c | apila la constante (entero, `true`, `false`) |
| `LOAD x` | … → …, x | apila la variable local x |
| `STORE x` | …, v → … | x ← v (local) |
| `LOADG x` | … → …, x | apila la variable global x |
| `STOREG x` | …, v → … | x ← v (global) |
| `POP` | …, v → … | descarta el tope |
| `ADD` `SUB` `MUL` | …, a, b → …, a op b | aritmética |
| `DIV` `MOD` | …, a, b → …, a op b | truncada hacia cero; error si b = 0 |
| `NEG` | …, a → …, -a | negación aritmética |
| `NOT` | …, a → …, !a | negación lógica |
| `EQ` `NE` `LT` `LE` `GT` `GE` | …, a, b → …, bool | comparación |
| `JMP L` | sin cambio | PC ← L |
| `JZ L` | …, c → … | si c es false, PC ← L |
| `JNZ L` | …, c → … | si c es true, PC ← L |
| `CALL f n` | …, a1..an → … | crea un marco para f con a1..an como parámetros |
| `RET` | sin cambio | regresa de una función void |
| `RETV` | …, v → (en el llamador) …, v | regresa v al llamador |
| `PRINT` | …, v → … | imprime v y un salto de línea |
| `HALT` | — | termina el programa |

## Traducción de la IR

| Cuádruplo | Código MLVM |
| --- | --- |
| `x = a` | `push(a)`, `store(x)` |
| `t = a op b` | `push(a)`, `push(b)`, `OP`, `store(t)` |
| `t = -a` / `t = !a` | `push(a)`, `NEG` / `NOT`, `store(t)` |
| `L:` | `L:` |
| `goto L` | `JMP L` |
| `ifFalse a goto L` | `push(a)`, `JZ L` |
| `ifTrue a goto L` | `push(a)`, `JNZ L` |
| `param a` | `push(a)` |
| `t = call f, n` | `CALL f n`, `store(t)` (o `POP` si el valor no se usa) |
| `return a` / `return` | `push(a)`, `RETV` / `RET` |
| `print a` | `push(a)`, `PRINT` |
| fin de `main` | `HALT` |

donde `push(a)` es `PUSH a` si a es constante, `LOADG a` si es global y `LOAD a` en otro caso; `store` es análogo con `STOREG` y `STORE`.

## Ejemplo: función recursiva

```
func int fact_rec(int n) {
    if (n <= 1) { return 1; }
    return n * fact_rec(n - 1);
}
```

```
.func fact_rec 1 1
.params n
    ; t1 = n <= 1
    LOAD n
    PUSH 1
    LE
    STORE t1
    ; ifFalse t1 goto L1
    LOAD t1
    JZ L1
    ; return 1
    PUSH 1
    RETV
L1:
    ; t2 = n - 1
    LOAD n
    PUSH 1
    SUB
    STORE t2
    ; param t2
    LOAD t2
    ; t3 = call fact_rec, 1
    CALL fact_rec 1
    STORE t3
    ; t4 = n * t3
    LOAD n
    LOAD t3
    MUL
    STORE t4
    ; return t4
    LOAD t4
    RETV
.end
```

Cada llamada crea un marco nuevo, así que cada activación tiene su propia `n`. Así es como funciona la recursión.


# Estrategia de pruebas, matriz de casos y resultados

Las pruebas son automatizadas con **pytest**, en una carpeta por fase. Cada fase se prueba en aislamiento con casos válidos e inválidos, y las pruebas de punta a punta verifican la integración: el programa se compila, se ejecuta en la VM y su salida se compara con la esperada, **con y sin optimización**.

```
python -m pytest              # todas
python -m pytest tests/semantic -v
scripts/probar_todo.sh        # (Windows: scripts\probar_todo.bat) una fase a la vez, con resumen
```

## Matriz de casos

| Fase | Carpeta | Pruebas | Casos válidos | Casos inválidos / de frontera |
| ----------- | --------------- | -------- | ---------------------------- | ---------------------------- |
| Léxico | `tests/lexical` | 19 | las 8 del contrato de la Práctica Evaluable 2; operadores lógicos y `%`; palabras reservadas nuevas; sensibilidad a mayúsculas; atributos de literales; línea y columna; `-` separado del número | carácter ilegal, cero inicial, `&`/\| sueltos, entero fuera de rango, comentario sin cerrar, varios errores en una corrida, `2x` como dos tokens |
| Sintáctico / AST | `tests/syntax` | 31 | 12 casos de precedencia y asociatividad; else colgante; bloques anidados; declaración y llamada de funciones; impresión del AST en árbol y DOT | 11 programas inválidos (uno por situación de error), posición del error, recuperación con errores en tres líneas distintas, `;` faltante sin cascada |
| Semántico | `tests/semantic` | 38 | sombreado, otro tipo en un bloque interno, recursión, llamada adelantada, `return` en ambas ramas, global modificada por función, tabla de símbolos por ámbito, tipos anotados en el AST | 26 casos, al menos uno por código SEM001–SEM013; posición; varios errores por corrida; sin cascada |
| IR | `tests/ir` | 15 | temporales por operación, valores por omisión, if, if-else, while, while con if anidado, `&&`/\|\|/`!` en condición (cortocircuito), \|\| como valor, unarios, llamadas anidadas, `return` implícito, nombres únicos por sombreado, tabla de cuádruplos | — |
| Optimización | `tests/optimizer` | 21 | partición en bloques; antes/después de cada transformación; reducción en el flujo completo; **equivalencia de salida** optimizada vs. sin optimizar en los 7 programas válidos de `examples/` | división entre 0 no plegada; propagación cortada por reasignación, por frontera de bloque y por llamada (sólo globales); llamadas nunca eliminadas |
| Punta a punta | `tests/end_to_end` | 26 | 9 programas × 2 modos (optimizado / sin optimizar) contra su `.esperado`; CLI con `--all` y con `-o` | división entre cero en ejecución, desbordamiento de pila por recursión infinita, códigos de salida 1, 2 y 3 |
| **Total** | | **150** | | |

### Programas de punta a punta (`tests/end_to_end/casos/`)

| Programa | Qué ejercita |
| --- | --- |
| `factorial` | while, recursión, `&&`, `!`, plegado, if-else, división negativa |
| `fibonacci` | recursión doble, función iterativa con locales en un bloque de ciclo, comparación de resultados |
| `primos` | función bool, while anidado con `return` adentro, `%`, cortocircuito que evita una división entre cero |
| `tabla_multiplicar` | while anidado con declaración en el cuerpo |
| `maximo` | if-else anidado (`else if`), función de 3 parámetros, \|\| y `!` |
| `alcance` | sombreado en bloque, global modificada por función void |
| `cortocircuito` | orden de evaluación: una función que imprime muestra qué operandos se evalúan |
| `aritmetica` | precedencia, asociatividad, unarios, división y módulo truncados hacia cero |
| `recursion` | 200 niveles de recursión, recursión mutua con llamada adelantada |

Las salidas esperadas de `cortocircuito`, `aritmetica` y `recursion` se calcularon a mano antes de ejecutar el compilador. Las de los programas de `examples/` se verificaron contra sus valores matemáticos (120 y 720; la serie de Fibonacci y fib(30) = 832040; los 15 primos menores que 50; etc.).

## Resultados

Salida de `python -m pytest` sobre la versión entregada:

```
lexical: 19 passed
syntax: 31 passed
semantic: 38 passed
ir: 15 passed
optimizer: 21 passed
end_to_end: 26 passed
============================= 150 passed =============================
```


# Limitaciones, trabajo futuro y conclusiones

## Limitaciones conocidas

- **Tipos**: sólo `int` y `bool`; no hay cadenas, flotantes ni arreglos. `print` imprime un valor por llamada.
- **Entrada**: no hay instrucción de lectura (la guía pide entrada/salida simple *o* impresión; se implementó la impresión).
- **Enteros**: la VM usa enteros de precisión arbitraria, así que las operaciones no se desbordan a 32 bits, aunque los literales sí se limitan a 32 bits.
- **Optimización**: las transformaciones son locales al bloque básico, salvo la eliminación de código inalcanzable y de temporales muertos, que trabajan sobre la función completa. No se eliminan asignaciones muertas a variables del usuario, ni se optimizan ciclos.
- **Errores**: tras un error de una fase no se ejecutan las siguientes, y el modo pánico puede, en casos raros, producir un error adicional después de uno real.
- **Inicialización**: una variable sin inicializador toma el valor por omisión (0 o false) en lugar de reportar "uso antes de asignar".
- **Profundidad de recursión**: limitada a 2000 marcos en la VM.

## Trabajo futuro

1. Análisis de flujo de datos global (variables vivas, propagación entre bloques) para eliminar asignaciones muertas y mover código invariante fuera de los ciclos.
2. Cadenas y `read()` para entrada de datos.
3. Un back-end alterno a un ISA real (MIPS o RISC-V para un simulador como MARS), con asignación de registros.
4. Advertencias semánticas: variables sin usar y comparaciones siempre verdaderas.

## Conclusiones

El compilador cumple el recorrido completo que pide la guía. A partir de un programa MiniLang produce tokens, un AST tipado, una tabla de símbolos, código de tres direcciones, una versión optimizada y código para una máquina de pila que el propio proyecto ejecuta. Cada fase tiene una interfaz definida y pruebas propias, y las 150 pruebas pasan.

Varias ideas del curso se volvieron decisiones concretas. La eliminación de recursión izquierda y la factorización dieron una gramática LL(1), y el cálculo de FIRST/FOLLOW lo confirmó: su único conflicto es el else colgante, que se resuelve como en C. El acumulador del descenso recursivo conserva la asociatividad izquierda. El cortocircuito sale naturalmente del código de saltos. Para optimizar sin cambiar el comportamiento hubo que razonar con cuidado: compartir la misma función de evaluación entre el plegado y la máquina virtual, y no plegar una división entre cero, fueron decisiones directas de ese razonamiento. La prueba que compara la salida con y sin optimización es la evidencia práctica de que se cumplió.


# Referencias y atribuciones

## Bibliografía

- Aho, A. V., Lam, M. S., Sethi, R. y Ullman, J. D. *Compiladores: principios, técnicas y herramientas*, 2.ª ed. Pearson, 2008.
- Ruiz Catalán, J. *Compiladores: teoría e implementación*. RC Libros, 2010.
- Material del curso de Compiladores, ESCOM-IPN, grupo 5CV4, semestre 2027-1 (prof. Enrique Alfonso Carmona García): presentaciones, Prácticas 1 a 6 y Guía del Proyecto Integrador.

## Atribuciones

- **Analizador léxico**: parte de la solución de referencia de la Práctica Evaluable 2 publicada por el profesor (lexer manual en Python con punteros `start`/`current`, máxima coincidencia y mapa de reservadas). Se extendió con nuevos tokens, errores con código y posición, y límite de rango.
- **Especificación léxica**: Práctica Evaluable 1 del equipo (especificación formal v1 y catálogo de tokens).
- **Parser**: el esquema de descenso recursivo con acumulador para la asociatividad izquierda viene de la Práctica 3 del equipo (Java), portado a Python y extendido.
- **Verificación LL(1)**: sigue el método de la Práctica 6 (FIRST, FOLLOW, PREDICT, tabla LL(1)).
- **Herramientas**: Python 3, pytest, Graphviz (diagramas), Pandoc y XeLaTeX (este documento).
- **Uso de asistentes de IA**: el equipo usó Claude (Anthropic) como asistente de programación para generar código, pruebas y documentación a partir de las prácticas, la especificación v1 y la guía. El equipo revisó el resultado y asume la responsabilidad por su corrección, su autoría y por explicarlo.


# Anexos

## A. Gramática completa en BNF (forma LL(1))

Es la misma gramática de la sección de análisis sintáctico, con los no terminales auxiliares explícitos. Es la entrada de `scripts/ll1_check.py`.

```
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
```

## B. Conjuntos FIRST, FOLLOW y PREDICT



| No terminal | FIRST | FOLLOW |
| --- | --- | --- |
| Program | `{ bool, func, id, if, int, print, return, while, {, ε }` | `{ $ }` |
| Items | `{ bool, func, id, if, int, print, return, while, {, ε }` | `{ $ }` |
| Item | `{ bool, func, id, if, int, print, return, while, { }` | `{ $, bool, func, id, if, int, print, return, while, { }` |
| FuncDecl | `{ func }` | `{ $, bool, func, id, if, int, print, return, while, { }` |
| RetType | `{ bool, int, void }` | `{ id }` |
| Type | `{ bool, int }` | `{ id }` |
| ParamsOpt | `{ bool, int, ε }` | `{ ) }` |
| Params | `{ bool, int }` | `{ ) }` |
| ParamsRest | `{ ,, ε }` | `{ ) }` |
| Param | `{ bool, int }` | `{ ), , }` |
| Block | `{ { }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| Stmts | `{ bool, id, if, int, print, return, while, {, ε }` | `{ } }` |
| Stmt | `{ bool, id, if, int, print, return, while, { }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| VarDecl | `{ bool, int }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| InitOpt | `{ =, ε }` | `{ ; }` |
| IdStmt | `{ id }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| IdRest | `{ (, = }` | `{ ; }` |
| IfStmt | `{ if }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| ElseOpt | `{ else, ε }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| WhileStmt | `{ while }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| PrintStmt | `{ print }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| ReturnStmt | `{ return }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| RetValOpt | `{ !, (, -, bool_lit, id, int_lit, ε }` | `{ ; }` |
| Expr | `{ !, (, -, bool_lit, id, int_lit }` | `{ ), ,, ; }` |
| OrExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ ), ,, ; }` |
| OrRest | { \|\|, ε } | `{ ), ,, ; }` |
| AndExpr | `{ !, (, -, bool_lit, id, int_lit }` | { ), ,, ;, \|\| } |
| AndRest | `{ &&, ε }` | { ), ,, ;, \|\| } |
| EqExpr | `{ !, (, -, bool_lit, id, int_lit }` | { &&, ), ,, ;, \|\| } |
| EqRest | `{ !=, ==, ε }` | { &&, ), ,, ;, \|\| } |
| RelExpr | `{ !, (, -, bool_lit, id, int_lit }` | { !=, &&, ), ,, ;, ==, \|\| } |
| RelRest | `{ <, <=, >, >=, ε }` | { !=, &&, ), ,, ;, ==, \|\| } |
| AddExpr | `{ !, (, -, bool_lit, id, int_lit }` | { !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| } |
| AddRest | `{ +, -, ε }` | { !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| } |
| MulExpr | `{ !, (, -, bool_lit, id, int_lit }` | { !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| } |
| MulRest | `{ %, *, /, ε }` | { !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| } |
| Unary | `{ !, (, -, bool_lit, id, int_lit }` | { !=, %, &&, ), \*, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| } |
| Primary | `{ (, bool_lit, id, int_lit }` | { !=, %, &&, ), \*, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| } |
| CallOpt | `{ (, ε }` | { !=, %, &&, ), \*, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| } |
| ArgsOpt | `{ !, (, -, bool_lit, id, int_lit, ε }` | `{ ) }` |
| Args | `{ !, (, -, bool_lit, id, int_lit }` | `{ ) }` |
| ArgsRest | `{ ,, ε }` | `{ ) }` |

## Conjuntos PREDICT por producción

| Producción | PREDICT |
| --- | --- |
| Program → Items | `{ $, bool, func, id, if, int, print, return, while, { }` |
| Items → Item Items | `{ bool, func, id, if, int, print, return, while, { }` |
| Items → ε | `{ $ }` |
| Item → FuncDecl | `{ func }` |
| Item → Stmt | `{ bool, id, if, int, print, return, while, { }` |
| FuncDecl → func RetType id ( ParamsOpt ) Block | `{ func }` |
| RetType → Type | `{ bool, int }` |
| RetType → void | `{ void }` |
| Type → int | `{ int }` |
| Type → bool | `{ bool }` |
| ParamsOpt → Params | `{ bool, int }` |
| ParamsOpt → ε | `{ ) }` |
| Params → Param ParamsRest | `{ bool, int }` |
| ParamsRest → , Param ParamsRest | `{ , }` |
| ParamsRest → ε | `{ ) }` |
| Param → Type id | `{ bool, int }` |
| Block → { Stmts } | `{ { }` |
| Stmts → Stmt Stmts | `{ bool, id, if, int, print, return, while, { }` |
| Stmts → ε | `{ } }` |
| Stmt → VarDecl | `{ bool, int }` |
| Stmt → IfStmt | `{ if }` |
| Stmt → WhileStmt | `{ while }` |
| Stmt → PrintStmt | `{ print }` |
| Stmt → ReturnStmt | `{ return }` |
| Stmt → Block | `{ { }` |
| Stmt → IdStmt | `{ id }` |
| VarDecl → Type id InitOpt ; | `{ bool, int }` |
| InitOpt → = Expr | `{ = }` |
| InitOpt → ε | `{ ; }` |
| IdStmt → id IdRest ; | `{ id }` |
| IdRest → = Expr | `{ = }` |
| IdRest → ( ArgsOpt ) | `{ ( }` |
| IfStmt → if ( Expr ) Stmt ElseOpt | `{ if }` |
| ElseOpt → else Stmt | `{ else }` |
| ElseOpt → ε | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| WhileStmt → while ( Expr ) Stmt | `{ while }` |
| PrintStmt → print ( Expr ) ; | `{ print }` |
| ReturnStmt → return RetValOpt ; | `{ return }` |
| RetValOpt → Expr | `{ !, (, -, bool_lit, id, int_lit }` |
| RetValOpt → ε | `{ ; }` |
| Expr → OrExpr | `{ !, (, -, bool_lit, id, int_lit }` |
| OrExpr → AndExpr OrRest | `{ !, (, -, bool_lit, id, int_lit }` |
| OrRest → \|\| AndExpr OrRest | { \|\| } |
| OrRest → ε | `{ ), ,, ; }` |
| AndExpr → EqExpr AndRest | `{ !, (, -, bool_lit, id, int_lit }` |
| AndRest → && EqExpr AndRest | `{ && }` |
| AndRest → ε | { ), ,, ;, \|\| } |
| EqExpr → RelExpr EqRest | `{ !, (, -, bool_lit, id, int_lit }` |
| EqRest → == RelExpr EqRest | `{ == }` |
| EqRest → != RelExpr EqRest | `{ != }` |
| EqRest → ε | { &&, ), ,, ;, \|\| } |
| RelExpr → AddExpr RelRest | `{ !, (, -, bool_lit, id, int_lit }` |
| RelRest → < AddExpr | `{ < }` |
| RelRest → <= AddExpr | `{ <= }` |
| RelRest → > AddExpr | `{ > }` |
| RelRest → >= AddExpr | `{ >= }` |
| RelRest → ε | { !=, &&, ), ,, ;, ==, \|\| } |
| AddExpr → MulExpr AddRest | `{ !, (, -, bool_lit, id, int_lit }` |
| AddRest → + MulExpr AddRest | `{ + }` |
| AddRest → - MulExpr AddRest | `{ - }` |
| AddRest → ε | { !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| } |
| MulExpr → Unary MulRest | `{ !, (, -, bool_lit, id, int_lit }` |
| MulRest → * Unary MulRest | `{ * }` |
| MulRest → / Unary MulRest | `{ / }` |
| MulRest → % Unary MulRest | `{ % }` |
| MulRest → ε | { !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| } |
| Unary → - Unary | `{ - }` |
| Unary → ! Unary | `{ ! }` |
| Unary → Primary | `{ (, bool_lit, id, int_lit }` |
| Primary → int_lit | `{ int_lit }` |
| Primary → bool_lit | `{ bool_lit }` |
| Primary → id CallOpt | `{ id }` |
| Primary → ( Expr ) | `{ ( }` |
| CallOpt → ( ArgsOpt ) | `{ ( }` |
| CallOpt → ε | { !=, %, &&, ), \*, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| } |
| ArgsOpt → Args | `{ !, (, -, bool_lit, id, int_lit }` |
| ArgsOpt → ε | `{ ) }` |
| Args → Expr ArgsRest | `{ !, (, -, bool_lit, id, int_lit }` |
| ArgsRest → , Expr ArgsRest | `{ , }` |
| ArgsRest → ε | `{ ) }` |

## Conflictos en la tabla LL(1)

- M[ElseOpt, else]: else Stmt / ε

El único conflicto es el del **else colgante** (M[ElseOpt, else]); el parser lo resuelve eligiendo `ElseOpt → else Stmt`, es decir, el `else` se asocia al `if` más cercano. Con esa regla de desambiguación la gramática se analiza de forma predictiva sin retroceso.

## C. Instrucciones de la IR y del código objetivo

El conjunto completo de instrucciones de la IR (13 operaciones) está en la sección "Representación intermedia" y el de la MLVM (27 instrucciones), con su efecto sobre la pila, en la sección "Generación de código objetivo". Ambas se generan y se ejecutan con el mismo código que se describe ahí.

## D. Evidencia: compilación completa de un programa

Salida real de `python compilar.py examples/ast_ejemplo.mini --all`:

```
===== TOKENS =====
KW_INT        lexema='int'                      linea=1 col=1
ID            lexema='a'                        linea=1 col=5
ASSIGN        lexema='='                        linea=1 col=7
INT_LITERAL   lexema='3'        valor=3         linea=1 col=9
SEMICOLON     lexema=';'                        linea=1 col=10
KW_INT        lexema='int'                      linea=2 col=1
ID            lexema='b'                        linea=2 col=5
ASSIGN        lexema='='                        linea=2 col=7
ID            lexema='a'                        linea=2 col=9
PLUS          lexema='+'                        linea=2 col=11
INT_LITERAL   lexema='2'        valor=2         linea=2 col=13
STAR          lexema='*'                        linea=2 col=15
ID            lexema='a'                        linea=2 col=17
SEMICOLON     lexema=';'                        linea=2 col=18
KW_IF         lexema='if'                       linea=3 col=1
LPAREN        lexema='('                        linea=3 col=4
ID            lexema='b'                        linea=3 col=5
GT            lexema='>'                        linea=3 col=7
INT_LITERAL   lexema='5'        valor=5         linea=3 col=9
RPAREN        lexema=')'                        linea=3 col=10
LBRACE        lexema='{'                        linea=3 col=12
KW_PRINT      lexema='print'                    linea=4 col=5
LPAREN        lexema='('                        linea=4 col=10
ID            lexema='b'                        linea=4 col=11
RPAREN        lexema=')'                        linea=4 col=12
SEMICOLON     lexema=';'                        linea=4 col=13
RBRACE        lexema='}'                        linea=5 col=1
EOF           lexema=''                         linea=6 col=1

===== AST =====
Program
├── VarDecl int a
│   └── init: Int 3 : int
├── VarDecl int b
│   └── init: Binary + : int
│       ├── Var a : int
│       └── Binary * : int
│           ├── Int 2 : int
│           └── Var a : int
└── If
    ├── cond: Binary > : bool
    │   ├── Var b : int
    │   └── Int 5 : int
    └── then: Block
        └── Print
            └── Var b : int

===== TABLA DE SÍMBOLOS =====
Ámbito  Nivel  Nombre  Categoría  Tipo  Nombre IR  Línea
--------------------------------------------------------
global  0      a       var        int   a          1
global  0      b       var        int   b          2

===== CÓDIGO DE TRES DIRECCIONES =====
globals: a:int, b:int

func main()
    a = 3
    t1 = 2 * a
    t2 = a + t1
    b = t2
    t3 = b > 5
    ifFalse t3 goto L1
    print b
L1:
endfunc

===== IR OPTIMIZADA =====
globals: a:int, b:int

func main()
    a = 3
    b = 9
    print 9
endfunc

===== REPORTE DE OPTIMIZACIÓN =====
Instrucciones antes: 7   después: 3   eliminadas: 4   iteraciones: 6
  propagación   8 cambio(s)
  plegado       4 cambio(s)
  inalcanzable  0 cambio(s)
  saltos        0 cambio(s)
  temporales    3 cambio(s)
  etiquetas     1 cambio(s)

===== CÓDIGO OBJETIVO (MLVM) =====
; MiniLang -> MLVM (máquina de pila). Generado automáticamente.
.globals a b

.func main 0 0
    ; a = 3
    PUSH 3
    STOREG a
    ; b = 9
    PUSH 9
    STOREG b
    ; print 9
    PUSH 9
    PRINT
    HALT
.end

===== EJECUCIÓN =====
9
```

## E. Evidencia: recuperación de errores sintácticos

Salida real de `python compilar.py examples/errores_sintacticos.mini`:

```
Compilación fallida en la fase sintáctico: 7 error(es).
[SIN002] Error sintáctico en línea 1, columna 9: se esperaba una expresión, se encontró ';'
[SIN001] Error sintáctico en línea 3, columna 1: se esperaba ';' al final de la declaración, se encontró 'print'
[SIN001] Error sintáctico en línea 4, columna 11: se esperaba ')' al cerrar la condición, se encontró '{'
[SIN002] Error sintáctico en línea 5, columna 24: se esperaba una expresión, se encontró ';'
[SIN003] Error sintáctico en línea 6, columna 3: después del identificador 'x' se esperaba '=' o '(', se encontró '+'
[SIN003] Error sintáctico en línea 7, columna 1: 'else' sin 'if' correspondiente
[SIN001] Error sintáctico en línea 8, columna 15: se esperaba ')' para cerrar el paréntesis, se encontró ';'
```

## F. Evidencia: ejecución de las pruebas

Salida de `python -m pytest -v` (se omiten las líneas de las pruebas unitarias que pasaron; se muestran las de punta a punta y el resumen):

```
============================= test session starts ==============================
collecting ... collected 150 items

tests/end_to_end/test_end_to_end.py::test_case_output[alcance-optimizado] PASSED [  0%]
tests/end_to_end/test_end_to_end.py::test_case_output[alcance-sin-optimizar] PASSED [  1%]
tests/end_to_end/test_end_to_end.py::test_case_output[aritmetica-optimizado] PASSED [  2%]
tests/end_to_end/test_end_to_end.py::test_case_output[aritmetica-sin-optimizar] PASSED [  2%]
tests/end_to_end/test_end_to_end.py::test_case_output[cortocircuito-optimizado] PASSED [  3%]
tests/end_to_end/test_end_to_end.py::test_case_output[cortocircuito-sin-optimizar] PASSED [  4%]
tests/end_to_end/test_end_to_end.py::test_case_output[factorial-optimizado] PASSED [  4%]
tests/end_to_end/test_end_to_end.py::test_case_output[factorial-sin-optimizar] PASSED [  5%]
tests/end_to_end/test_end_to_end.py::test_case_output[fibonacci-optimizado] PASSED [  6%]
tests/end_to_end/test_end_to_end.py::test_case_output[fibonacci-sin-optimizar] PASSED [  6%]
tests/end_to_end/test_end_to_end.py::test_case_output[maximo-optimizado] PASSED [  7%]
tests/end_to_end/test_end_to_end.py::test_case_output[maximo-sin-optimizar] PASSED [  8%]
tests/end_to_end/test_end_to_end.py::test_case_output[primos-optimizado] PASSED [  8%]
tests/end_to_end/test_end_to_end.py::test_case_output[primos-sin-optimizar] PASSED [  9%]
tests/end_to_end/test_end_to_end.py::test_case_output[recursion-optimizado] PASSED [ 10%]
tests/end_to_end/test_end_to_end.py::test_case_output[recursion-sin-optimizar] PASSED [ 10%]
tests/end_to_end/test_end_to_end.py::test_case_output[tabla_multiplicar-optimizado] PASSED [ 11%]
tests/end_to_end/test_end_to_end.py::test_case_output[tabla_multiplicar-sin-optimizar] PASSED [ 12%]
tests/end_to_end/test_end_to_end.py::test_runtime_division_by_zero PASSED [ 12%]
tests/end_to_end/test_end_to_end.py::test_runtime_stack_overflow_is_reported PASSED [ 13%]
tests/end_to_end/test_end_to_end.py::test_cli_compiles_and_runs PASSED   [ 14%]
tests/end_to_end/test_end_to_end.py::test_cli_shows_all_phases PASSED    [ 14%]
tests/end_to_end/test_end_to_end.py::test_cli_reports_errors_with_exit_code_1 PASSED [ 15%]
tests/end_to_end/test_end_to_end.py::test_cli_runtime_error_exit_code_2 PASSED [ 16%]
tests/end_to_end/test_end_to_end.py::test_cli_missing_file_exit_code_3 PASSED [ 16%]
tests/end_to_end/test_end_to_end.py::test_cli_writes_artifacts PASSED    [ 17%]

============================= 150 passed in 0.71s ==============================
```
