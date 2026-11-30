# Referencias y atribuciones

## Bibliografía

- Aho, A. V., Lam, M. S., Sethi, R. y Ullman, J. D. *Compiladores: principios, técnicas y herramientas*, 2.ª ed. Pearson, 2008.
- Ruiz Catalán, J. *Compiladores: teoría e implementación*. RC Libros, 2010.
- Material del curso de Compiladores, ESCOM-IPN, grupo 5CV4, semestre 2027-1 (prof. Enrique Alfonso Carmona García): presentaciones, Prácticas 1 a 6 y Guía del Proyecto Integrador.

## Atribuciones

- **Analizador léxico**: parte de la solución de referencia de la Práctica Evaluable 2 publicada por el profesor (lexer manual en Python con punteros `start`/`current`, máxima coincidencia y mapa de reservadas). Se extendió con nuevos tokens, errores con código y posición, y límite de rango.
- **Especificación léxica**: Práctica Evaluable 1 del equipo (especificación formal v1 y catálogo de tokens).
- **Parser**: el esquema de descenso recursivo con acumulador para la asociatividad izquierda viene de la Práctica 3 del equipo (Java), portado a Python y extendido.
- **Verificación LL(1)**: sigue el método de la Práctica 6 (FIRST, FOLLOW, PREDICT, tabla LL(1)).
- **Herramientas**: Python 3, pytest, Graphviz (diagramas), Pandoc y XeLaTeX (este documento).
- **Uso de asistentes de IA**: el equipo usó Claude (Anthropic) como asistente de programación para generar código, pruebas y documentación a partir de las prácticas, la especificación v1 y la guía. El equipo revisó el resultado y asume la responsabilidad por su corrección, su autoría y por explicarlo.
