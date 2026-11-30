# Gramática de MiniLang v2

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
