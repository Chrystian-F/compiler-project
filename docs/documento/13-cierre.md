# Limitaciones, trabajo futuro y conclusiones

## Limitaciones conocidas

- **Tipos**: sólo `int` y `bool`; no hay cadenas, flotantes ni arreglos. `print` imprime un valor por llamada.
- **Entrada**: no hay instrucción de lectura (la guía pide entrada/salida simple *o* impresión; se implementó la impresión).
- **Enteros**: la VM usa enteros de precisión arbitraria, así que las operaciones no se desbordan a 32 bits, aunque los literales sí se limitan a 32 bits.
- **Optimización**: las transformaciones son locales al bloque básico, salvo la eliminación de código inalcanzable y de temporales muertos, que trabajan sobre la función completa. No se eliminan asignaciones muertas a variables del usuario, ni se optimizan ciclos.
- **Errores**: tras un error de una fase no se ejecutan las siguientes, y el modo pánico puede, en casos raros, producir un error adicional después de uno real.
- **Inicialización**: una variable sin inicializador toma el valor por omisión (0 o false) en lugar de reportar "uso antes de asignar".
- **Profundidad de recursión**: limitada a 2000 marcos en la VM.

## Trabajo futuro

1. Análisis de flujo de datos global (variables vivas, propagación entre bloques) para eliminar asignaciones muertas y mover código invariante fuera de los ciclos.
2. Cadenas y `read()` para entrada de datos.
3. Un back-end alterno a un ISA real (MIPS o RISC-V para un simulador como MARS), con asignación de registros.
4. Advertencias semánticas: variables sin usar y comparaciones siempre verdaderas.

## Conclusiones

El compilador cumple el recorrido completo que pide la guía. A partir de un programa MiniLang produce tokens, un AST tipado, una tabla de símbolos, código de tres direcciones, una versión optimizada y código para una máquina de pila que el propio proyecto ejecuta. Cada fase tiene una interfaz definida y pruebas propias, y las 150 pruebas pasan.

Varias ideas del curso se volvieron decisiones concretas. La eliminación de recursión izquierda y la factorización dieron una gramática LL(1), y el cálculo de FIRST/FOLLOW lo confirmó: su único conflicto es el else colgante, que se resuelve como en C. El acumulador del descenso recursivo conserva la asociatividad izquierda. El cortocircuito sale naturalmente del código de saltos. Para optimizar sin cambiar el comportamiento hubo que razonar con cuidado: compartir la misma función de evaluación entre el plegado y la máquina virtual, y no plegar una división entre cero, fueron decisiones directas de ese razonamiento. La prueba que compara la salida con y sin optimización es la evidencia práctica de que se cumplió.
