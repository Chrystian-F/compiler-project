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
