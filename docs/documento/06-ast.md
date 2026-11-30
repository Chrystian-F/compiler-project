# Árbol de sintaxis abstracta (AST)

## Diseño de nodos

Los nodos son `dataclass` de Python (`src/minilang/ast/nodes.py`). Todos heredan de `Node`, que guarda la línea y la columna del token principal. Las expresiones heredan de `Expr`, que agrega el campo `ty`, y las sentencias de `Stmt`. El AST sólo guarda lo que importa para el significado: no hay nodos para paréntesis, `;` ni para los no terminales auxiliares de la gramática (`addRest`, etc.).

| Nodo | Campos | Producido por |
| --- | --- | --- |
| `Program` | `functions`, `body` (sentencias del principal), `items` (orden original) | `program` |
| `FuncDecl` | `return_type`, `name`, `params: list[Param]`, `body: Block` | `funcDecl` |
| `Param` | `type_name`, `name` | `param` |
| `VarDecl` | `type_name`, `name`, `init: Expr` o nada | `varDecl` |
| `Assign` | `name`, `value: Expr` | `idStmt` con `=` |
| `Block` | `stmts: list[Stmt]` | `block` |
| `If` | `cond`, `then_branch`, `else_branch` (opcional) | `ifStmt` |
| `While` | `cond`, `body` | `whileStmt` |
| `Print` | `value` | `printStmt` |
| `Return` | `value` (opcional) | `returnStmt` |
| `ExprStmt` | `expr: Call` | `idStmt` con `(` |
| `IntLiteral`, `BoolLiteral` | `value` | `primary` |
| `VarRef` | `name` | `primary` |
| `Unary` | `op` (`-`, `!`), `operand` | `unary` |
| `Binary` | `op`, `left`, `right` | `orExpr` … `mulExpr` |
| `Call` | `name`, `args: list[Expr]` | `primary` / `idStmt` |

El análisis semántico llena dos campos que el parser deja vacíos: `ty` (tipo de cada expresión) y `symbol` (enlace de cada referencia con su entrada en la tabla de símbolos). Las fases posteriores ya no buscan nombres, sólo siguen esos enlaces.

## Recorrido: patrón Visitor

`ast/visitor.py` define `Visitor.visit(nodo)`, que despacha al método `visit_<Clase>` del visitante. El analizador semántico (`SemanticChecker`) y el generador de IR (`IRGenerator`) son visitantes. `ast/printer.py` imprime el árbol con sangría (`--ast`) y lo exporta a Graphviz (`--ast-dot`).

## Ejemplo

Fuente (`examples/ast_ejemplo.mini`):

```
int a = 3;
int b = a + 2 * a;
if (b > 5) {
    print(b);
}
```

Salida de `--ast` (con los tipos que anotó el análisis semántico):

```
Program
├── VarDecl int a
│   └── init: Int 3 : int
├── VarDecl int b
│   └── init: Binary + : int
│       ├── Var a : int
│       └── Binary * : int
│           ├── Int 2 : int
│           └── Var a : int
└── If
    ├── cond: Binary > : bool
    │   ├── Var b : int
    │   └── Int 5 : int
    └── then: Block
        └── Print
            └── Var b : int
```

![AST del ejemplo generado con `--ast-dot` y Graphviz](../img/ast_ejemplo.png){width=62%}

La multiplicación queda más abajo que la suma, así que se evalúa primero. La precedencia está en la forma del árbol, no en paréntesis.
