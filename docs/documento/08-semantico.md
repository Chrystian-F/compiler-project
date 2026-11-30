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
| `a && b`, `a \|\| b` | `bool × bool → bool` |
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
