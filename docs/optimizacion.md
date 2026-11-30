# Optimización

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
