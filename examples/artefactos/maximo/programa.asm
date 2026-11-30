; MiniLang -> MLVM (máquina de pila). Generado automáticamente.

.func main 0 0
    ; param 3
    PUSH 3
    ; param 9
    PUSH 9
    ; param 4
    PUSH 4
    ; t1 = call max3, 3
    CALL max3 3
    STORE t1
    ; print t1
    LOAD t1
    PRINT
    ; param 10
    PUSH 10
    ; param 2
    PUSH 2
    ; param 7
    PUSH 7
    ; t2 = call max3, 3
    CALL max3 3
    STORE t2
    ; print t2
    LOAD t2
    PRINT
    ; param 1
    PUSH 1
    ; param 2
    PUSH 2
    ; param 30
    PUSH 30
    ; t3 = call max3, 3
    CALL max3 3
    STORE t3
    ; print t3
    LOAD t3
    PRINT
    ; param 5
    PUSH 5
    ; param 1
    PUSH 1
    ; param 10
    PUSH 10
    ; t4 = call en_rango, 3
    CALL en_rango 3
    STORE t4
    ; print t4
    LOAD t4
    PRINT
    ; param 11
    PUSH 11
    ; param 1
    PUSH 1
    ; param 10
    PUSH 10
    ; t6 = call en_rango, 3
    CALL en_rango 3
    STORE t6
    ; t5 = t6
    LOAD t6
    STORE t5
    ; ifTrue t6 goto L8
    LOAD t6
    JNZ L8
    ; param 0
    PUSH 0
    ; param 1
    PUSH 1
    ; param 10
    PUSH 10
    ; t7 = call en_rango, 3
    CALL en_rango 3
    STORE t7
    ; t8 = !t7
    LOAD t7
    NOT
    STORE t8
    ; t5 = t8
    LOAD t8
    STORE t5
L8:
    ; print t5
    LOAD t5
    PRINT
    HALT
.end

.func max3 3 1
.params a b c
    ; t1 = a >= b
    LOAD a
    LOAD b
    GE
    STORE t1
    ; ifFalse t1 goto L1
    LOAD t1
    JZ L1
    ; t2 = a >= c
    LOAD a
    LOAD c
    GE
    STORE t2
    ; ifFalse t2 goto L2
    LOAD t2
    JZ L2
    ; return a
    LOAD a
    RETV
L2:
    ; return c
    LOAD c
    RETV
L1:
    ; t3 = b >= c
    LOAD b
    LOAD c
    GE
    STORE t3
    ; ifFalse t3 goto L5
    LOAD t3
    JZ L5
    ; return b
    LOAD b
    RETV
L5:
    ; return c
    LOAD c
    RETV
.end

.func en_rango 3 1
.params x lo hi
    ; t2 = x >= lo
    LOAD x
    LOAD lo
    GE
    STORE t2
    ; t1 = t2
    LOAD t2
    STORE t1
    ; ifFalse t2 goto L7
    LOAD t2
    JZ L7
    ; t3 = x <= hi
    LOAD x
    LOAD hi
    LE
    STORE t3
    ; t1 = t3
    LOAD t3
    STORE t1
L7:
    ; return t1
    LOAD t1
    RETV
.end
