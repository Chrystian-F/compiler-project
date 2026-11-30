# FIRST, FOLLOW y PREDICT de la gramática de MiniLang

Generado por `python scripts/ll1_check.py`.

| No terminal | FIRST | FOLLOW |
| --- | --- | --- |
| Program | `{ bool, func, id, if, int, print, return, while, {, ε }` | `{ $ }` |
| Items | `{ bool, func, id, if, int, print, return, while, {, ε }` | `{ $ }` |
| Item | `{ bool, func, id, if, int, print, return, while, { }` | `{ $, bool, func, id, if, int, print, return, while, { }` |
| FuncDecl | `{ func }` | `{ $, bool, func, id, if, int, print, return, while, { }` |
| RetType | `{ bool, int, void }` | `{ id }` |
| Type | `{ bool, int }` | `{ id }` |
| ParamsOpt | `{ bool, int, ε }` | `{ ) }` |
| Params | `{ bool, int }` | `{ ) }` |
| ParamsRest | `{ ,, ε }` | `{ ) }` |
| Param | `{ bool, int }` | `{ ), , }` |
| Block | `{ { }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| Stmts | `{ bool, id, if, int, print, return, while, {, ε }` | `{ } }` |
| Stmt | `{ bool, id, if, int, print, return, while, { }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| VarDecl | `{ bool, int }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| InitOpt | `{ =, ε }` | `{ ; }` |
| IdStmt | `{ id }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| IdRest | `{ (, = }` | `{ ; }` |
| IfStmt | `{ if }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| ElseOpt | `{ else, ε }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| WhileStmt | `{ while }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| PrintStmt | `{ print }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| ReturnStmt | `{ return }` | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| RetValOpt | `{ !, (, -, bool_lit, id, int_lit, ε }` | `{ ; }` |
| Expr | `{ !, (, -, bool_lit, id, int_lit }` | `{ ), ,, ; }` |
| OrExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ ), ,, ; }` |
| OrRest | `{ \|\|, ε }` | `{ ), ,, ; }` |
| AndExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ ), ,, ;, \|\| }` |
| AndRest | `{ &&, ε }` | `{ ), ,, ;, \|\| }` |
| EqExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ &&, ), ,, ;, \|\| }` |
| EqRest | `{ !=, ==, ε }` | `{ &&, ), ,, ;, \|\| }` |
| RelExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ !=, &&, ), ,, ;, ==, \|\| }` |
| RelRest | `{ <, <=, >, >=, ε }` | `{ !=, &&, ), ,, ;, ==, \|\| }` |
| AddExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| }` |
| AddRest | `{ +, -, ε }` | `{ !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| }` |
| MulExpr | `{ !, (, -, bool_lit, id, int_lit }` | `{ !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| }` |
| MulRest | `{ %, *, /, ε }` | `{ !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| }` |
| Unary | `{ !, (, -, bool_lit, id, int_lit }` | `{ !=, %, &&, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| }` |
| Primary | `{ (, bool_lit, id, int_lit }` | `{ !=, %, &&, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| }` |
| CallOpt | `{ (, ε }` | `{ !=, %, &&, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| }` |
| ArgsOpt | `{ !, (, -, bool_lit, id, int_lit, ε }` | `{ ) }` |
| Args | `{ !, (, -, bool_lit, id, int_lit }` | `{ ) }` |
| ArgsRest | `{ ,, ε }` | `{ ) }` |

## Conjuntos PREDICT por producción

| Producción | PREDICT |
| --- | --- |
| Program → Items | `{ $, bool, func, id, if, int, print, return, while, { }` |
| Items → Item Items | `{ bool, func, id, if, int, print, return, while, { }` |
| Items → ε | `{ $ }` |
| Item → FuncDecl | `{ func }` |
| Item → Stmt | `{ bool, id, if, int, print, return, while, { }` |
| FuncDecl → func RetType id ( ParamsOpt ) Block | `{ func }` |
| RetType → Type | `{ bool, int }` |
| RetType → void | `{ void }` |
| Type → int | `{ int }` |
| Type → bool | `{ bool }` |
| ParamsOpt → Params | `{ bool, int }` |
| ParamsOpt → ε | `{ ) }` |
| Params → Param ParamsRest | `{ bool, int }` |
| ParamsRest → , Param ParamsRest | `{ , }` |
| ParamsRest → ε | `{ ) }` |
| Param → Type id | `{ bool, int }` |
| Block → { Stmts } | `{ { }` |
| Stmts → Stmt Stmts | `{ bool, id, if, int, print, return, while, { }` |
| Stmts → ε | `{ } }` |
| Stmt → VarDecl | `{ bool, int }` |
| Stmt → IfStmt | `{ if }` |
| Stmt → WhileStmt | `{ while }` |
| Stmt → PrintStmt | `{ print }` |
| Stmt → ReturnStmt | `{ return }` |
| Stmt → Block | `{ { }` |
| Stmt → IdStmt | `{ id }` |
| VarDecl → Type id InitOpt ; | `{ bool, int }` |
| InitOpt → = Expr | `{ = }` |
| InitOpt → ε | `{ ; }` |
| IdStmt → id IdRest ; | `{ id }` |
| IdRest → = Expr | `{ = }` |
| IdRest → ( ArgsOpt ) | `{ ( }` |
| IfStmt → if ( Expr ) Stmt ElseOpt | `{ if }` |
| ElseOpt → else Stmt | `{ else }` |
| ElseOpt → ε | `{ $, bool, else, func, id, if, int, print, return, while, {, } }` |
| WhileStmt → while ( Expr ) Stmt | `{ while }` |
| PrintStmt → print ( Expr ) ; | `{ print }` |
| ReturnStmt → return RetValOpt ; | `{ return }` |
| RetValOpt → Expr | `{ !, (, -, bool_lit, id, int_lit }` |
| RetValOpt → ε | `{ ; }` |
| Expr → OrExpr | `{ !, (, -, bool_lit, id, int_lit }` |
| OrExpr → AndExpr OrRest | `{ !, (, -, bool_lit, id, int_lit }` |
| OrRest → \|\| AndExpr OrRest | `{ \|\| }` |
| OrRest → ε | `{ ), ,, ; }` |
| AndExpr → EqExpr AndRest | `{ !, (, -, bool_lit, id, int_lit }` |
| AndRest → && EqExpr AndRest | `{ && }` |
| AndRest → ε | `{ ), ,, ;, \|\| }` |
| EqExpr → RelExpr EqRest | `{ !, (, -, bool_lit, id, int_lit }` |
| EqRest → == RelExpr EqRest | `{ == }` |
| EqRest → != RelExpr EqRest | `{ != }` |
| EqRest → ε | `{ &&, ), ,, ;, \|\| }` |
| RelExpr → AddExpr RelRest | `{ !, (, -, bool_lit, id, int_lit }` |
| RelRest → < AddExpr | `{ < }` |
| RelRest → <= AddExpr | `{ <= }` |
| RelRest → > AddExpr | `{ > }` |
| RelRest → >= AddExpr | `{ >= }` |
| RelRest → ε | `{ !=, &&, ), ,, ;, ==, \|\| }` |
| AddExpr → MulExpr AddRest | `{ !, (, -, bool_lit, id, int_lit }` |
| AddRest → + MulExpr AddRest | `{ + }` |
| AddRest → - MulExpr AddRest | `{ - }` |
| AddRest → ε | `{ !=, &&, ), ,, ;, <, <=, ==, >, >=, \|\| }` |
| MulExpr → Unary MulRest | `{ !, (, -, bool_lit, id, int_lit }` |
| MulRest → * Unary MulRest | `{ * }` |
| MulRest → / Unary MulRest | `{ / }` |
| MulRest → % Unary MulRest | `{ % }` |
| MulRest → ε | `{ !=, &&, ), +, ,, -, ;, <, <=, ==, >, >=, \|\| }` |
| Unary → - Unary | `{ - }` |
| Unary → ! Unary | `{ ! }` |
| Unary → Primary | `{ (, bool_lit, id, int_lit }` |
| Primary → int_lit | `{ int_lit }` |
| Primary → bool_lit | `{ bool_lit }` |
| Primary → id CallOpt | `{ id }` |
| Primary → ( Expr ) | `{ ( }` |
| CallOpt → ( ArgsOpt ) | `{ ( }` |
| CallOpt → ε | `{ !=, %, &&, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, \|\| }` |
| ArgsOpt → Args | `{ !, (, -, bool_lit, id, int_lit }` |
| ArgsOpt → ε | `{ ) }` |
| Args → Expr ArgsRest | `{ !, (, -, bool_lit, id, int_lit }` |
| ArgsRest → , Expr ArgsRest | `{ , }` |
| ArgsRest → ε | `{ ) }` |

## Conflictos en la tabla LL(1)

- M[ElseOpt, else]: else Stmt / ε

El único conflicto es el del **else colgante** (M[ElseOpt, else]); el parser lo resuelve eligiendo `ElseOpt → else Stmt`, es decir, el `else` se asocia al `if` más cercano. Con esa regla de desambiguación la gramática se analiza de forma predictiva sin retroceso.
