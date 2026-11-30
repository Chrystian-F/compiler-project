# Representación intermedia: código de tres direcciones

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
