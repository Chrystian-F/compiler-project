; MiniLang -> MLVM (máquina de pila). Generado automáticamente.
.globals n_1 acc i ok k

.func main 0 0
    ; n_1 = 5
    PUSH 5
    STOREG n_1
    ; acc = 1
    PUSH 1
    STOREG acc
    ; i = 1
    PUSH 1
    STOREG i
L2:
    ; t1 = i <= n_1
    LOADG i
    LOADG n_1
    LE
    STORE t1
    ; ifFalse t1 goto L3
    LOAD t1
    JZ L3
    ; t2 = acc * i
    LOADG acc
    LOADG i
    MUL
    STORE t2
    ; acc = t2
    LOAD t2
    STOREG acc
    ; t3 = i + 1
    LOADG i
    PUSH 1
    ADD
    STORE t3
    ; i = t3
    LOAD t3
    STOREG i
    ; goto L2
    JMP L2
L3:
    ; print acc
    LOADG acc
    PRINT
    ; param 6
    PUSH 6
    ; t4 = call fact_rec, 1
    CALL fact_rec 1
    STORE t4
    ; print t4
    LOAD t4
    PRINT
    ; param 5
    PUSH 5
    ; t6 = call fact_rec, 1
    CALL fact_rec 1
    STORE t6
    ; t7 = acc == t6
    LOADG acc
    LOAD t6
    EQ
    STORE t7
    ; t5 = t7
    LOAD t7
    STORE t5
    ; ifFalse t7 goto L4
    LOAD t7
    JZ L4
    ; t8 = n_1 < 0
    LOADG n_1
    PUSH 0
    LT
    STORE t8
    ; t9 = !t8
    LOAD t8
    NOT
    STORE t9
    ; t5 = t9
    LOAD t9
    STORE t5
L4:
    ; ok = t5
    LOAD t5
    STOREG ok
    ; print t5
    LOAD t5
    PRINT
    ; k = 10
    PUSH 10
    STOREG k
    ; print 2
    PUSH 2
    PRINT
    ; print -3
    PUSH -3
    PRINT
    ; print -1
    PUSH -1
    PRINT
    HALT
.end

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
