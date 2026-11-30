# Máquina objetivo: MLVM (MiniLang Virtual Machine)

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
