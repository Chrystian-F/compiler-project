# Catálogo de errores

Formato de todos los mensajes:

```
[CÓDIGO] Error <fase> en línea L, columna C: <mensaje>
```

Cada código tiene al menos una prueba automatizada que lo dispara (en `tests/lexical`, `tests/syntax`, `tests/semantic` y `tests/end_to_end`).

## Léxicos

| Código | Significado | Ejemplo que lo dispara |
| --- | --- | --- |
| LEX001 | Carácter fuera del alfabeto | `int a = 3 @ 4;` |
| LEX002 | Entero con cero inicial | `int a = 01;` |
| LEX003 | `&` o `\|` sueltos (se esperaba `&&` o `\|\|`) | `bool c = a & b;` |
| LEX004 | Comentario de bloque sin cerrar | `/* sin cerrar` |
| LEX005 | Entero fuera de rango (mayor que 2 147 483 647) | `int a = 2147483648;` |

Después de un error léxico el analizador sigue leyendo, así que reporta todos los errores léxicos del archivo.

## Sintácticos

| Código | Significado | Ejemplo que lo dispara |
| --- | --- | --- |
| SIN001 | Se esperaba un token concreto | `int y = 5` (falta `;`), `if (x > 1 { }` |
| SIN002 | Se esperaba una expresión | `int x = ;` |
| SIN003 | Sentencia inválida, `else` sin `if` o `}` sin `{` | `x + 1;`, `else print(1);` |
| SIN004 | Comparaciones encadenadas (los relacionales no son asociativos) | `if (a < b < c) ...` |
| SIN005 | Función declarada dentro de un bloque | `{ func int f() { return 1; } }` |

El parser se recupera en modo pánico (ver `gramatica.md`) y reporta varios errores por corrida.

## Semánticos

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

## De ejecución (máquina virtual)

| Mensaje | Causa | Código de salida |
| --- | --- | --- |
| `división entre cero` | `/` o `%` con divisor 0 | 2 |
| `desbordamiento de la pila de llamadas (más de 2000 marcos)` | recursión infinita o demasiado profunda | 2 |

## Códigos de salida de `compilar.py`

| Código | Significado |
| --- | --- |
| 0 | compilación y ejecución correctas |
| 1 | errores léxicos, sintácticos o semánticos |
| 2 | error de ejecución |
| 3 | el archivo de entrada no existe |
