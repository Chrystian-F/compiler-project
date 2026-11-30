# Resumen y objetivos

## Resumen

Este documento describe el diseño y la implementación de un compilador para **MiniLang v2**, un lenguaje educativo con enteros y booleanos, operadores aritméticos, relacionales y lógicos, sentencias `if`/`else` y `while`, impresión y funciones con parámetros y retorno. El compilador está escrito en Python, sin dependencias externas, y recorre el camino completo desde el programa fuente hasta un código objetivo ejecutable: análisis léxico, análisis sintáctico descendente recursivo con construcción de AST, tabla de símbolos con ámbitos anidados, análisis semántico con comprobación de tipos, generación de código de tres direcciones, seis transformaciones de optimización y generación de código para **MLVM**, una máquina de pila propia que el mismo proyecto ejecuta.

El trabajo continúa las prácticas del semestre: la especificación léxica v1 (Práctica Evaluable 1), el lexer de la Práctica Evaluable 2, el parser descendente recursivo de la Práctica 3 y el cálculo de FIRST/FOLLOW y tablas LL(1) de la Práctica 6. La calidad se respalda con 150 pruebas automatizadas, organizadas por fase y de punta a punta. Entre ellas, una prueba verifica que cada programa produce la misma salida con y sin optimización.

## Objetivos

**General.** Construir un compilador funcional que demuestre el recorrido completo de un programa fuente a una representación objetivo ejecutable, con una interfaz explícita, pruebas propias y evidencia de integración en cada fase.

**Específicos.**

1. Especificar formalmente MiniLang v2: tokens, tipos, operadores con precedencia y asociatividad, sentencias y reglas de alcance.
2. Implementar un analizador léxico que reporte errores con tipo, línea y columna, y que continúe para informar más de un error.
3. Diseñar una gramática LL(1), verificarla con FIRST/FOLLOW y construir un parser descendente recursivo con recuperación de errores en modo pánico.
4. Representar el programa con un AST tipado y recorrible con el patrón Visitor.
5. Implementar la tabla de símbolos con ámbitos anidados y un analizador semántico con un catálogo de errores documentado.
6. Traducir el AST a código de tres direcciones, incluyendo cortocircuito en expresiones lógicas.
7. Implementar al menos una optimización local y justificar por qué preserva el comportamiento.
8. Generar código para una máquina objetivo documentada y ejecutarlo.
9. Validar cada fase con pruebas automatizadas reproducibles.
