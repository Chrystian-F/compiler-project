# Estrategia de pruebas

Las pruebas son automatizadas con **pytest**, en una carpeta por fase. Cada fase se prueba en aislamiento con casos válidos e inválidos, y las pruebas de punta a punta verifican la integración: el programa se compila, se ejecuta en la VM y su salida se compara con la esperada, **con y sin optimización**.

```
python -m pytest              # todas
python -m pytest tests/semantic -v
scripts/probar_todo.sh        # (Windows: scripts\probar_todo.bat) una fase a la vez, con resumen
```

## Matriz de casos

| Fase | Carpeta | Pruebas | Casos válidos | Casos inválidos / de frontera |
| ----------- | --------------- | -------- | ---------------------------- | ---------------------------- |
| Léxico | `tests/lexical` | 19 | las 8 del contrato de la Práctica Evaluable 2; operadores lógicos y `%`; palabras reservadas nuevas; sensibilidad a mayúsculas; atributos de literales; línea y columna; `-` separado del número | carácter ilegal, cero inicial, `&`/`\|` sueltos, entero fuera de rango, comentario sin cerrar, varios errores en una corrida, `2x` como dos tokens |
| Sintáctico / AST | `tests/syntax` | 31 | 12 casos de precedencia y asociatividad; else colgante; bloques anidados; declaración y llamada de funciones; impresión del AST en árbol y DOT | 11 programas inválidos (uno por situación de error), posición del error, recuperación con errores en tres líneas distintas, `;` faltante sin cascada |
| Semántico | `tests/semantic` | 38 | sombreado, otro tipo en un bloque interno, recursión, llamada adelantada, `return` en ambas ramas, global modificada por función, tabla de símbolos por ámbito, tipos anotados en el AST | 26 casos, al menos uno por código SEM001–SEM013; posición; varios errores por corrida; sin cascada |
| IR | `tests/ir` | 15 | temporales por operación, valores por omisión, if, if-else, while, while con if anidado, `&&`/`\|\|`/`!` en condición (cortocircuito), `\|\|` como valor, unarios, llamadas anidadas, `return` implícito, nombres únicos por sombreado, tabla de cuádruplos | — |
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
| `maximo` | if-else anidado (`else if`), función de 3 parámetros, `\|\|` y `!` |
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
