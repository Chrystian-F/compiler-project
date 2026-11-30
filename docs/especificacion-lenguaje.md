# Especificación del lenguaje MiniLang v2

MiniLang v2 es la versión del lenguaje del curso que implementa este compilador. Conserva sin cambios la especificación léxica v1 entregada en la Práctica Evaluable 1 (palabras reservadas, identificadores, literales, operadores y delimitadores) y agrega lo que la guía del proyecto pide como alcance mínimo: operadores lógicos, comentarios y funciones con parámetros y retorno.

## Cambios respecto a la v1

| Elemento | v1 (Práctica Evaluable 1) | v2 (proyecto final) | Motivo |
| --- | --- | --- | --- |
| Operadores lógicos | no existían (`!` sólo dentro de `!=`) | `&&`, `\|\|`, `!` | La guía pide operadores lógicos con precedencia definida |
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
| `AND` `OR` `NOT` | `&&` `\|\|` `!` | — |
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
| 1 | `\|\|` | izquierda, con cortocircuito | bool, bool → bool |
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
