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
